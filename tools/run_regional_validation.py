"""Private, reproducible schema-11 regional billing/dispatch validation.

Preparation retrieves explicit actual weather only. Execution is a separate
opt-in and pins the current source in Application's ordinary isolated worker.
Native loads and account histories are synthetic assumptions, never measured.
The annual strategy rolls across billing cycles; it is not an annual optimum.
"""
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
from datetime import date, datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.billing.regional import adapter, calculate_cycle, cycle_account, bill_scope  # noqa: E402
from src.local_web.regional_study import SITES, _load, calendar_cycles, defaults, prepare, data_timezone  # noqa: E402
from src.timeseries import build_interval_index  # noqa: E402
from tools.validation_support import atomic_json, output_lock, positive_seconds, utc_now, value_hash
from tools.regional_validation_resume import previous_manifest, reusable, validator_files, archived_attempt

SCENARIOS = ("grid_only", "pv_only", "pv_battery")
DEFAULT_CASES = (("dominion_energy_north_carolina", "residential", "1T"),
                 ("dominion_energy_north_carolina", "commercial", "5P"),
                 ("pseg", "residential", "RS"), ("pseg", "commercial", "GLP"),
                 ("dominion_energy_virginia", "residential", "VA-1G"),
                 ("dominion_energy_virginia", "commercial", "VA-GS2T"))
VA_HISTORY_CASES = (("dominion_energy_virginia", "residential", "VA-1"),
                    ("dominion_energy_virginia", "commercial", "VA-GS1"))
FIRSTENERGY_CASES = (("firstenergy_pa_west_penn", "residential", "RS"),
                    ("firstenergy_pa_west_penn", "commercial", "GS-M"),
                    ("firstenergy_ohio_edison", "residential", "RS"),
                    ("firstenergy_ohio_edison", "commercial", "GS"))
PECO_CASES = (("peco", "residential", "R"), ("peco", "residential", "R-TOU"),
              ("peco", "commercial", "GS"), ("peco", "commercial", "GS-TOU"))
DTE_CASES = (("dte_electric", "residential", "D1.11"), ("dte_electric", "commercial", "D3"),
             ("dte_electric", "commercial", "D3.11"))

CONSUMERS_CASES = tuple(("consumers_energy", "residential" if p in ("RSP", "RSH") else "commercial", p) for p in ("RSP", "RSH", "GS", "GSTU"))
AMEREN_CASES = (("ameren_illinois", "residential", "DS-1"),("ameren_illinois", "commercial", "DS-2"))
AMEREN_MO_CASES = tuple(("ameren_missouri", "commercial" if p=="2M" else "residential",p)
    for p in ("1M","1M-EMS","1M-SMART-A","1M-SMART-B","1M-OVERNIGHT-A","1M-OVERNIGHT-B","2M"))
XCEL_MN_CASES = tuple(("xcel_energy_minnesota", "residential" if p in ("A01","A02") else "commercial", p)
                     for p in ("A01","A02","A10","A12"))
WE_ENERGIES_CASES = tuple(("we_energies_wisconsin", "residential" if p.startswith("Rg") else "commercial", p)
                         for p in ("Rg1","Rg2","Cg1","Cg6"))
DUKE_IN_CASES = tuple(("duke_energy_indiana", "residential" if p.startswith("RS") else "commercial", p)
                     for p in ("RS","RS-TOU","CS","CS-TOU"))
DUKE_OH_CASES = (("duke_energy_ohio", "residential", "RS"), ("duke_energy_ohio", "commercial", "DM"))
APCO_VA_CASES = (("appalachian_power_virginia", "residential", "015"),
                 ("appalachian_power_virginia", "commercial", "231"))
IM_IN_CASES = tuple(("indiana_michigan_power_indiana", kind, code)
                    for kind, codes in (("residential", ("015", "016")), ("commercial", ("215", "218")))
                    for code in codes)
PJM_BATCH5_CASES = (('appalachian_power_west_virginia', 'residential', 'RS'), ('appalachian_power_west_virginia', 'commercial', 'SGS'), ('pepco_district_of_columbia', 'residential', 'R'), ('pepco_district_of_columbia', 'commercial', 'GS-ND'), ('delmarva_delaware', 'residential', 'R'), ('delmarva_delaware', 'commercial', 'SGS-ND'), ('mon_power_west_virginia', 'residential', 'A'), ('mon_power_west_virginia', 'commercial', 'B'), ('indiana_michigan_power_michigan', 'residential', 'RS'), ('indiana_michigan_power_michigan', 'commercial', 'GS'))
BATCH5_MONTHLY_DATES = {'appalachian_power_west_virginia': ('2025-10-01', '2025-10-31'), 'pepco_district_of_columbia': ('2025-06-01', '2025-06-30'), 'delmarva_delaware': ('2025-12-01', '2025-12-31'), 'mon_power_west_virginia': ('2025-11-01', '2025-11-30'), 'indiana_michigan_power_michigan': ('2025-01-01', '2025-01-31')}
# SMECO R/GSS are researched but disabled: no approved complete monthly stack.
PJM_NEXT5_CASES = (
    ("potomac_edison_west_virginia", "residential", "R"),
    ("potomac_edison_west_virginia", "commercial", "G"),
    ("wheeling_power_west_virginia", "residential", "RS"),
    ("wheeling_power_west_virginia", "commercial", "SGS"),
    ("kentucky_power_kentucky", "residential", "RS"),
    ("kentucky_power_kentucky", "commercial", "GS"),
    ("northern_virginia_electric_cooperative", "residential", "R-1"),
    ("northern_virginia_electric_cooperative", "commercial", "SC-1"),
)
# REC, SCP and SVEC are visible but deliberately unavailable; no study cases.
PJM_THIRD5_CASES = (
    ("duke_energy_kentucky", "residential", "RS"),
    ("duke_energy_kentucky", "commercial", "DS"),
    ("delaware_electric_cooperative", "residential", "R"),
    ("delaware_electric_cooperative", "commercial", "GS"),
)
THIRD5_MONTHLY_DATES = {
    "duke_energy_kentucky": ("2026-04-01", "2026-04-30"),
    "delaware_electric_cooperative": ("2026-07-01", "2026-07-31"),
}
PJM_FOURTH5_CASES = (
    ("ugi_electric_pennsylvania", "residential", "R"), ("ugi_electric_pennsylvania", "commercial", "GS-1"),
    ("kingsport_power_tennessee", "residential", "RS"), ("kingsport_power_tennessee", "commercial", "SGS"),
    ("naperville_illinois", "residential", "FRS"), ("naperville_illinois", "commercial", "FGS"),
)
FOURTH5_UTILITIES = {row[0] for row in PJM_FOURTH5_CASES}
TEXAS_UTILITIES = ("oncor_texas", "centerpoint_houston_texas", "texas_new_mexico_power", "aep_texas_central", "cps_energy", "austin_energy", "pedernales_electric_texas", "coserv_texas")
CATALOG_SCENARIO_UTILITIES = FOURTH5_UTILITIES.union(TEXAS_UTILITIES)
NEXT5_MONTHLY_DATES = {
    "potomac_edison_west_virginia": ("2025-11-01", "2025-11-30"),
    "wheeling_power_west_virginia": ("2025-11-01", "2025-11-30"),
    "kentucky_power_kentucky": ("2025-12-01", "2025-12-31"),
    "northern_virginia_electric_cooperative": ("2025-11-01", "2025-11-30"),
}
ALLIANT_IA_CASES = tuple(("alliant_energy_iowa", "commercial" if p in ("600","607") else "residential", p)
                        for p in ("400","407","427","600","607"))
PPL_AEP_CASES = (("ppl_electric_pennsylvania", "residential", "RS"),
                 ("ppl_electric_pennsylvania", "commercial", "GS-1"),
                 ("aep_ohio", "residential", "RS"), ("aep_ohio", "commercial", "GS-1"))
BGE_CASES = (("bge_maryland", "residential", "R"), ("bge_maryland", "commercial", "G"))
PENN_POWER_CASES = (("firstenergy_pa_penn_power", "residential", "RS"), ("firstenergy_pa_penn_power", "commercial", "GS-S"))
DUQUESNE_CASES = (("duquesne_light_pennsylvania", "residential", "RS"), ("duquesne_light_pennsylvania", "commercial", "GS"))
ILLUMINATING_CASES = (("firstenergy_ohio_illuminating", "residential", "RS"), ("firstenergy_ohio_illuminating", "commercial", "GS"))
TOLEDO_CASES = (("firstenergy_ohio_toledo", "residential", "RS"), ("firstenergy_ohio_toledo", "commercial", "GS"))
AES_OHIO_CASES = (("aes_ohio", "residential", "D17"), ("aes_ohio", "commercial", "D19"))
PENELEC_CASES = (("firstenergy_pa_penelec", "residential", "RS"), ("firstenergy_pa_penelec", "commercial", "GS-S"))
MET_ED_CASES = (("firstenergy_pa_met_ed", "residential", "RS"), ("firstenergy_pa_met_ed", "commercial", "GS-S"))
ROCKLAND_CASES = (("rockland_electric_new_jersey", "residential", "SC1"), ("rockland_electric_new_jersey", "commercial", "SC2"))
JCPL_CASES = (("jcpl_new_jersey", "residential", "RS"), ("jcpl_new_jersey", "commercial", "GS"))
ATLANTIC_CITY_CASES = (("atlantic_city_electric_new_jersey", "residential", "RS"), ("atlantic_city_electric_new_jersey", "commercial", "MGS-SECONDARY"))
POTOMAC_EDISON_CASES = (("potomac_edison_maryland", "residential", "R"), ("potomac_edison_maryland", "commercial", "G"))
DELMARVA_CASES = (("delmarva_maryland", "residential", "R"), ("delmarva_maryland", "commercial", "SGS-S"))
PEPCO_CASES = (("pepco_maryland", "residential", "R"), ("pepco_maryland", "commercial", "GS"))
# Exact-year files keep current-year validation from reusing2025 weather.
# Existing Minnesota cache windows and hashes remain unchanged.
YEARLY_ERA5_WINDOWS = {
    "cps_energy": ((2025, "2025-01-01", "2025-12-31"), (2026, "2026-01-01", "2026-10-31")),
    "texas_new_mexico_power": ((2025, "2025-01-01", "2025-12-31"), (2026, "2026-01-01", "2026-10-31")),
    "aep_texas_central": ((2025, "2025-01-01", "2025-12-31"), (2026, "2026-01-01", "2026-10-31")),
    "centerpoint_houston_texas": ((2025, "2025-01-01", "2025-12-31"), (2026, "2026-01-01", "2026-10-31")),
    "oncor_texas": ((2025, "2025-01-01", "2025-12-31"), (2026, "2026-01-01", "2026-10-31")),
    "ugi_electric_pennsylvania": ((2025, "2025-01-01", "2025-12-31"), (2026, "2026-01-01", "2026-10-31")),
    "kingsport_power_tennessee": ((2025, "2025-01-01", "2025-12-31"), (2026, "2026-01-01", "2026-10-31")),
    "naperville_illinois": ((2025, "2025-08-01", "2025-08-31"),),
    "duke_energy_kentucky": ((2025, "2025-01-01", "2025-12-31"), (2026, "2026-01-01", "2026-09-30")),
    "delaware_electric_cooperative": ((2025, "2025-01-01", "2025-12-31"), (2026, "2026-01-01", "2026-09-30")),
    'potomac_edison_west_virginia': ((2025, '2025-01-01', '2025-12-31'), (2026, '2026-01-01', '2026-09-30')),
    'wheeling_power_west_virginia': ((2025, '2025-01-01', '2025-12-31'), (2026, '2026-01-01', '2026-09-30')),
    'kentucky_power_kentucky': ((2025, '2025-01-01', '2025-12-31'), (2026, '2026-01-01', '2026-09-30')),
    'northern_virginia_electric_cooperative': ((2025, '2025-01-01', '2025-12-31'),),
    "appalachian_power_west_virginia": ((2025,"2025-01-01","2025-12-31"),(2026,"2026-01-01","2026-09-30")),
    "pepco_district_of_columbia": ((2025,"2025-01-01","2025-12-31"),(2026,"2026-01-01","2026-09-30")),
    "delmarva_delaware": ((2025,"2025-01-01","2025-12-31"),(2026,"2026-01-01","2026-09-30")),
    "mon_power_west_virginia": ((2025,"2025-01-01","2025-12-31"),(2026,"2026-01-01","2026-09-30")),
    "indiana_michigan_power_michigan": ((2025,"2025-01-01","2025-12-31"),(2026,"2026-01-01","2026-09-30")),
    "indiana_michigan_power_indiana": ((2025,"2025-01-01","2025-12-31"),(2026,"2026-01-01","2026-09-30")),
    "appalachian_power_virginia": ((2025,"2025-01-01","2025-12-31"),(2026,"2026-01-01","2026-10-31")),
    "duke_energy_ohio": ((2025,"2025-01-01","2025-12-31"),(2026,"2026-01-01","2026-10-31")),
    "aes_ohio": ((2025,"2025-01-01","2025-12-31"),),
    "firstenergy_ohio_toledo": ((2025,"2025-01-01","2025-12-31"),),
    "firstenergy_ohio_illuminating": ((2025,"2025-01-01","2025-12-31"),),
    "duquesne_light_pennsylvania": ((2025,"2025-01-01","2025-12-31"),(2026,"2026-01-01","2026-09-30")),
    "firstenergy_pa_penn_power": ((2025,"2025-01-01","2025-12-31"),(2026,"2026-01-01","2026-09-30")),
    "firstenergy_pa_penelec": ((2025,"2025-01-01","2025-12-31"),(2026,"2026-01-01","2026-09-30")),
    "firstenergy_pa_met_ed": ((2025,"2025-01-01","2025-12-31"),(2026,"2026-01-01","2026-09-30")),
    "rockland_electric_new_jersey": ((2026,"2026-10-01","2026-10-31"),),
    "jcpl_new_jersey": ((2025,"2025-01-01","2025-12-31"),(2026,"2026-01-01","2026-09-30")),
    "atlantic_city_electric_new_jersey": ((2025,"2025-01-01","2025-12-31"),(2026,"2026-01-01","2026-09-30")),
    "potomac_edison_maryland": ((2025,"2025-01-01","2025-12-31"),(2026,"2026-01-01","2026-09-30")),
    "delmarva_maryland": ((2025,"2025-01-01","2025-12-31"),(2026,"2026-01-01","2026-09-30")),
    "pepco_maryland": ((2025,"2025-01-01","2025-12-31"),(2026,"2026-01-01","2026-09-30")),
    "bge_maryland": ((2025,"2025-01-01","2025-12-31"),(2026,"2026-01-01","2026-09-30")),
    "ppl_electric_pennsylvania": ((2025,"2025-01-01","2025-12-31"),(2026,"2026-01-01","2026-09-30")),
    "aep_ohio": ((2025,"2025-01-01","2025-12-31"),(2026,"2026-01-01","2026-09-30")),
    "alliant_energy_iowa": ((2025,"2025-01-01","2025-12-31"),(2026,"2026-01-01","2026-09-30")),
    "xcel_energy_minnesota": ((2025,"2025-01-01","2025-12-31"),(2026,"2026-06-01","2026-09-30")),
    "we_energies_wisconsin": ((2025,"2025-01-01","2025-12-31"),(2026,"2026-01-01","2026-09-30")),
    "duke_energy_indiana": ((2025,"2025-01-01","2025-12-31"),(2026,"2026-01-01","2026-09-30")),
}


def selected_cases(utilities=None, plans=None, *, include_ciep=False, include_va_history=False):
    selected = [row for row in DEFAULT_CASES if not utilities or row[0] in utilities]
    if utilities:
        for utility_id in TEXAS_UTILITIES:
            if utility_id in utilities:
                selected.extend((utility_id, p["customer_class"], p["id"])
                                for p in adapter(utility_id).catalog() if p["status"] == "supported")
        selected.extend(row for row in PJM_FOURTH5_CASES if row[0] in utilities)
        selected.extend(row for row in FIRSTENERGY_CASES + PECO_CASES + DTE_CASES + CONSUMERS_CASES + AMEREN_CASES + AMEREN_MO_CASES + XCEL_MN_CASES + WE_ENERGIES_CASES + DUKE_IN_CASES + DUKE_OH_CASES + APCO_VA_CASES + IM_IN_CASES + PJM_BATCH5_CASES + PJM_NEXT5_CASES + PJM_THIRD5_CASES + ALLIANT_IA_CASES + PPL_AEP_CASES + BGE_CASES + PEPCO_CASES + DELMARVA_CASES + POTOMAC_EDISON_CASES + ATLANTIC_CITY_CASES + JCPL_CASES + ROCKLAND_CASES + MET_ED_CASES + PENELEC_CASES + PENN_POWER_CASES + DUQUESNE_CASES + ILLUMINATING_CASES + TOLEDO_CASES + AES_OHIO_CASES if row[0] in utilities)
    if include_va_history and (not utilities or "dominion_energy_virginia" in utilities):
        selected.extend(VA_HISTORY_CASES)
    if include_ciep:
        if utilities and "pseg" not in utilities:
            raise ValueError("--include-ciep requires PSE&G in the selected utilities")
        selected.append(("pseg", "commercial", "GLP_CIEP"))
    if plans:
        selected = [row for row in selected if row[2] in plans]
    if not selected:
        raise ValueError("No selected representative plans match --plan; 2025 VA plans require --include-va-history")
    return selected


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, value):
    atomic_json(path, value)


def private_path(path):
    path = Path(path).resolve()
    if not path.is_relative_to((ROOT/".cache").resolve()):
        raise ValueError("Validation inputs and price-derived outputs must stay under this checkout's ignored .cache directory.")
    return path


def custom_bounds(period, start_date=None, end_date=None):
    """Validate inclusive custom dates without shifting a source year.

    Custom studies remain within one calendar year and at most366 local service
    days. Tariff eligibility, actual meter-cycle/proration rules and exact source
    coverage are subsequently checked by the ordinary request preparation path.
    """
    if period not in ("monthly", "annual", "custom"):
        raise ValueError("Choose an explicit monthly, annual or custom validation period.")
    if period != "custom":
        if start_date is not None or end_date is not None:
            raise ValueError("Explicit start/end dates are accepted only for a custom validation period.")
        return None
    if start_date is None or end_date is None:
        raise ValueError("Custom validation requires --start-date and --end-date together.")
    try:
        if not all(isinstance(x,str) and len(x)==10 and date.fromisoformat(x).isoformat()==x for x in (start_date,end_date)):
            raise ValueError
        first,last=(date.fromisoformat(x) for x in (start_date,end_date))
    except (TypeError,ValueError) as exc:
        raise ValueError("Custom bounds must be valid YYYY-MM-DD inclusive local dates.") from exc
    if first>last or (last-first).days>=366:
        raise ValueError("Custom validation needs1–366 ordered inclusive service days.")
    if first.year!=last.year:
        raise ValueError("Custom validation currently requires one calendar year; weather and prices are never shifted between years.")
    return start_date,end_date


def validation_periods(periods, start_date=None, end_date=None):
    periods=tuple(periods)
    if not periods:
        raise ValueError("Choose at least one validation period.")
    if "custom" in periods and periods!=("custom",):
        raise ValueError("Custom dates require --period custom alone; monthly/annual defaults are separate runs.")
    for period in periods:
        custom_bounds(period,start_date,end_date)
    return periods


def duke_2025_regular_cycles():
    """Twelve explicit hypothetical readings avoiding the Feb27 base change.

    IURC16 general term12.4 bills regular26–34-day cycles at the applicable
    full schedule. These dates are study inputs, not inferred customer meter
    readings or a new proration rule. Rider billing-month clocks remain
    separate from service dates and the adapter verifies every component.
    """
    cycles=calendar_cycles("2025-04-01","2025-12-31")
    source=("Explicit hypothetical regular26–34-day meter cycle; twelve2025bills "
            "aligned with the February27 service-rendered base-rate change. "
            "Not an actual customer reading. Full monthly charge/blocks under "
            "IURC16 general term12.4; no rate-change proration assumed.")
    first=[("2025-01-01","2025-01-26","2025-01-01"),
           ("2025-01-27","2025-02-26","2025-02-01"),
           ("2025-02-27","2025-03-31","2025-03-01")]
    cycles=[dict(start_date=start,end_date=end,billing_month=month,bill_date=end,
                 kind="regular",source=source,account_overrides={})
            for start,end,month in first]+cycles
    for cycle in cycles:
        cycle.update(kind="regular",source=source)
    return cycles


def case_request(utility, kind, period="annual", *, plan=None, ciep_inputs=None, allow_va_history=False,
                 start_date=None, end_date=None, allow_ohio_provisional=False, allow_we_duke_provisional=False,
                 aep_rate_zone=None):
    """Complete explicit hypothetical account, local dates and imported load."""
    custom=custom_bounds(period,start_date,end_date)
    r = defaults(utility, kind, plan)
    if utility in CATALOG_SCENARIO_UTILITIES and custom is None and period == "annual":
        selected_plan = next(p for p in adapter(utility).catalog() if p["id"] == r["account"]["tariff"])
        if any(not any(w["start"] <= day <= w["end"] for w in selected_plan["coverage"])
               for day in pd.date_range("2025-01-01", "2025-12-31").strftime("%Y-%m-%d")):
            raise ValueError("Full-year 2025 billing is unavailable for this plan. Select verified complete cycles.")
    if utility == "aep_texas_central" and period == "annual" and kind == "commercial":
        raise ValueError("Full-year 2025 commercial NEC bill-date coverage is unavailable. Select verified cycles.")
    if utility=="duke_energy_kentucky" and custom is None and period=="annual":
        raise ValueError("Duke Energy Kentucky full-year2025 coverage is unverified; select April–June2025 or2026 complete service cycles.")
    if utility in NEXT5_MONTHLY_DATES and utility!="northern_virginia_electric_cooperative" and custom is None and period=="annual":
        raise ValueError("Full-year2025 component coverage is unverified. Select supported complete cycles.")
    if utility in BATCH5_MONTHLY_DATES and custom is None and period=="annual":
        raise ValueError("Full-year 2025 component coverage is unverified. Select supported complete calendar cycles.")
    if utility=="indiana_michigan_power_indiana" and custom is None and period=="annual":
        raise ValueError("I&M Indiana full-year coverage is unverified. Select supported complete cycles.")
    if utility=="appalachian_power_virginia" and custom is None and period=="annual":
        raise ValueError("Appalachian Power full-year coverage is unverified. Select a supported complete cycle.")
    if utility=="duke_energy_ohio" and custom is None and period=="annual":
        raise ValueError("Duke Energy Ohio full-year coverage is unverified. Select a supported complete cycle.")
    if utility=="aes_ohio" and custom is None and period=="annual":
        raise ValueError("AES Ohio full-year2025 component coverage is unverified; select supported complete calendar cycles without substituting rates.")
    if utility == "firstenergy_ohio_toledo" and custom is None and period == "annual":
        raise ValueError("Toledo Edison full-year2025 component coverage is unverified; select January, June or September–November2025 complete calendar cycles, without current-rate substitution.")
    if utility == "firstenergy_ohio_illuminating" and custom is None and period == "annual":
        raise ValueError("The Illuminating Company full-year2025 component coverage is unverified; select January, June or September–December2025 complete calendar cycles, without current-rate substitution.")
    if utility == "rockland_electric_new_jersey" and custom is None and period == "annual":
        raise ValueError("Rockland full-year2025 component coverage is unverified; only October2026 calendar cycles are enabled. No historical transmission or current-price substitution.")
    va_history_plan=utility == "dominion_energy_virginia" and allow_va_history and plan in ("VA-1", "VA-GS1")
    if utility == "atlantic_city_electric_new_jersey" and custom is None and period == "annual":
        raise ValueError("ACE full-year2025 coverage is unsupported: source gaps and non30-day proration are not filled with current rates.")
    if utility == "potomac_edison_maryland" and custom is None and period == "annual":
        raise ValueError("Potomac Edison full-year2025 coverage is unverified; select explicit September–October2026 complete calendar cycles, not current-rate substitution.")
    if utility == "delmarva_maryland" and custom is None and period == "annual":
        raise ValueError("Delmarva full-year2025 coverage is unverified: select explicit supported complete calendar cycles; no current-rate substitution.")
    if utility == "pepco_maryland" and custom is None and period == "annual":
        raise ValueError("Pepco full-year2025 component coverage is unverified; select explicit January–February2025 or July–October2026 complete calendar cycles, not current-rate substitution.")
    if custom is not None:
        start,end=custom
    elif utility == "dominion_energy_virginia" and not va_history_plan:
        if period == "annual":
            raise ValueError("Dominion Virginia 2025 composite retail rates are not verified; current September2026 rates cannot substitute for2025.")
        start, end = "2026-09-01", "2026-09-30"
    else:
        start, end = ("2025-01-01", "2025-12-31") if period == "annual" else ("2025-07-01", "2025-07-31")
    if utility in THIRD5_MONTHLY_DATES and custom is None and period=="monthly":
        start,end=THIRD5_MONTHLY_DATES[utility]
    if utility in CATALOG_SCENARIO_UTILITIES and custom is None and period == "monthly":
        start, end = r["start_date"], r["end_date"]
    if utility in NEXT5_MONTHLY_DATES and custom is None and period=="monthly":
        start,end=NEXT5_MONTHLY_DATES[utility]
    if utility in BATCH5_MONTHLY_DATES and custom is None and period=="monthly":
        start,end=BATCH5_MONTHLY_DATES[utility]
    if utility=="firstenergy_ohio_edison" and custom is None and period=="monthly":
        start,end="2025-10-01","2025-10-31"
    if utility=="firstenergy_ohio_illuminating" and custom is None and period=="monthly":
        start,end="2025-06-01","2025-06-30"
    if utility=="firstenergy_ohio_toledo" and custom is None and period=="monthly":
        start,end="2025-06-01","2025-06-30"
    if utility=="aes_ohio" and custom is None and period=="monthly":
        start,end="2025-06-01","2025-06-30"
    if utility=="duke_energy_ohio" and custom is None and period=="monthly":
        start,end="2025-06-01","2025-06-30"
    if utility=="appalachian_power_virginia" and custom is None and period=="monthly":
        start,end="2025-11-01","2025-11-30"
    if utility in ("xcel_energy_minnesota","we_energies_wisconsin") and custom is None and period=="monthly":
        start,end="2025-04-01","2025-04-30"
    if utility=="duke_energy_indiana" and custom is None and period=="monthly":
        start,end="2025-03-01","2025-03-31"
    if utility=="alliant_energy_iowa" and custom is None and period=="monthly":
        start,end="2026-07-01","2026-07-31"
    if utility in ("pepco_maryland", "delmarva_maryland", "potomac_edison_maryland", "atlantic_city_electric_new_jersey", "jcpl_new_jersey") and custom is None and period == "monthly":
        start,end="2026-09-01","2026-09-30"
    if utility == "rockland_electric_new_jersey" and custom is None and period == "monthly":
        start,end="2026-10-01","2026-10-31"
    if utility in ("duquesne_light_pennsylvania", "firstenergy_pa_met_ed", "firstenergy_pa_penelec", "firstenergy_pa_penn_power") and custom is None and period == "monthly":
        start,end="2026-06-01","2026-06-30"
    if utility == "dte_electric" and plan == "D3.11" and period == "annual" and custom is None:
        raise ValueError("DTE D3.11 is verified from June 2025; select monthly or explicit June–December custom dates, not a full-year2025 claim.")
    if custom is not None and utility=="dominion_energy_virginia" and start.startswith("2025-") and not va_history_plan:
        raise ValueError("Custom2025 Virginia validation requires --include-va-history and an implemented VA-1/GS1 subtotal; no current-rate substitution.")
    va_history=va_history_plan and start.startswith("2025-")
    name=(f"{utility} {r['account']['tariff']} {start}–{end} custom" if custom is not None else f"{utility} {kind} {start[:4]} {period} validation")
    r.update(name=name, start_date=start, end_date=end,
             billing_cycles=calendar_cycles(start, end))
    if utility == "texas_new_mexico_power":
        previous_bill = None
        for cycle in r["billing_cycles"]:
            first = pd.Timestamp(cycle["start_date"]).date()
            previous_bill = adapter(utility).hypothetical_bill_date(r["account"]["tariff"], first, after=previous_bill)
            cycle["bill_date"] = previous_bill.isoformat()
            cycle["source"] = "Hypothetical TNMP cycle 99 month-end read and scheduled delivery invoice, followed by the specified retail bill."
    if utility == "aep_texas_central" and period == "annual":
        # All twelve ordinary cycle-31 AEP invoices are issued on the actual month end.
        # The independent, hypothetical NEC retail billing schedule runs one day later.
        for cycle in r["billing_cycles"]:
            cycle["bill_date"] = (pd.Timestamp(cycle["end_date"]) + pd.Timedelta(days=1)).date().isoformat()
            cycle["source"] = "Hypothetical AEP cycle 31 month-end read and delivery invoice; separate NEC retail bill the next calendar day."
    if utility=="duke_energy_indiana" and start=="2025-01-01" and end=="2025-12-31":
        r["billing_cycles"]=duke_2025_regular_cycles()
        r["name"] += " · hypothetical meter readings"
    account = r["account"]
    if utility in ("centerpoint_houston_texas", "texas_new_mexico_power", "aep_texas_central", "cps_energy", "austin_energy", "pedernales_electric_texas", "coserv_texas"):
        account.update(adapter(utility).hypothetical_defaults(account["tariff"], day=start, end_day=end))
        account["bill_date"] = r["billing_cycles"][0]["bill_date"]
    elif utility in FOURTH5_UTILITIES or utility == "oncor_texas":
        account.update(adapter(utility).hypothetical_defaults(account["tariff"], day=start))
    if utility in ("duke_energy_kentucky", "delaware_electric_cooperative", "potomac_edison_west_virginia", "wheeling_power_west_virginia", "kentucky_power_kentucky", "northern_virginia_electric_cooperative", "appalachian_power_west_virginia", "pepco_district_of_columbia", "delmarva_delaware", "mon_power_west_virginia", "indiana_michigan_power_michigan", "indiana_michigan_power_indiana", "appalachian_power_virginia","duke_energy_ohio","aes_ohio"):
        account.update(adapter(utility).hypothetical_defaults(account["tariff"],day=start[:7]+"-01"))
    if utility=="firstenergy_ohio_toledo":
        account.update(billing_month=start[:7]+"-01",bill_date=end)
    if utility=="firstenergy_ohio_illuminating":
        account.update(billing_month=start[:7]+"-01",bill_date=end)
    if utility=="duquesne_light_pennsylvania" and account["tariff"]=="GS":
        account["gs_history_through_month"]=adapter(utility).history_through(start)
    if utility in ("firstenergy_pa_met_ed", "firstenergy_pa_penelec", "firstenergy_pa_penn_power"):
        history_through=adapter(utility).history_through
        if utility=="firstenergy_pa_penelec":
            account.update(january_refund_eligibility_confirmed=start=="2025-01-01",refund_eligibility_source="Explicit hypothetical established eligible Penelec account entitled to the January2025 prior-cost refund" if start=="2025-01-01" else "")
        if utility=="firstenergy_pa_penn_power":
            facts=adapter(utility).hypothetical_defaults(account["tariff"],day=start)
            for key in ("january_refund_eligibility_confirmed","legacy_gs_refund_entitlement_confirmed","refund_eligibility_source"):account[key]=facts[key]
        account["gs_history_through_month" if account["tariff"] == "GS-S" else "rs_history_through_month"] = history_through(start)
    if utility == "jcpl_new_jersey" and account["tariff"] == "GS":
        from src.billing.jcpl_nj import history_through, pls_as_of
        account["prior_history_through_month"] = history_through(start)
        account["peak_load_share_as_of"] = pls_as_of(start)
        for cycle in r["billing_cycles"]:
            assignment = pls_as_of(cycle["start_date"])
            cycle["account_overrides"].update(peak_load_share_as_of=assignment,
                pls_source="Explicit hypothetical utility-assigned November PLS10kW as of "+assignment+"; dated procurement-year BGS-RSCP assignment, not inferred from monthly demand")
    if utility == "atlantic_city_electric_new_jersey" and account["tariff"] == "MGS-SECONDARY":
        from src.billing.atlantic_city_electric import pls_as_of
        account["peak_load_share_as_of"] = pls_as_of(start)
    if utility == "potomac_edison_maryland" and account["tariff"] == "G":
        from src.billing.potomac_edison_md import hypothetical_history
        account["history"] = hypothetical_history(start[:7]+"-01")
    if aep_rate_zone not in (None, "ohio_power", "columbus_southern"):
        raise ValueError("AEP historical validation requires an explicit supported legacy rate zone; no location-based inference.")
    if utility == "aep_ohio" and aep_rate_zone is not None:
        account["legacy_rate_zone"] = aep_rate_zone
        r["name"] += " · " + aep_rate_zone
    if utility=="ameren_missouri" and account["tariff"]=="2M":
        current=pd.Timestamp(start)
        for key,month in (("may_month",5),("october_month",10)):
            previous=current.replace(month=month,day=1)
            if previous>=current:previous-=pd.DateOffset(years=1)
            account["history"][key]=str(previous.date())
        last_summer=adapter(utility).preceding_summer_month(current)
        account["history"]["summer_through"]=str(last_summer.date())
    if utility=="firstenergy_ohio_edison" and allow_ohio_provisional:
        account.update(rate_evidence_mode="provisional_2025",provisional_assumptions_accepted=True)
        r["name"] += " PROVISIONAL historical rates and billing assumptions"
    if utility in ("we_energies_wisconsin", "duke_energy_indiana") and allow_we_duke_provisional:
        account.update(rate_evidence_mode="provisional_2025",provisional_assumptions_accepted=True)
        r["name"] += " · PROVISIONAL 2025 rates"
    if utility == "dominion_energy_virginia":
        account.update(parallel_operation_approved=True, parallel_service=True)
        if va_history or custom is not None:
            opening_month=pd.Timestamp(start).replace(day=1)
            months=pd.date_range(opening_month-pd.DateOffset(months=11),periods=11,freq="MS")
            for row,month in zip(account["history"],months):
                row["billing_month"]=month.month
        if va_history:
            r["name"] += " verified charges subtotal (historical taxes incomplete)"
            if kind == "commercial":
                # The inherited20kW contract/history is the same in all three
                # scenarios. Only actual subsequent history evolves.
                r["load"]["power_kw"] = 15.
                r["solar"]["dc_capacity_kw"] = 10.
                r["pv_capacity_kw"] = 8.
                r["battery"].update(max_charge_kw=5., max_discharge_kw=5.)
    if utility == "dominion_energy_north_carolina":
        # Explicit starting history for the eleven months before this study;
        # the worker then evolves it independently for every scenario.
        months = pd.date_range(pd.Timestamp(start).replace(day=1)-pd.DateOffset(months=11), periods=11, freq="MS")
        account["history_billing_months"] = months.month.tolist()
    if utility == "pseg":
        for cycle in r["billing_cycles"]:
            cycle["account_overrides"] = adapter(utility).hypothetical_obligation_overrides(account["tariff"], cycle["billing_month"])
        if kind == "commercial":
            # Keep rated DER below the ordinary-versus-standby threshold even
            # after all starting40kW peaks have rolled out of the history.
            r["load"]["power_kw"] = 40.
            r["solar"]["dc_capacity_kw"] = 6.25
            r["pv_capacity_kw"] = 5.
            r["battery"].update(max_charge_kw=5., max_discharge_kw=5.)
        if ciep_inputs is not None:
            if kind != "commercial":
                raise ValueError("PSE&G residential default supply is RSCP, not CIEP.")
            folder = private_path(ciep_inputs)
            account.update(supply="bgs_ciep", obligation_enrollment_confirmed=True,
                market_data={"csv_text": (folder/"rt_hrl_lmps_pseg_resid_agg_2025_boundary.csv").read_text(),
                             "metadata": json.loads((folder/"metadata.json").read_text())})
            r["regional_account"]["wholesale_pricing_location"] = deepcopy(adapter(utility).RESIDUAL_LOCATION)
            r["name"] += " CIEP"
    if utility in ("kentucky_power_kentucky", "duke_energy_kentucky"):
        for cycle in r["billing_cycles"]:
            cycle.update(adapter(utility).hypothetical_cycle_fields(cycle["start_date"]))
    if utility=="delaware_electric_cooperative" and account["tariff"]=="GS":
        for cycle in r["billing_cycles"]:
            facts=adapter(utility).hypothetical_defaults("GS",day=cycle["start_date"])
            cycle["account_overrides"].update({k:facts[k] for k in
                ("gs_history_through_month","gs_monthly_demands_kw","gs_review_source")})
    if utility=="northern_virginia_electric_cooperative" and account["tariff"]=="SC-1":
        # Classification history is an independent account fact per cycle;
        # it is not inferred from simulated PV-reduced imports.
        for cycle in r["billing_cycles"]:
            facts=adapter(utility).hypothetical_defaults("SC-1",day=cycle["start_date"])
            cycle["account_overrides"].update({k:facts[k] for k in
                ("sc_history_through_month","sc_monthly_demands_kw","sc_review_source")})
    r["operating_contract"].update(interconnection_confirmed=True, grid_charging_confirmed=True,
        reference="Explicit hypothetical utility-approved non-export PV/storage account; no export compensation assumed")
    if utility == "coserv_texas":
        r["operating_contract"].update(interconnection_confirmed=False, grid_charging_confirmed=False,
            reference="Hypothetical ordinary grid-only CoServ account.")
    elif utility == "pedernales_electric_texas":
        r["operating_contract"].update(interconnection_confirmed=False, grid_charging_confirmed=False,
            reference="Hypothetical ordinary grid-only PEC account.")
    elif utility == "austin_energy":
        r["operating_contract"].update(interconnection_confirmed=False, grid_charging_confirmed=False,
            reference="Hypothetical ordinary grid-only Austin Energy electric account.")
    elif utility in CATALOG_SCENARIO_UTILITIES:
        r["operating_contract"].update(grid_charging_confirmed=False, renewable_only_charging=r["battery"] is not None,
            reference="Hypothetical utility approval for the exact equipment selected, with zero export.")
    if utility.startswith("firstenergy_") or utility in ("duke_energy_kentucky", "delaware_electric_cooperative", "potomac_edison_west_virginia", "wheeling_power_west_virginia", "kentucky_power_kentucky", "northern_virginia_electric_cooperative", "appalachian_power_west_virginia", "pepco_district_of_columbia", "delmarva_delaware", "mon_power_west_virginia", "indiana_michigan_power_michigan", "indiana_michigan_power_indiana", "appalachian_power_virginia","duke_energy_ohio","aes_ohio","duquesne_light_pennsylvania"):
        r["operating_contract"].update(grid_charging_confirmed=False,renewable_only_charging=True)
    r["solar"].update(tilt_degrees=30., azimuth_degrees=180., system_losses_fraction=.14,
                       inverter_efficiency=.96)
    # Read back the generated native series through the same CSV contract as
    # customer imports. This does not transform synthetic data into measured data.
    settings = r["load"]
    grid = build_interval_index(start, end, r["timezone"], r["timestep_minutes"])
    if start.startswith("2025") or custom is not None:
        year=start[:4]
        year_grid = build_interval_index(year+"-01-01", year+"-12-31", r["timezone"], r["timestep_minutes"])
        annual_native = pd.Series(_load(settings, year_grid, kind), index=year_grid.index)
        native = annual_native.reindex(grid.index).to_numpy()
    else:
        native = _load(settings, grid, kind)
    text = pd.DataFrame({"timestamp": grid.index, "native_load_kw": native}).to_csv(index=False, float_format="%.9f")
    settings.update(mode="csv", power_kw=None, archetype=None, csv=text, native_basis_confirmed=True,
        source="Deterministic generic household/office archetype, serialized native interval load; synthetic, not measured or regionally calibrated")
    prepare(r)
    return r


def weather_request(utility):
    lat, lon, _ = SITES[utility]
    return dict(latitude=lat, longitude=lon, year=2025, timezone=data_timezone(utility), timestep_minutes=15)


def prepare_inputs(folder, *, env_file=None, utilities=None, include_va_history=False, va_history_only=False):
    """Retrieve once; validate cached weather without refreshing its bytes."""
    from src.credentials import DEFAULT_ENV_PATH, WEATHER_CREDENTIALS, load_credentials
    from src.local_web.site_inputs import retrieve_weather
    from src.profiles.era5 import fetch_era5, parse_era5
    folder = private_path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    utilities = utilities or tuple(SITES)
    load_credentials(DEFAULT_ENV_PATH if env_file is None else env_file, names=WEATHER_CREDENTIALS)
    previous_file = folder/"weather-input-manifest.json"
    previous = json.loads(previous_file.read_text()) if previous_file.exists() else {}
    manifest = {"created_at": datetime.now(timezone.utc).isoformat(), "sources": deepcopy(previous.get("sources", {}))}
    for utility in utilities:
        if utility in TEXAS_UTILITIES and all(
                plan["equipment_modes"] == ["grid_only"] for plan in adapter(utility).catalog()
                if plan.get("status") == "supported"):
            continue
        path = folder/utility
        path.mkdir(exist_ok=True)
        if utility in YEARLY_ERA5_WINDOWS:
            for year,start,end in YEARLY_ERA5_WINDOWS[utility]:
                file=path/f"era5_{year}.json";key=utility+f"_{year}"
                expected=previous.get("sources",{}).get(key,{}).get("sha256")
                if expected is not None:
                    require(file.exists() and digest(file)==expected,"Prepared exact-year ERA5 bytes changed")
                request=dict(latitude=SITES[utility][0],longitude=SITES[utility][1],start_date=start,end_date=end)
                payload=json.loads(file.read_text()) if file.exists() else fetch_era5(**request,local_timezone=data_timezone(utility))
                expected_dates=dict(start_date=start,end_date=str((pd.Timestamp(end)+pd.DateOffset(days=1)).date()))
                require(all(payload["request"][k]==v for k,v in {**request,**expected_dates}.items()),"Exact-year weather request mismatch; no year/site substitution")
                _,provenance=parse_era5(payload["raw_json"],build_interval_index(start,end,data_timezone(utility),15),request["latitude"],request["longitude"])
                if not file.exists():write_json(file,payload)
                manifest["sources"][key]=dict(sha256=digest(file),provenance=provenance,retrieved_at=payload["retrieved_at"],study_timezone=data_timezone(utility))
            continue
        if utility.startswith("firstenergy_") or utility in ("peco", "dte_electric", "consumers_energy", "ameren_illinois", "ameren_missouri") or utility == "dominion_energy_virginia" and not va_history_only:
            file = path/"era5.json"
            expected = previous.get("sources", {}).get(utility, {}).get("sha256")
            if expected is not None:
                require(file.exists() and digest(file) == expected, "Prepared ERA5 bytes changed; choose a new input folder")
            start,end=("2025-01-01","2025-12-31") if utility.startswith("firstenergy_") or utility in ("peco", "dte_electric", "consumers_energy", "ameren_illinois", "ameren_missouri") else ("2026-09-01","2026-09-30")
            request = dict(latitude=SITES[utility][0], longitude=SITES[utility][1], start_date=start, end_date=end)
            payload = json.loads(file.read_text()) if file.exists() else fetch_era5(**request)
            require(payload["request"]["latitude"] == request["latitude"] and payload["request"]["longitude"] == request["longitude"],
                    "Prepared ERA5 coordinates differ; retrieve the exact site in a new input folder")
            grid = build_interval_index(request["start_date"], request["end_date"], data_timezone(utility), 15)
            _, provenance = parse_era5(payload["raw_json"], grid, request["latitude"], request["longitude"])
            if not file.exists():
                write_json(file, payload)
            manifest["sources"][utility] = {"sha256": digest(file), "provenance": provenance,
                                             "retrieved_at": payload["retrieved_at"]}
        elif utility != "dominion_energy_virginia":
            file = path/"weather.json"
            if file.exists():
                metadata = json.loads(file.read_text())
                require(metadata["request"] == weather_request(utility), "Cached weather request differs")
                require(digest(path/"weather.csv") == metadata["sha256"], "Cached weather bytes changed")
            else:
                metadata = retrieve_weather(path, weather_request(utility))
            manifest["sources"][utility] = metadata
        if utility == "dominion_energy_virginia" and include_va_history:
            # Separate artifacts prevent a2025 study from accidentally reading
            # the current-month ERA5 cache or replacing its source provenance.
            historical = path/"nsrdb_2025"
            historical.mkdir(exist_ok=True)
            file = historical/"weather.json"
            if file.exists():
                metadata = json.loads(file.read_text())
                require(metadata["request"] == weather_request(utility), "Cached historical VA weather request differs")
                require(digest(historical/"weather.csv") == metadata["sha256"], "Cached historical VA weather bytes changed")
            else:
                metadata = retrieve_weather(historical, weather_request(utility))
            manifest["sources"][utility+"_2025"] = metadata
    write_json(folder/"weather-input-manifest.json", manifest)
    return manifest


def attach_weather(app, request, inputs):
    utility = request["site"]["utility"]
    if utility in TEXAS_UTILITIES and request["solar"]["dc_capacity_kw"] == 0:
        prepare(request)
        return request  # Grid-only studies consume no solar weather file.
    source = private_path(inputs)/utility
    va_history = utility == "dominion_energy_virginia" and request["start_date"].startswith("2025-")
    if utility in YEARLY_ERA5_WINDOWS:
        from src.profiles.era5 import parse_era5
        if request["start_date"][:4]!=request["end_date"][:4]:raise ValueError("Select an exact-year regional weather file.")
        payload=json.loads((source/f"era5_{request['start_date'][:4]}.json").read_text())
        lat,lon,_=SITES[utility]
        require(payload["request"]["models"]=="era5" and payload["request"]["latitude"]==lat and payload["request"]["longitude"]==lon,"Exact-year ERA5 source/site mismatch")
        parse_era5(payload["raw_json"],build_interval_index(request["start_date"],request["end_date"],request["timezone"],request["timestep_minutes"]),lat,lon)
        request.update(weather_source="era5",weather_id=None,weather=payload)
    elif utility.startswith("firstenergy_") or utility in ("peco", "dte_electric", "consumers_energy", "ameren_illinois", "ameren_missouri"):
        payload=json.loads((source/"era5.json").read_text())
        from src.profiles.era5 import parse_era5
        lat,lon,_=SITES[utility]
        require(payload["request"]["models"]=="era5" and payload["request"]["latitude"]==lat
            and payload["request"]["longitude"]==lon, "Prepared regional ERA5 source/site mismatch")
        parse_era5(payload["raw_json"],build_interval_index(request["start_date"],request["end_date"],request["timezone"],request["timestep_minutes"]),lat,lon)
        request.update(weather_source="era5",weather_id=None,weather=payload)
    elif utility == "dominion_energy_virginia" and not va_history:
        request.update(weather_source="era5", weather_id=None,
                       weather=json.loads((source/"era5.json").read_text()))
    else:
        if va_history:
            source = source/"nsrdb_2025"
        weather = weather_request(utility)
        if request["start_date"][:4]!=str(weather["year"]) or request["end_date"][:4]!=str(weather["year"]):
            raise ValueError("Prepared NSRDB validation inputs are explicitly2025; no weather-year substitution. Supply supported exact-year inputs through an explicit preparation path.")
        metadata = json.loads((source/"weather.json").read_text())
        require(metadata["request"] == weather, "Historical weather request mismatch")
        require(digest(source/"weather.csv") == metadata["sha256"], "Historical weather checksum mismatch")
        # Application scopes weather IDs to the immutable engine and owner.
        # Rebind unchanged prepared data, then use the normal verified cache path.
        key = hashlib.sha256(json.dumps([app.engine["id"], "weather", weather, None], sort_keys=True).encode()).hexdigest()
        dest = app.store.directory/"weather"/key
        dest.mkdir(parents=True, exist_ok=True)
        for name in ("weather.csv", "weather.json"):
            if (dest/name).exists():
                require(digest(dest/name) == digest(source/name), "Refusing to replace a different pinned weather input")
            else:
                shutil.copyfile(source/name, dest/name)
        write_json(dest/"resource.json", metadata)
        result = app.resource("weather", weather)
        request.update(weather_source="nsrdb", weather_id=result["id"], weather=None)
    prepare(request)
    return request


def checked_bill_scope(bill, utility, account, index, *, allow_va_history=False, allow_ohio_provisional=False,
                       allow_we_duke_provisional=False):
    """Check each plan's complete bill or explicitly documented subtotal."""
    if utility == "coserv_texas":
        from src.billing import coserv_tx
        from src.billing.coserv_tx_rates import base_for_month, rates_for_month
        schedule = account["tariff"]
        service_month = index[0].strftime("%Y-%m")
        billing_month = account["billing_month"][:7]
        customer, energy, base_sources = base_for_month(service_month, schedule)
        rates = rates_for_month(billing_month, schedule)
        imported = bill["import_kwh"]
        expected = {"customer_charge": float(customer), "base_energy": imported * float(energy),
                    "pcrf": imported * float(rates.pcrf), "scrf": imported * float(rates.scrf)}
        lines, metrics = bill["unrounded_lines"], bill["metrics"]
        require(bill["is_complete_bill"] is False and bill["excluded_components"] == list(coserv_tx.EXCLUSIONS)
                and bill["rate_evidence_status"] == "verified" and not bill["rate_assumptions"]
                and bill["export_kwh"] == 0 and bill["next_state"] == {}
                and metrics["retail_supplier"] == account["supply"] and metrics["base_schedule"] == schedule
                and metrics["service_month"] == service_month and metrics["rate_month"] == billing_month
                and metrics["bill_date"] == account["bill_date"] and metrics["scrf_source"] == account["scrf_source"]
                and set((*base_sources, *rates.sources)).issubset(bill["rate_sources"])
                and set(lines) == set(expected) and all(abs(lines[k] - v) < 1e-7 for k, v in expected.items()),
                "CoServ service charges, signed recovery factors, dates, provenance or recurring scope differ")
        if schedule == "COM":
            require(metrics["demand_interval_minutes"] == 15 and 0 <= metrics["peak_kw"] < 35
                    and metrics["demand_source"] == account["demand_source"],
                    "CoServ Commercial requires an assigned meter and maximum 15-minute demand below 35 kW")
        return "verified_charges_subtotal", sorted(coserv_tx.EXCLUSIONS)
    if utility == "pedernales_electric_texas":
        from src.billing import pec_tx
        from src.billing.pec_tx_rates import rates_for_month
        schedule = account["tariff"]
        month = index[0].strftime("%Y-%m")
        rates = rates_for_month(month, schedule)
        lines = bill["unrounded_lines"]
        metrics = bill["metrics"]
        imported = bill["import_kwh"]
        expected = {"service_availability": float(rates.availability),
                    "delivery": imported * float(rates.delivery),
                    "flat_base_power": imported * float(rates.base_power),
                    "tcos": imported * float(rates.tcos)}
        if schedule == "RFR":
            expected.update(ebilling_credit=-float(rates.paperless_credit) if account["ebilling_credit"] else 0.,
                            edraft_credit=-float(rates.bank_draft_credit) if account["edraft_credit"] else 0.)
        require(bill["is_complete_bill"] is False and bill["excluded_components"] == list(pec_tx.EXCLUSIONS)
                and bill["rate_evidence_status"] == "verified" and not bill["rate_assumptions"]
                and set(rates.sources).issubset(bill["rate_sources"]) and bill["export_kwh"] == 0
                and metrics["retail_supplier"] == account["supply"] and metrics["rate_month"] == month
                and metrics["bill_date"] == account["bill_date"] and set(lines) == set(expected)
                and all(abs(lines[key] - value) < 1e-7 for key, value in expected.items()),
                "PEC service-month charges, sources, grid import or subtotal scope differ")
        if schedule in ("SP1", "SP3"):
            prior = metrics["prior_peaks_kw"]
            peak = metrics["current_peak_kw"]
            average = (sum(prior.values()) + peak) / 12
            state = bill["next_state"]
            expected_history = dict(sorted(prior.items())[1:])
            expected_history[month] = peak
            require(len(prior) == 11 and average < 50 and abs(metrics["rolling_average_kw"] - average) < 1e-9
                    and (max(peak, *prior.values()) < 50 or metrics["retained_class_source"])
                    and state["through_month"] == month and state["monthly_hourly_peaks_kw"] == expected_history,
                    "PEC Small Power demand history, rolling eligibility or dated class decision differs")
        else:
            require(bill["next_state"] == {}, "Unexpected PEC residential meter history")
        return "verified_charges_subtotal", sorted(pec_tx.EXCLUSIONS)
    if utility == "austin_energy":
        from src.billing.austin_energy_rates import rates_for_month
        rate_month = account["bill_date"][:7]
        schedule = account["tariff"]
        rates = rates_for_month(rate_month, schedule)
        metrics = bill["metrics"]
        require(bill["is_complete_bill"] is True and not bill["excluded_components"]
                and bill["rate_evidence_status"] == "verified" and not bill["rate_assumptions"]
                and bill["next_state"] == {} and set(rates.sources).issubset(bill["rate_sources"])
                and metrics["base_schedule"] == schedule and metrics["retail_supplier"] == "Austin Energy"
                and metrics["bill_date"] == account["bill_date"] and metrics["rate_month"] == rate_month
                and metrics["psa_usd_per_kwh"] == float(rates.psa)
                and metrics["psa_adjustment_usd_per_kwh"] == float(rates.psa_adjustment),
                "Austin Energy bill date, PSA provenance, ordinary electric charges or tax scope differs")
        if schedule == "SV2":
            peak = metrics["billed_demand_kw"]
            require(metrics["assignment_year"] == int(rate_month[:4]) and 10 <= metrics["prior_summer_average_kw"] < 300
                    and .9 <= metrics["peak_power_factor"] <= 1
                    and abs(bill["unrounded_lines"]["demand"] - peak * float(rates.demand_per_kw)) < 1e-7
                    and abs(bill["unrounded_lines"]["regulatory"] - peak * float(rates.regulatory_per_kw)) < 1e-7,
                    "Austin SV2 assignment, metered demand or kW-based charges differ")
        if schedule == "SV1":
            require(metrics["assignment_year"] == int(rate_month[:4]) and metrics["prior_summer_average_kw"] < 10,
                    "SV1 requires the annual secondary assignment and prior summer average below 10 kW")
        return "complete_utility_bill", []
    if utility == "cps_energy":
        from src.billing import cps_energy
        from src.billing.cps_energy_rates import rates_for_month
        month = account["billing_month"][:7]
        schedule = account["tariff"]
        factors = rates_for_month(month, schedule)
        metrics = bill["metrics"]
        require(bill["is_complete_bill"] is False and bill["excluded_components"] == list(cps_energy.EXCLUSIONS)
                and bill["rate_evidence_status"] == "verified" and not bill["rate_assumptions"]
                and metrics["base_schedule"] == schedule and metrics["bill_date"] == account["bill_date"]
                and metrics["billing_month"] == account["billing_month"]
                and metrics["base_tariff_sha256"] == cps_energy.BASE_HASHES[schedule]
                and metrics["adjustment_source_sha256"] == list(factors.source_sha256)
                and set(factors.sources).issubset(bill["rate_sources"])
                and metrics["fuel_usd_per_kwh"] == float(factors.fuel)
                and metrics["regulatory_usd_per_kwh"] == float(factors.regulatory),
                "CPS schedule, monthly adjustment sources or recurring subtotal scope differs")
        return "verified_charges_subtotal", sorted(cps_energy.EXCLUSIONS)
    if utility in ("centerpoint_houston_texas", "aep_texas_central", "texas_new_mexico_power"):
        module = adapter(utility)
        if module.BUSINESS.supports(account["tariff"]):
            offer = module.BUSINESS.offers[account["tariff"]]
            metrics = bill["metrics"]
            require(metrics["efl_sha256"] == offer["sha256"] and offer["source"] in bill["rate_sources"]
                    and metrics["delivery_schedule"] == offer["schedule"]
                    and metrics["scheduled_read"] == index[-1].date().isoformat()
                    and metrics["delivery_bill_date"] == module.BUSINESS.delivery_invoice(index[-1].date()).isoformat(),
                    "The signed EFL, filed schedule or separate invoice date differs")
        else:
            require(bill["next_state"] == {}, "Unexpected state on a Texas non-demand plan")
        require(bill["is_complete_bill"] is False and bill["excluded_components"] == list(module.EXCLUSIONS)
                and bill["rate_evidence_status"] == "verified"
                and not bill["rate_assumptions"] and bill["rate_sources"]
                and bill["metrics"]["retail_supplier"] == account["supply"]
                and bill["metrics"]["bill_date"] == account["bill_date"],
                "Texas retail contract, documented charges or subtotal scope differs")
        return "verified_charges_subtotal", sorted(module.EXCLUSIONS)
    if utility == "oncor_texas":
        from src.billing.oncor_tx import EXCLUSIONS
        subtotal = account["tax_treatment"] == "pretax_subtotal"
        excluded = list(EXCLUSIONS) if subtotal else []
        require(bill["is_complete_bill"] is (not subtotal) and bill["excluded_components"] == excluded
                and bill["rate_evidence_status"] == "verified" and bill["metrics"]["bill_date"] == account["bill_date"]
                and bill["metrics"]["retail_supplier"] == account["supply"]
                and bill["rate_sources"] and not bill["rate_assumptions"], "Oncor EFL, tax scope or enrollment differs")
        if bill["metrics"]["oncor_schedule"] != "secondary_gt_10_kw":
            require(bill["next_state"] == {}, "Unexpected Oncor billing state")
        return ("verified_charges_subtotal" if subtotal else "complete_utility_bill"), sorted(excluded)
    if utility=="aes_ohio":
        from src.billing.aes_ohio import cycle_review, SEASONAL_MONTHS, LLF_BOUNDARY_USD
        from src.billing.aes_ohio_rates import rates_on
        cycle=cycle_review(account,index);m=bill.get("metrics",{});r=rates_on(cycle["service_start"],account["tariff"],bill_date=account["bill_date"])
        require(bill.get("is_complete_bill") is True and bill.get("excluded_components")==[]
                and bill.get("rate_evidence_status")=="verified" and bill.get("rate_assumptions")==[]
                and bill.get("assumption_model") is None and m.get("rates")==r
                and m.get("source_versions")==r["source_versions"] and m.get("supply_source_grade")==r["supply_source_grade"]
                and m.get("quantity_basis")=="raw_interval_energy_no_unsourced_meter_rounding"
                and m.get("rounded_cash_optimum_claimed") is False
                and m.get("state_tax_cat_gross_up_applied") is False and m.get("additional_tax_percentage_applied") is False
                and m.get("excise_tax_thresholds_kwh")==cycle["excise_tax_thresholds_kwh"],
                "AES source grade, raw quantity, statutory tax or complete-bill scope differs")
        raw=bill["unrounded_lines"];base=sum(raw[k] for k in ("distribution_customer","distribution_energy","distribution_demand"))
        require(abs(base-m["base_distribution_usd"])<1e-7
                and abs(raw["infrastructure_investment"]-base*r["infrastructure_percent"]/100.)<1e-7
                and abs(raw["distribution_investment"]-base*r["distribution_investment_percent"]/100.)<1e-7
                and abs(raw["tax_savings"]-base*r["tax_savings_percent"]/100.)<1e-7
                and raw["customer_refund"]==0. and raw["minimum_adjustment"]==0.,
                "AES selected distribution rider/minimum or one-time refund arithmetic differs")
        if account["billing_month"] >= "2026-09-01":
            require(m.get("d43_refund_status")=="confirmed_received_once_before_cycle"
                    and account.get("d43_refund_resolved_confirmed") is True
                    and m.get("d43_refund_received_date")==account["d43_refund_received_date"]
                    and m.get("d43_refund_received_usd")==account["d43_refund_received_usd"],
                    "AES later cycles require independently documented prior one-time D43 receipt")
        if account["tariff"]=="D19":
            history=m.get("demand_history_used",[])
            floor=.75*max((h["maximum_kw"] for h in history if pd.Timestamp(h["month"]).month in SEASONAL_MONTHS),default=0.)
            demand=max(m["actual_30_minute_peak_kw"],floor)
            normal=demand*(r["distribution_demand"]+r["transmission_demand"])+bill["import_kwh"]*r["transmission_energy"]
            capped=bill["import_kwh"]*r["low_load_combined"]
            distribution_difference=abs(demand*r["distribution_demand"]-bill["import_kwh"]*r["low_load_distribution"])
            require(len(history)==11 and abs(m["billing_demand_kw"]-demand)<1e-7 and abs(m["ratchet_floor_kw"]-floor)<1e-7
                    and m["low_load_factor_applied"]==(normal>capped)
                    and (abs(normal-capped)>LLF_BOUNDARY_USD or distribution_difference<=1e-7)
                    and bill["next_state"]["history"]==history[1:]+[dict(month=account["billing_month"],maximum_kw=m["actual_30_minute_peak_kw"])],
                    "AES30-minute seasonal actual-history ratchet, shared low-load branch or carried actual peak differs")
        else:
            require(bill["next_state"]=={} and m["billing_demand_kw"]==0.,"AES residential state/demand changed")
        return "complete_utility_bill",[]
    if utility=="firstenergy_ohio_toledo":
        from src.billing.toledo_oh import cycle_review
        cycle=cycle_review(account,index);m=bill.get("metrics",{});r=m.get("rates",{})
        require(bill.get("is_complete_bill") is True and bill.get("excluded_components")==[]
                and bill.get("rate_evidence_status")=="verified" and bill.get("assumption_model") is None
                and bill.get("rate_assumptions")==[] and m.get("rounded_cash_optimum_claimed") is False
                and m.get("quantity_basis")=="raw_interval_energy_no_unsourced_meter_rounding"
                and m.get("demand_history_ratchet_applied") is False
                and m.get("additional_tax_percentage_applied") is False
                and m.get("state_tax_thresholds_kwh")==cycle["state_tax_thresholds_kwh"]
                and m.get("source_versions")==r.get("source_versions"),"Toledo ordinary component/source/quantity/tax scope differs")
        demand=0. if account["tariff"]=="RS" else max(m["actual_15_minute_peak_kw"],5.,account["contract_demand_kw"])
        require(abs(m["billing_demand_kw"]-demand)<1e-7 and bill.get("next_state")=={},
                "Toledo measured15-minute demand/contract floor or unsupported carried state differs")
        base=sum(bill["unrounded_lines"][k] for k in ("distribution_customer","distribution_energy","distribution_demand"))
        dcr_basis=base if r["dcr_basis"]=="base_distribution" else bill["import_kwh"] if account["tariff"]=="RS" else demand
        require(abs(bill["unrounded_lines"]["delivery_capital"]-r["dcr"]*dcr_basis)<1e-8,
                "Toledo DCR base-only percentage or energy/demand basis differs")
        return "complete_utility_bill",[]
    if utility=="firstenergy_ohio_illuminating":
        from src.billing.illuminating_oh import cycle_review
        cycle=cycle_review(account,index);m=bill.get("metrics",{});r=m.get("rates",{})
        require(bill.get("is_complete_bill") is True and bill.get("excluded_components")==[]
                and bill.get("rate_evidence_status")=="verified" and bill.get("assumption_model") is None
                and bill.get("rate_assumptions")==[] and m.get("rounded_cash_optimum_claimed") is False
                and m.get("quantity_basis")=="raw_interval_energy_no_unsourced_meter_rounding"
                and m.get("demand_history_ratchet_applied") is False
                and m.get("additional_tax_percentage_applied") is False
                and m.get("state_tax_thresholds_kwh")==cycle["state_tax_thresholds_kwh"]
                and m.get("source_versions")==r.get("source_versions"),"CEI ordinary component/source/quantity/tax scope differs")
        demand=0. if account["tariff"]=="RS" else max(m["actual_30_minute_peak_kw"],5.,account["contract_demand_kw"])
        require(abs(m["billing_demand_kw"]-demand)<1e-7 and bill.get("next_state")=={},
                "CEI measured demand/contract floor or unsupported carried state differs")
        base=sum(bill["unrounded_lines"][k] for k in ("distribution_customer","distribution_energy","distribution_demand"))
        dcr_basis=base if r["dcr_basis"]=="base_distribution" else bill["import_kwh"] if account["tariff"]=="RS" else demand
        require(abs(bill["unrounded_lines"]["delivery_capital"]-r["dcr"]*dcr_basis)<1e-8,
                "CEI DCR base-only percentage or energy/demand basis differs")
        return "complete_utility_bill",[]
    if utility=="duquesne_light_pennsylvania":
        from src.billing.duquesne_pa import cycle_review
        cycle_review(account,index);m=bill.get("metrics",{});r=m.get("rates",{})
        require(bill.get("is_complete_bill") is True and bill.get("excluded_components")==[]
                and bill.get("rate_evidence_status")=="verified" and bill.get("assumption_model") is None
                and bill.get("rate_assumptions")==[] and m.get("rounded_cash_optimum_claimed") is False
                and m.get("quantity_basis")=="raw_interval_energy_no_unsourced_meter_rounding"
                and m.get("additional_grt_percentage_applied") is False
                and m.get("source_versions")==r.get("source_versions"),"Duquesne ordinary component/source/quantity scope differs")
        require(abs(bill["unrounded_lines"]["distribution_dsic"]-m["dsic_basis_usd"]*r["dsic_fraction"])<1e-8
                and abs(bill["unrounded_lines"]["distribution_state_tax_adjustment"]-m["stas_distribution_basis_usd"]*r["stas_distribution_fraction"])<1e-8,
                "Duquesne distribution DSIC/STAS bases do not reconcile")
        if account["tariff"]=="GS":
            require(m.get("minimum_charge_domain")=="restricted_inactive_GS_ambiguity_bound_no_minimum_added"
                    and m.get("raw_import_kwh",1001.)<=1000.+1e-7 and m.get("actual_15_minute_peak_kw",6.)<=5.+1e-7,
                    "Duquesne GS exceeded independently confirmed non-demand/minimum scope")
        return "complete_utility_bill",[]
    if utility in ("firstenergy_pa_met_ed", "firstenergy_pa_penelec", "firstenergy_pa_penn_power"):
        model=adapter(utility);JANUARY_GS_EXCLUSION=model.JANUARY_GS_EXCLUSION;cycle_review=model.cycle_review;rates_on=model.rates_on
        expected=cycle_review(account,index);r=rates_on(expected["service_start"],account["tariff"]);m=bill.get("metrics",{});res=account["tariff"]=="RS"
        excluded=[JANUARY_GS_EXCLUSION] if not res and account["bill_date"][:7]=="2025-01" else []
        require(bill.get("is_complete_bill") is (not excluded) and bill.get("excluded_components")==excluded
                and bill.get("rate_evidence_status")=="verified" and bill.get("assumption_model") is None and bill.get("rate_assumptions")==[]
                and m.get("quantity_basis")=="raw_import_energy_no_unsourced_quantity_rounding"
                and m.get("objective_scope")=="unrounded_verified_component_charges"
                and m.get("rounded_cash_optimum_claimed") is False and m.get("additional_grt_percentage_applied") is False
                and m.get("monthly_charge_factor")==1. and m.get("partial_period_proration_applied") is False
                and m.get("source_versions")==r["source_versions"],
                "Met-Ed source scope, raw quantities, current-tax/refund exclusion and unrounded proof labels must remain explicit")
        raw=bill["unrounded_lines"];base=raw["distribution_customer"]+raw["distribution_energy"]
        current=sum(v for k,v in raw.items() if k not in ("sales_tax","january_refund"))
        require(abs(m.get("current_tariff_before_sales_tax_usd",float("inf"))-current)<1e-6
                and abs(raw["tcja"]-base*r["tcja_fraction"])<1e-6
                and abs(raw["distribution_dsic"]-m["dsic_basis_usd"]*r["dsic_fraction"])<1e-6
                and abs(raw["state_tax_adjustment"]-m["stas_basis_usd"]*r["stas_fraction"])<1e-6
                and abs(raw["sales_tax"]-(0. if res else current*.06))<1e-6
                and m.get("current_charge_minimum_domain_verified") is True and current>=r["customer"]-1e-7
                and m.get("january_refund_sales_tax_status")==("unverified_excluded" if excluded else "not_applicable")
                and bill["next_state"].get("through_month")==account["billing_month"]
                and type(bill["next_state"].get("january_refund_applied")) is bool,
                "Met-Ed DSIC/TCJA/STAS/current-sales-tax bases, inactive minimum and refund-state reconciliation changed")
        if res:
            require(account.get("solely_residential_use_confirmed") is True
                    and account.get("rs_special_demand_inactive_confirmed") is True
                    and m.get("rs_special_demand_inactive_verified") is True
                    and m.get("actual_15_minute_peak_kw",26.)<=25.+1e-7
                    and bill["next_state"].get("rs_peak_upper_bound_kw")==25.
                    and raw.get("distribution_special_demand")==0.,"Met-Ed RS special-demand and inherited excess-ratchet domain must remain inactive")
        else:
            require(account.get("gs_small_confirmed") is True and account.get("metering")=="non_demand_billed"
                    and 0.<=bill["import_kwh"]<=1500.+1e-7
                    and bill["next_state"].get("gs_qualification_upper_bound_kwh")==1500.,
                    "Met-Ed GS Company-retained qualification envelope must not reset from optimized imports")
        if utility in ("firstenergy_pa_penelec","firstenergy_pa_penn_power"):
            independent_dsic_basis=sum(v for k,v in raw.items() if k not in ("supply","distribution_dsic","state_tax_adjustment","sales_tax","january_refund"))
            independent_stas_basis=sum(v for k,v in raw.items() if k not in ("state_tax_adjustment","sales_tax","january_refund"))
            require(abs(m["dsic_basis_usd"]-independent_dsic_basis)<1e-6
                    and abs(m["stas_basis_usd"]-independent_stas_basis)<1e-6,
                    "Penelec DSIC/STAS bases must independently include every applicable delivery rider including LEDC")
            require(abs(raw.get("led_conversion",float("inf"))-bill["import_kwh"]*r["ledc_kwh"])<1e-6
                    and m.get("ledc_usd_kwh")==r["ledc_kwh"]
                    and m.get("ledc_applicability_status")==r["source_versions"]["LEDC"].get("status","FILED_EFFECTIVE_PRICE")
                    and m.get("ledc_start_window_interpretation")==r["source_versions"]["LEDC"].get("interpretation"),
                    "Penelec mandatory LEDC and original first-April-window non-applicability interpretation must remain explicit")
            if not res:
                require(account.get("gs_fixed_imputed_usage_excluded_confirmed") is True
                        and account.get("gs_no_demand_meter_confirmed") is True
                        and m.get("gs_fixed_imputed_usage_excluded_verified") is True,
                        "Penelec GS-S ordinary actual metering/no-demand-meter branch must exclude fixed/imputed usage")
            if account["bill_date"][:7]=="2025-01":
                require(account.get("january_refund_eligibility_confirmed") is True
                        and bool(account.get("refund_eligibility_source"," ").strip())
                        and m.get("january_refund_entitlement_confirmed") is True,
                        "Penelec January refund entitlement must be independently documented")
        if utility=="firstenergy_pa_penn_power" and not res:
            require(account.get("gs_no_qualifying_gsds_history_confirmed") is True
                    and bool(account.get("gs_gsds_history_source","").strip())
                    and m.get("gs_gsds_history_independently_reviewed") is True
                    and m.get("gsds_history_lookback_policy")=="full_qualifying_history_no_invented_twelve_month_cutoff",
                    "Penn Power GSDS/hourly assignment needs independently reviewed full qualifying history, not a PV/current-load or invented lookback inference")
            if account["bill_date"][:7]=="2025-01":
                require(account.get("legacy_gs_refund_entitlement_confirmed") is True
                        and m.get("legacy_gs_refund_entitlement_confirmed") is True,
                        "Penn Power January GS requires separate historicalGS-row exact4.84 refund entitlement; current GS-S class is insufficient")
        return ("verified_charges_subtotal" if excluded else "complete_utility_bill"),excluded
    if utility == "rockland_electric_new_jersey":
        from src.billing.rockland_nj import cycle_review
        expected=cycle_review(account,index);m=bill.get("metrics",{});res=account["tariff"]=="SC1"
        require(bill.get("is_complete_bill") is True and bill.get("excluded_components")==[]
                and bill.get("rate_evidence_status")=="verified" and bill.get("assumption_model") is None
                and bill.get("rate_assumptions")==[] and bill.get("next_state")=={}
                and m.get("quantity_basis")=="raw_import_energy_no_unsourced_quantity_rounding"
                and m.get("objective_scope")=="unrounded_ordinary_component_charges"
                and m.get("whole_cycle_block_kwh")== (600. if res else None)
                and m.get("monthly_charge_factor")==1. and m.get("partial_period_proration_applied") is False
                and m.get("reconciliation_clock")==expected["reconciliation_clock"]
                and m.get("minimum_inactive_domain_verified") is True
                and bill["unrounded_total_usd"]>=m.get("monthly_minimum_usd",float("inf"))-1e-7
                and bill["total_usd"]>=m["monthly_minimum_usd"]
                and m.get("additional_tax_percentage_applied") is False and m.get("rounded_cash_optimum_claimed") is False,
                "Rockland requires verified October ordinary charges, matched billing-month reconciliation, whole monthly blocks, inactive minimum and explicit unrounded proof scope")
        require(account.get("county")=="Bergen" and account.get("service_division")=="eastern"
                and account.get("no_ami_opt_out_fee_confirmed") is True,
                "Rockland no special/AMI fees and Bergen/Eastern account scope must remain explicit")
        if not res:
            require(account.get("sc2_non_demand_confirmed") is True
                    and account.get("metering")=="metered_non_demand_billed"
                    and all(bill["lines"].get(k)==0. for k in ("distribution_demand","transmission_demand","bgs_generation_demand","ciep_standby_fee")),
                    "Rockland SC2 retained non-demand BILLING must not silently become metered-demand/CIEP service")
        return "complete_utility_bill",[]
    if utility == "jcpl_new_jersey":
        from src.billing.jcpl_nj import cycle_review
        expected = cycle_review(account, index); m = bill.get("metrics", {})
        require(bill.get("is_complete_bill") is True and bill.get("excluded_components") == []
                and bill.get("rate_evidence_status") == "verified" and bill.get("assumption_model") is None
                and bill.get("rate_assumptions") == []
                and m.get("quantity_basis") == "raw_import_energy_no_unsourced_quantity_rounding"
                and m.get("linear_allocation_basis") == expected["linear_allocation_basis"]
                and m.get("whole_cycle_block_kwh") == (600. if account["tariff"] == "RS" else 1000.)
                and m.get("unchanged_monthly_blocks_verified") is True
                and m.get("monthly_charge_factor") == 1. and m.get("partial_period_proration_applied") is False
                and m.get("additional_tax_percentage_applied") is False
                and m.get("rounded_cash_optimum_claimed") is False,
                "JCP&L evidence must retain complete conditional ordinary charges, actual service-energy allocation, whole monthly blocks and unrounded proof scope")
        if account["tariff"] == "GS":
            require(account.get("gs_no_demand_meter_confirmed") is True
                    and account.get("gs_minimum_domain_confirmed") is True
                    and account.get("demand_method") == "utility_no_meter"
                    and m.get("gs_minimum_inactive_verified") is True
                    and 0. <= m.get("actual_15_minute_peak_kw", 11.) <= 10.+1e-7
                    and 0. <= m.get("opening_conservative_peak_bound_kw", 11.) <= 10.
                    and m["actual_15_minute_peak_kw"] <= bill["next_state"].get("gs_history_peak_upper_bound_kw", -1.)+1e-7
                    and 0. <= bill["next_state"].get("gs_history_peak_upper_bound_kw", 11.) <= 10.+1e-7
                    and bill["next_state"].get("through_month") == account["billing_month"]
                    and all(bill["lines"].get(k) == 0. for k in ("distribution_demand", "minimum_demand", "reactive_demand")),
                    "JCP&L GS must retain utility no-meter classification, independently bounded actual history/contract and inactive excess10 demand/minimum charges")
        return "complete_utility_bill", []
    if utility == "atlantic_city_electric_new_jersey":
        from src.billing.atlantic_city_electric import cycle_review, RAW_OBJECTIVE
        cycle_review(account, index)
        metrics = bill.get("metrics", {}); residential = account["tariff"] == "RS"
        require(bill.get("is_complete_bill") is True and bill.get("excluded_components") == []
                and bill.get("rate_evidence_status") == "verified"
                and bill.get("assumption_model") is None and bill.get("rate_assumptions") == []
                and metrics.get("optimization_objective_scope") == ("unrounded_rs_component_charges" if residential else RAW_OBJECTIVE)
                and metrics.get("quantity_basis") == ("raw_rs_energy" if residential else "filed_nearest_quantities_no_half_ties")
                and metrics.get("rounded_cash_optimum_claimed") is False
                and metrics.get("additional_tax_percentage_applied") is False,
                "ACE evidence must retain complete ordinary charges, final quantity rules and explicit pre-rounding objective proof limits")
        return "complete_utility_bill", []
    if utility == "potomac_edison_maryland":
        from src.billing.potomac_edison_md import evidence, excluded_components
        expected = evidence(index, account); residential = account["tariff"] == "R"
        exclusions = excluded_components(account["tariff"])
        require(bill.get("is_complete_bill") is residential
                and bill.get("excluded_components") == exclusions
                and all(bill.get(k) == expected[k] for k in expected if k != "objective_scope")
                and bill["metrics"].get("state_sales_tax_status") == ("residential_filed_schedule_exempt" if residential else "excluded_unresolved_compound_base_and_statutory_brackets"),
                "Potomac Edison evidence must retain complete ordinary R or the exact G transmission minimum/capacity and state-tax exclusions")
        if not residential:
            require(account.get("subtotal_scope_confirmed") is True
                    and bill["metrics"].get("demand_method") == "unmetered"
                    and bill["metrics"].get("distribution_minimum_inactive_verified") is True
                    and bill["metrics"].get("minimum_capacity_conservative_upper_kw", 100.) <= 7.5+1e-7
                    and bill["metrics"].get("transmission_minimum_capacity_status") == "excluded_unverified_combination_and_rounding"
                    and any("G verified-charge subtotal excludes" in w for w in bill.get("warnings", [])),
                    "Potomac Edison G must retain the bounded unmetered domain, source history and exact subtotal exclusions")
        return ("complete_utility_bill" if residential else "verified_charges_subtotal"), sorted(exclusions)
    if utility == "delmarva_maryland":
        from src.billing.delmarva_md import evidence, excluded_components
        expected_evidence = evidence(index, account)
        expected_exclusions = excluded_components(account["tariff"])
        require(bill.get("is_complete_bill") is False
                and account.get("subtotal_scope_confirmed") is True
                and all(bill.get(k) == expected_evidence[k] for k in expected_evidence if k != "objective_scope")
                and bill.get("excluded_components") == expected_exclusions
                and bill["metrics"].get("state_sales_tax_status") == ("residential_filed_schedule_exempt" if account["tariff"] == "R" else "excluded_unresolved_compound_base_and_statutory_brackets")
                and any("Delmarva verified-charge subtotal excludes" in w for w in bill.get("warnings", [])),
                "Delmarva evidence must retain exact plan-specific exclusions; an incomplete subtotal cannot become a complete bill")
        if account["tariff"] == "SGS-S":
            require(account.get("demand_method") == "utility_estimate"
                    and bill["metrics"].get("demand_method") == "utility_estimate"
                    and abs(bill["metrics"]["estimated_billing_demand_kw"]-bill["import_kwh"]/175.) < 1e-7,
                    "Delmarva SGS-S evidence requires the retained utility-assigned E.3 estimated-demand method")
        return "verified_charges_subtotal", sorted(expected_exclusions)
    if utility == "pepco_maryland":
        from src.billing.pepco_md import evidence, excluded_components
        expected_evidence = evidence(index, account)
        expected_exclusions = excluded_components(account["tariff"])
        require(bill.get("is_complete_bill") is False
                and account.get("subtotal_scope_confirmed") is True
                and all(bill.get(k) == expected_evidence[k] for k in expected_evidence if k != "objective_scope")
                and bill.get("excluded_components") == expected_exclusions
                and bill["metrics"].get("state_sales_tax_status") == ("residential_filed_schedule_exempt" if account["tariff"] == "R" else "excluded_unresolved_compound_base_and_statutory_brackets")
                and any("Pepco verified-charge subtotal excludes" in w for w in bill.get("warnings", [])),
                "Pepco evidence must retain its exact plan-specific credits or state-tax exclusions; an incomplete subtotal cannot become a complete bill")
        return "verified_charges_subtotal", sorted(expected_exclusions)
    if utility in ("we_energies_wisconsin", "duke_energy_indiana"):
        expected = adapter(utility).evidence(pd.DatetimeIndex(index), account)
        require(all(bill.get(k) == expected[k] for k in expected),
                "We/Duke evidence must retain intact component assumptions derived from the account and dates")
        if expected["rate_evidence_status"] == "provisional":
            require(allow_we_duke_provisional
                    and account.get("rate_evidence_mode") == "provisional_2025"
                    and account.get("provisional_assumptions_accepted") is True
                    and expected.get("rate_assumptions")
                    and any("Provisional historical estimate" in w for w in bill.get("warnings", [])),
                    "Provisional We/Duke bills require explicit opt-in and intact component assumptions")
            return "provisional_modeled_bill", []
    if bill.get("rate_evidence_status")=="provisional":
        if utility == "peco":
            from src.billing.peco import ALLOCATION_MODEL, allocation_evidence
            expected = allocation_evidence(account, index)
            require(account.get("rate_evidence_mode") == "provisional_cycles_v1"
                    and account.get("provisional_assumptions_accepted") is True
                    and bill.get("assumption_model") == ALLOCATION_MODEL
                    and bill.get("rate_assumptions")
                    and all(bill.get(k) == expected[k] for k in expected)
                    and any("Provisional PECO billing estimate" in w for w in bill.get("warnings", [])),
                    "Provisional PECO bills require explicit opt-in and intact allocation provenance")
            return "provisional_modeled_bill", []
        from src.billing.firstenergy_oh_provisional import MODEL, evidence
        expected=evidence(pd.DatetimeIndex(index),account)
        require(allow_ohio_provisional and utility=="firstenergy_ohio_edison"
                and account.get("rate_evidence_mode")=="provisional_2025"
                and account.get("provisional_assumptions_accepted") is True
                and bill.get("assumption_model")==MODEL and bill.get("rate_assumptions")
                and bill["rate_assumptions"]==expected["rate_assumptions"]
                and any("Provisional historical estimate" in w for w in bill.get("warnings",[])),
                "Provisional historical bills require explicit Ohio opt-in and intact assumption provenance")
        return "provisional_modeled_bill", []
    if bill["is_complete_bill"]:
        return "complete_utility_bill", []
    if utility == "bge_maryland":
        from src.billing.bge_md import RELIEF_EXCLUSION, evidence
        expected_evidence = evidence(index, account)
        require(account["tariff"] == "R"
                and account.get("relief_policy") == "exclude_account_specific_refunds"
                and all(bill.get(k) == expected_evidence[k] for k in expected_evidence if k != "objective_scope")
                and bill.get("excluded_components") == [RELIEF_EXCLUSION]
                and bill["metrics"].get("relief_policy") == account["relief_policy"]
                and any("subtotal excludes account-specific legislative relief" in w for w in bill.get("warnings", [])),
                "BGE residential evidence must retain exactly its disclosed account-specific fixed-refund exclusion")
        return "verified_charges_subtotal", [RELIEF_EXCLUSION]
    idx = pd.DatetimeIndex(index)
    expected = {"sales_use_tax_surcharge", "local_utility_consumer_tax"}
    if idx[-1].date() < pd.Timestamp("2025-08-16").date():
        expected.add("consumption_tax_before_2025_08_16")
    require(allow_va_history and utility == "dominion_energy_virginia"
            and account["tariff"] in ("VA-1", "VA-GS1")
            and idx[0].year == idx[-1].year == 2025
            and bill["metrics"].get("rate_version") == "dominion_va_2025_dated_components"
            and set(bill.get("excluded_components", [])) == expected
            and set(bill["metrics"].get("historical_tax_components_excluded", [])) == expected
            and not expected.intersection(bill["lines"])
            and ("consumption_tax" in bill["lines"]) == (idx[-1].date() >= pd.Timestamp("2025-08-16").date())
            and any("Missing decision-dependent taxes" in warning for warning in bill.get("warnings", [])),
            "The tariff bill is an incomplete subtotal outside the explicitly allowed VA2025 tax scope")
    return "verified_charges_subtotal", sorted(expected)


def check_assumption_download(row, model, assumption):
    """Require the saved CSV to retain values AND source/date provenance."""
    require(row.get("assumption_model") == model and row.get("assumption_id") == assumption["id"],
            "Downloaded assumption identity/model changed")
    for key, expected in assumption.items():
        if key == "id":
            continue
        require(key in row, "Downloaded assumption provenance is missing "+key)
        actual = json.loads(row[key]) if isinstance(expected, (dict, list)) else row[key]
        require(actual == expected, "Downloaded assumption provenance changed: "+key)


def expected_scenarios(utility, plan_id):
    if utility in CATALOG_SCENARIO_UTILITIES:
        plan = next(p for p in adapter(utility).catalog() if p["id"] == plan_id)
        return tuple(plan["equipment_modes"])
    return SCENARIOS


def audit(directory, request, engine_id, *, allow_va_history=False, allow_ohio_provisional=False,
          allow_we_duke_provisional=False):
    """Rebill each cycle and verify continuous physical and billing state."""
    directory = Path(directory)
    result = json.loads((directory/"result.json").read_text())
    grid, native, cycles, equipment = prepare(request)
    index, dt = grid.index, grid.timestep_hours
    require(result["engine_id"] == engine_id, "Worker engine differs from the pin")
    utility = request["site"]["utility"]
    require(result["ac_validation"]["status"] == "completed", "Representative circuit was not evaluated")
    scenarios = expected_scenarios(utility, request["account"]["tariff"])
    require(Counter(row["scenario"] for row in result["ac_validation"]["scenarios"]) == Counter(scenarios),
            "Electrical scenarios differ from the required plan equipment coverage")
    inputs = pd.read_csv(directory/"inputs.csv")
    require(pd.DatetimeIndex(pd.to_datetime(inputs.timestamp, utc=True)).equals(index.tz_convert("UTC")), "Input timestamp grid changed")
    require(np.allclose(inputs.native_load_kw, native, atol=1e-8, rtol=0), "Native input changed")
    comparison = pd.read_csv(directory/"comparison.csv").set_index("scenario")
    saved_lines = pd.read_csv(directory/"billing-components.csv")
    saved_cycles = pd.read_csv(directory/"billing-cycles.csv")
    rows, lines, physics = [], [], []
    require(Counter(comparison.index) == Counter(scenarios), "Bill comparison omits or adds a required scenario")
    for scenario in scenarios:
        outcomes = result["optimization"][scenario]["cycles"]
        require(len(outcomes) == len(cycles), "Optimizer lost a billing cycle")
        require(all(x["cost_optimum_proven"] is not False for x in outcomes), "Primary optimum was not proven")
        dispatch = pd.read_csv(directory/f"dispatch-{scenario}.csv")
        require(pd.DatetimeIndex(pd.to_datetime(dispatch.timestamp, utc=True)).equals(index.tz_convert("UTC")), "Dispatch grid incomplete")
        require(np.isfinite(dispatch.select_dtypes(include="number").to_numpy()).all(), "Nonfinite dispatch")
        require(np.allclose(dispatch.native_load_kw, native, atol=1e-8, rtol=0), "Scenarios use different loads")
        pv = inputs.pv_available_kw.to_numpy() if scenario != "grid_only" else np.zeros(len(index))
        require(np.max(abs(dispatch.pv_available_kw-pv)) < 1e-6, "Scenarios use different solar inputs")
        charge, discharge, soc = (dispatch[k].to_numpy() for k in ("battery_charge_kw", "battery_discharge_kw", "energy_kWh"))
        imbalance = float(np.max(abs(dispatch.grid_import_kw+dispatch.pv_output_kw+discharge-native-charge-dispatch.grid_export_kw)))
        require(imbalance < 1e-5, "Interval power imbalance")
        require(np.max(abs(dispatch.pv_output_kw+dispatch.pv_curtailed_kw-pv)) < 1e-5, "PV curtailment changed")
        require(np.min(dispatch.grid_import_kw) >= -1e-6 and np.max(abs(dispatch.grid_export_kw)) < 1e-6, "Non-export contract violated")
        require(np.max(np.minimum(charge, discharge)) < 1e-5, "Battery charge/discharge is simultaneous")
        terminal = outcomes[-1]["terminal_energy_kwh"]
        has_storage = scenario == "pv_battery"
        soc_error = 0.
        if has_storage:
            b = request["battery"]
            changes = dt*(charge*b["charge_efficiency"]-discharge/b["discharge_efficiency"])
            soc_error = float(np.max(abs(np.r_[soc[1:], terminal]-soc-changes)))
            require(soc_error < 1e-5, "Continuous SOC recursion failed")
            require(abs(soc[0]-b["energy_kWh"]) < 1e-5 and abs(terminal-b["energy_kWh"]) < 1e-5, "Study boundary SOC changed")
            require(min(soc.min(), terminal) >= b["capacity_kWh"]*b["SOC_min"]-1e-5 and max(soc.max(), terminal) <= b["capacity_kWh"]*b["SOC_max"]+1e-5, "SOC limits violated")
            require(charge.max() <= b["max_charge_kw"]+1e-5 and discharge.max() <= b["max_discharge_kw"]+1e-5, "Battery power ratings violated")
        else:
            require(np.max(abs(np.r_[charge, discharge, soc])) < 1e-6, "Absent battery operated")
        state = None
        total = 0.
        scenario_bills=[]
        for i, block, cycle in cycles:
            a = cycle_account(request["account"], cycle)
            equipment_one = {**equipment, "pv": scenario != "grid_only", "battery": has_storage,
                "pv_ac_kw": request["pv_capacity_kw"] if scenario != "grid_only" else 0.,
                "battery_kw": request["battery"]["max_discharge_kw"] if has_storage else 0.}
            bill = calculate_cycle(utility, index[block], dispatch.grid_import_kw.to_numpy()[block],
                dispatch.grid_export_kw.to_numpy()[block], a, state=state, equipment=equipment_one)
            if utility == "oncor_texas" and bill["metrics"]["oncor_schedule"] == "secondary_gt_10_kw":
                history = (a if state is None else state)["prior_ncp_kw"]
                peak = float(dispatch.grid_import_kw.to_numpy()[block].max())
                require(bill["next_state"] == dict(prior_ncp_kw=history[1:] + [peak],
                            history_through_month=a["billing_month"], tariff=a["tariff"])
                        and abs(bill["metrics"]["rider_billing_kw"] - max(peak, .8 * max(history))) < 1e-7,
                        "Oncor demand history or rider ratchet differs from the imported intervals")
                factor = bill["metrics"].get("annual_load_factor")
                expected_kw = max(peak, .8 * max(history)) if max(history) > 20 and factor is not None and factor > .25 else peak
                require(abs(bill["metrics"]["distribution_billing_kw"] - expected_kw) < 1e-7,
                        "Oncor distribution demand differs from metered peak and load-factor assignment")
            if utility in ("centerpoint_houston_texas", "aep_texas_central", "texas_new_mexico_power") and adapter(utility).BUSINESS.supports(a["tariff"]):
                metrics = bill["metrics"]
                peak = float(dispatch.grid_import_kw.to_numpy()[block].max())
                history = (a if state is None else state)["prior_ncp"]
                measured = peak
                if utility == "centerpoint_houston_texas":
                    if a["kva_method"] == "metered_cycle_peaks":
                        reading = a["monthly_meter_peaks"][index[block][0].strftime("%Y-%m")]
                        require(abs(reading["kw"] - peak) < 1e-7, "Recorded kW and the imported interval peak differ")
                        measured = reading["kva"]
                    else:
                        measured = peak / a["interval_power_factor"]
                ratcheted = utility == "aep_texas_central" or (utility == "texas_new_mexico_power"
                            and a["annual_load_factors"][str(index[block][0].year)] > .25 and max(history) > 20)
                expected = max(measured, .8 * max(history)) if ratcheted else measured
                next_state = bill["next_state"]
                require(abs(metrics["measured_ncp"] - measured) < 1e-7 and abs(metrics["billed_demand"] - expected) < 1e-7
                        and next_state["tariff"] == a["tariff"] and next_state["history_through_month"] == a["billing_month"]
                        and np.allclose(next_state["prior_ncp"], history[1:] + [measured], rtol=0, atol=1e-8),
                        "Texas demand or consecutive meter history differs from interval replay")
            if utility == "austin_energy" and a["tariff"] == "SV2":
                require(abs(bill["metrics"]["billed_demand_kw"] - dispatch.grid_import_kw.to_numpy()[block].max()) < 1e-7,
                        "Austin billed demand differs from the maximum imported 15-minute kW")
            state = bill["next_state"]
            scenario_bills.append(bill)
            scope, excluded = checked_bill_scope(bill, utility, a, index[block], allow_va_history=allow_va_history,
                allow_ohio_provisional=allow_ohio_provisional, allow_we_duke_provisional=allow_we_duke_provisional)
            require(abs(bill["total_usd"]-sum(bill["lines"].values())) < 1e-7, "Itemized bill does not sum")
            ledger = saved_cycles.loc[(saved_cycles.scenario == scenario)&(saved_cycles.cycle_index == i)].iloc[0]
            require(bool(ledger.is_complete_bill) == bill["is_complete_bill"], "Saved completeness flag differs")
            require(ledger.objective_scope == scope, "Saved objective scope differs")
            if bill.get("rate_evidence_status"):
                require(ledger.rate_evidence_status==bill["rate_evidence_status"],"Saved rate evidence differs")
                require(json.loads(ledger.rate_assumption_ids)==[v["id"] for v in bill["rate_assumptions"]],"Saved assumption IDs differ")
                saved=result["billing"][scenario][i]
                require(all(saved.get(k)==bill.get(k) for k in ("rate_evidence_status","assumption_model","rate_assumptions")),"Saved assumption provenance differs")
                if bill["rate_assumptions"]:
                    assumptions=pd.read_csv(directory/"billing-assumptions.csv")
                    selected_assumptions=assumptions.loc[(assumptions.scenario==scenario)&(assumptions.cycle_index==i)]
                    require(set(selected_assumptions.assumption_id)=={v["id"] for v in bill["rate_assumptions"]},"Assumption download incomplete")
                    for value in bill["rate_assumptions"]:
                        row=selected_assumptions.loc[selected_assumptions.assumption_id==value["id"]].iloc[0]
                        require(row.billing_month == cycle["billing_month"], "Downloaded assumption cycle month changed")
                        check_assumption_download(row, bill["assumption_model"], value)
            require(abs(ledger.total_usd-bill["total_usd"]) < .00001, "Saved cycle bill differs")
            require(abs(outcomes[i]["reconciliation_difference_usd"]) < .0001, "Dispatch objective does not reconcile")
            if outcomes[i].get("cost_optimum_proven") and "primary_lower_bound_usd" in outcomes[i]:
                proof = outcomes[i]
                objective = bill["unrounded_total_usd"]
                if utility == "atlantic_city_electric_new_jersey":
                    # Re-audit the existing objective-input hook separately from
                    # the final filed quantity-rounded bill. A proxy proof must
                    # never be relabeled as a minimum rounded customer invoice.
                    from src.billing.atlantic_city_electric import objective_inputs
                    objective_account, objective_state = objective_inputs(a, policy=request["credit_objective_policy"])
                    proxy_bill = calculate_cycle(utility, index[block], dispatch.grid_import_kw.to_numpy()[block],
                        dispatch.grid_export_kw.to_numpy()[block], objective_account,
                        state=objective_state, equipment=equipment_one)
                    objective = proxy_bill["unrounded_total_usd"]
                    saved = result["billing"][scenario][i]
                    for key in ("quantity_basis", "optimization_objective_scope", "rounded_cash_optimum_claimed"):
                        require(saved["metrics"].get(key) == bill["metrics"][key], "ACE saved quantity/proof scope changed")
                    require(abs(bill["unrounded_total_usd"]-objective) <= bill["metrics"]["quantity_rounding_charge_error_bound_usd"]+1e-7,
                            "ACE final quantity-rounded charges exceed the independently reconstructed proxy error bound")
                if request["include_degradation_in_optimization"]:
                    objective += request["degradation_cost_per_kWh"]*dt*float((charge[block]+discharge[block]).sum())
                require(proof["cost_proof_method"] in ("strict_milp","physical_relaxation_bound"), "Unknown primary proof method")
                require(abs(objective-proof["primary_lower_bound_usd"]) <= proof["primary_proof_tolerance_usd"], "Physical bill does not attain its proven lower bound")
                if proof["minimum_cycling_proven"]:
                    throughput = dt*float((charge[block]+discharge[block]).sum())
                    require(abs(throughput-proof["cycling_lower_bound_kwh"]) <= proof["cycling_proof_tolerance_kwh"], "Physical throughput does not attain its proven lower bound")
            saved_state = json.loads(ledger.closing_state)
            def same_state(left, right):
                if isinstance(left, dict) and isinstance(right, dict):
                    return set(left) == set(right) and all(same_state(left[k], right[k]) for k in left)
                if isinstance(left, list) and isinstance(right, list):
                    return len(left) == len(right) and all(same_state(x, y) for x, y in zip(left, right))
                if isinstance(left, (int, float)) and isinstance(right, (int, float)):
                    return abs(left-right) < 1e-6
                return left == right
            require(same_state(saved_state, state), "History/credit state was not propagated")
            for name, value in bill["lines"].items():
                selected = saved_lines.loc[(saved_lines.scenario == scenario)&(saved_lines.cycle_index == i)&(saved_lines.component == name)]
                require(len(selected) == 1 and abs(selected.iloc[0].amount_usd-value) < .000001, "Saved bill component differs")
                if bill.get("rate_evidence_status"):
                    related=[x["id"] for x in bill["rate_assumptions"] if name in x["components"]]
                    require(json.loads(selected.iloc[0].rate_assumption_ids)==related,"Saved component assumptions differ")
                    require(selected.iloc[0].rate_evidence_status==("provisional" if related else "verified"),"Saved component evidence differs")
                related = [x["id"] for x in bill.get("rate_assumptions", []) if name in x["components"]]
                lines.append(dict(scenario=scenario, cycle_index=i, billing_month=cycle["billing_month"],
                    component=name, amount_usd=value,
                    rate_evidence_status="provisional" if related else "verified" if bill.get("rate_evidence_status") else "not_recorded",
                    assumption_model=bill.get("assumption_model"), rate_assumption_ids=json.dumps(related)))
            start, stop = block.start, block.stop
            opening = float(soc[start])
            closing = float(soc[stop]) if stop < len(soc) else float(terminal or 0.)
            if has_storage:
                require(abs(closing-outcomes[i]["terminal_energy_kwh"]) < 1e-5, "Cycle SOC boundary differs")
            rows.append(dict(scenario=scenario, cycle_index=i, billing_month=cycle["billing_month"],
                physical_intervals=stop-start, physical_hours=(stop-start)*dt,
                native_kwh=float(native[block].sum()*dt), import_kwh=bill["import_kwh"],
                utility_bill_usd=bill["total_usd"], opening_battery_kwh=opening, closing_battery_kwh=closing,
                is_complete_bill=bill["is_complete_bill"], objective_scope=scope,
                rate_evidence_status=bill.get("rate_evidence_status","not_recorded"),
                rate_assumption_ids=json.dumps([x["id"] for x in bill.get("rate_assumptions", [])]),
                excluded_components=json.dumps(excluded),
                cost_proof_method=outcomes[i].get("cost_proof_method","legacy_not_recorded"),
                primary_optimality_gap_usd=outcomes[i].get("primary_optimality_gap_usd"),
                cycling_proof_method=outcomes[i].get("cycling_proof_method","legacy_not_recorded"),
                rate_metrics=json.dumps(bill["metrics"], sort_keys=True, default=str)))
            total += bill["total_usd"]
        require(abs(total-comparison.loc[scenario, "utility_bill_usd"]) < .00001, "Annual/monthly comparison differs")
        if any(b.get("rate_evidence_status")=="provisional" for b in scenario_bills):
            require(result.get("rate_evidence_status")==comparison.loc[scenario,"rate_evidence_status"]=="provisional"
                    and comparison.loc[scenario,"objective_scope"]=="provisional_modeled_bill","Provisional scenario was mislabeled")
        ac = next(x for x in result["ac_validation"]["scenarios"] if x["scenario"] == scenario)
        require(ac["checked_intervals"] == len(index), "OpenDSS omitted intervals")
        replay = pd.read_csv(directory/f"{ac['interval_table']}.csv")
        require(len(replay) == len(index), "Electrical interval download incomplete")
        # Electrical infeasibility is a result, not a reason to change bills.
        physics.append(dict(scenario=scenario, checked_intervals=len(index), max_power_balance_error_kw=imbalance,
            max_soc_recursion_error_kwh=soc_error, ac_failed_intervals=ac["failed_intervals"],
            ac_all_intervals_feasible=ac["all_intervals_feasible"],
            all_minimum_cycling_proven=all(x["minimum_cycling_proven"] is not False for x in outcomes)))
    if "pv_only" in scenarios:
        require(comparison.loc["pv_only", "utility_bill_usd"] <= comparison.loc["grid_only", "utility_bill_usd"]+.02, "PV-only unexpectedly worsens the optimum")
    # Independent rolling policies can produce different endogenous histories;
    # do not claim a joint annual optimum or impose an invalid annual ordering.
    return pd.DataFrame(rows), pd.DataFrame(lines), physics


def summarize(directory):
    """Reproduce a compact private report from saved artifacts, without APIs.

    Raw native/weather/market rows and credential material are never embedded.
    A failed or previously unvalidated case remains visibly unvalidated.
    """
    from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

    directory=private_path(directory)
    manifest=json.loads((directory/"validation.json").read_text())
    # A later main-branch rate edit must not enter a historical summary. Read
    # catalog sources from the actual immutable worker, not today's adapters.
    pinned_catalog={}
    if (directory/"engines"/manifest["engine_id"]).is_dir():
        from src.local_web.runtime import command,verify_snapshot,worker_environment
        engine=json.loads((directory/"engine.json").read_text())
        require(engine["id"]==manifest["engine_id"],"Summary engine pointer differs from the validation pin")
        verify_snapshot(directory,engine)
        reply=subprocess.run(command(directory,engine["id"],"capabilities"),capture_output=True,
            text=True,check=True,timeout=90,env=worker_environment())
        capabilities=json.loads(reply.stdout)["regional_simulation"]["utilities"]
        pinned_catalog={utility:{row["id"]:{key:row.get(key) for key in
            ("label","sources","coverage","provisional_coverage","provisional_assumptions")}
            for row in value["plans"]} for utility,value in capabilities.items()}
        write_json(directory/"regional-source-catalog.json",{"engine_id":engine["id"],"utilities":pinned_catalog})
    def clean(value):
        if isinstance(value,dict):return {str(k):clean(v) for k,v in value.items()}
        if isinstance(value,(list,tuple)):return [clean(v) for v in value]
        if isinstance(value,np.generic):return clean(value.item())
        if isinstance(value,float) and not np.isfinite(value):return None
        return value
    def urls(value):
        found=set()
        if isinstance(value,dict):
            for one in value.values():found.update(urls(one))
        elif isinstance(value,(list,tuple)):
            for one in value:found.update(urls(one))
        elif isinstance(value,str) and value.startswith("https://"):
            parsed=urlsplit(value)
            query=[(k,v) for k,v in parse_qsl(parsed.query) if k.lower() not in
                   {"api_key","apikey","key","token","access_token","email","password","secret"}]
            # Official source links never need embedded HTTP credentials.
            host=parsed.hostname or ""
            if parsed.port is not None:host += ":"+str(parsed.port)
            found.add(urlunsplit((parsed.scheme,host,parsed.path,urlencode(query),"")))
        return found
    summary_source=Path(__file__).read_bytes()
    summary_hash=hashlib.sha256(summary_source).hexdigest()
    summary_driver="summary-driver-"+summary_hash[:12]+".py"
    (directory/summary_driver).write_bytes(summary_source)
    report={"engine_id":manifest["engine_id"],"driver_sha256":manifest["driver_sha256"],
        "summary_driver_sha256":summary_hash,"summary_driver_file":summary_driver,
        "pinned_source_catalog_sha256":digest(directory/"regional-source-catalog.json") if pinned_catalog else None,
        "privacy":"Private internal validation; no raw market-data redistribution permission is inferred.",
        "scope":manifest["scope"],"blocked_scope":manifest.get("blocked_scope",{}),
        "case_count":len(manifest["cases"]),"passed":0,"failed":0,"pending":0,"cases":[]}
    all_urls=set()
    for entry in manifest["cases"]:
        record={k:entry.get(k) for k in ("case","utility","class","period","study_id","status","validation","error")}
        report["cases"].append(record)
        if entry.get("validation")!="passed":
            report["failed" if entry.get("validation")=="failed" else "pending"]+=1
            continue
        report["passed"]+=1
        folder=directory/"runs"/entry["study_id"]
        result=json.loads((folder/"result.json").read_text())
        request=json.loads((folder/"request.json").read_text())
        comparison=pd.read_csv(folder/"comparison.csv")
        plan=pinned_catalog.get(entry["utility"],{}).get(request["account"]["tariff"],{})
        sources=urls(plan.get("sources",[]))|urls(result.get("billing",{}))|urls(result.get("input_provenance",{}))
        all_urls.update(sources)
        load=pd.read_csv(folder/"inputs.csv",usecols=["native_load_kw"])
        record.update(start_date=request["start_date"],end_date=request["end_date"],
            timezone=request["timezone"],timestep_minutes=request["timestep_minutes"],
            tariff=request["account"]["tariff"],supply=request["account"].get("supply",request["account"].get("supplier",request["account"].get("supply_arrangement"))),
            assumptions={"native_load_source":request["load"]["source"],
                "native_kwh":float(load.native_load_kw.sum()*request["timestep_minutes"]/60),
                "pv_dc_kw":request["solar"]["dc_capacity_kw"],"pv_ac_kw":request["pv_capacity_kw"],
                "battery":request["battery"],"operating_contract":request["operating_contract"],
                "wear_in_objective":request["include_degradation_in_optimization"]},
            source_urls=sorted(sources),source_artifact_sha256=entry.get("source_artifacts",{}),
            input_provenance=result.get("input_provenance",{}),warnings=result.get("warnings",[]),
            is_complete_bill=result.get("is_complete_bill"),
            rate_evidence_status=result.get("rate_evidence_status","not_recorded"),
            rate_evidence_mode=request["account"].get("rate_evidence_mode","verified"),
            rate_assumptions=list({item["id"]:item for bills in result.get("billing",{}).values()
                for bill in bills for item in bill.get("rate_assumptions",[])}.values()),
            reported_amount_kind=("provisional historical estimate; inspect assumption ledger" if result.get("rate_evidence_status")=="provisional" else "verified charges subtotal; inspect excluded components" if result.get("is_complete_bill") is False
                else "complete utility bill" if result.get("is_complete_bill") is True else "legacy completeness not recorded"),
            excluded_components=sorted({value for bills in result.get("billing",{}).values()
                for bill in bills for value in bill.get("excluded_components",[])}),scenarios=[])
        for row in comparison.to_dict("records"):
            name=row["scenario"]
            cycles=result["optimization"][name]["cycles"]
            ac=next(item for item in result["ac_validation"]["scenarios"] if item["scenario"]==name)
            methods=Counter(item.get("cost_proof_method","legacy_not_recorded") for item in cycles)
            gaps=[item["primary_optimality_gap_usd"] for item in cycles if item.get("primary_optimality_gap_usd") is not None]
            record["scenarios"].append({
                "scenario":name,"utility_bill_usd":row["utility_bill_usd"],
                "is_complete_bill":row.get("is_complete_bill"),
                "objective_scope":row.get("objective_scope","legacy_not_recorded"),
                "savings_vs_grid_usd":row["savings_vs_grid_usd"],
                "import_kwh":row["import_kwh"],"export_kwh":row["export_kwh"],
                "estimated_battery_wear_usd":row["estimated_battery_wear_usd"],
                "optimization":{"cycle_count":len(cycles),"annual_optimum_proven":result["optimization"][name]["annual_optimum_proven"],
                    "primary_proof_methods":dict(methods),
                    "all_primary_optima_proven_or_direct":all(item["cost_optimum_proven"] is not False for item in cycles),
                    "all_minimum_cycling_proven":all(item["minimum_cycling_proven"] for item in cycles) if name=="pv_battery" else None,
                    "maximum_primary_gap_usd":max(gaps) if gaps else None,
                    "maximum_reconciliation_difference_usd":max(item["reconciliation_difference_usd"] for item in cycles),
                    "strict_fallback_cycles":sum(bool(item["strict_fallback_used"]) for item in cycles)
                        if all("strict_fallback_used" in item for item in cycles) else None},
                "electrical":{"checked_intervals":ac["checked_intervals"],"failed_intervals":ac["failed_intervals"],
                    "all_intervals_feasible":ac["all_intervals_feasible"],"measurements_complete":ac.get("electrical_measurements_complete"),
                    "network":result["ac_validation"]["network_configuration"]}})
    report["source_urls"]=sorted(all_urls)
    write_json(directory/"validation-summary.json",clean(report))
    return clean(report)


def run(output, inputs, *, include_ciep=False, ciep_inputs=None, include_va_history=False, cases=None, periods=("monthly", "annual"),
        start_date=None, end_date=None, resume=False, case_timeout=2100, allow_ohio_provisional=False,
        allow_we_duke_provisional=False, aep_rate_zone=None):
    periods = validation_periods(periods, start_date, end_date)
    case_timeout = positive_seconds(case_timeout)
    output, inputs = private_path(output), private_path(inputs)
    output.mkdir(parents=True, exist_ok=True)
    with output_lock(output, ".regional-validation.lock"):
        return _run(output, inputs, include_ciep=include_ciep, ciep_inputs=ciep_inputs,
            include_va_history=include_va_history, allow_ohio_provisional=allow_ohio_provisional,
            allow_we_duke_provisional=allow_we_duke_provisional, cases=cases, periods=periods,
            start_date=start_date, end_date=end_date, resume=resume, case_timeout=case_timeout,
            aep_rate_zone=aep_rate_zone)


def _run(output, inputs, *, include_ciep, ciep_inputs, include_va_history, cases, periods,
         start_date, end_date, resume, case_timeout, allow_ohio_provisional, allow_we_duke_provisional,
         aep_rate_zone):
    from src.local_web.runtime import Application
    for utility in SITES:
        adapter(utility)
    selections = list(cases or DEFAULT_CASES)
    if aep_rate_zone not in (None, "ohio_power", "columbus_southern"):
        raise ValueError("Select a supported AEP Ohio legacy rate zone.")
    if aep_rate_zone is not None and not any(row[0] == "aep_ohio" for row in selections):
        raise ValueError("--aep-rate-zone requires AEP Ohio in the selected utilities.")
    if include_ciep:
        selections.append(("pseg", "commercial", "GLP_CIEP"))
    if include_va_history and cases is None:
        selections.extend(VA_HISTORY_CASES)
    require(any(period != "annual" or utility != "dominion_energy_virginia"
        or (include_va_history and plan in ("VA-1", "VA-GS1"))
        for utility, _, plan in selections for period in periods), "No executable cases in this selection")
    execution = dict(cases=[list(c) for c in selections], periods=list(periods),
        start_date=start_date, end_date=end_date, inputs=str(inputs),
        ciep_inputs=str(private_path(ciep_inputs)) if ciep_inputs is not None else None,
        include_va_history=include_va_history, case_timeout=case_timeout, allow_ohio_provisional=allow_ohio_provisional,
        allow_we_duke_provisional=allow_we_duke_provisional)
    if aep_rate_zone is not None:
        execution["aep_rate_zone"] = aep_rate_zone
    old = previous_manifest(output, resume, execution)
    app = Application(output)
    started = time.monotonic()
    print("Pinned regional validation engine", app.engine["id"], flush=True)
    manifest = {"format_version": 2, "engine_id": app.engine["id"], "driver_sha256": digest(__file__),
        "validator_files": validator_files(), "execution": execution, "cases": [], "sessions": [],
        "scope": "Actual site/year weather; imported synthetic native loads and hypothetical accounts; non-export; rolling-cycle perfect foresight with continuous SOC and actual evolving histories; no annual optimum or site-specific electrical claim",
        "blocked_scope": {"dominion_energy_virginia_2025": "VA-1/GS1 verified 2025 bundled charges are available only as explicit opt-in subtotals. Historical sales/use surcharge and local consumer-tax originals are missing; pre-August16 consumption tax is also excluded. Other 2025 plans remain unavailable; 2026 coverage follows the pinned Virginia catalog and rejects missing intermediate component versions."}}
    session = {"started_at": utc_now(), "resumed": resume, "executed_cases": 0, "reused_cases": 0}
    manifest["sessions"] = deepcopy(old.get("sessions", [])) if old else []
    manifest["sessions"].append(session)
    if periods == ("custom",):
        manifest["custom_date_bounds"] = {"start_date": start_date, "end_date": end_date,
            "interpretation": "Inclusive local dates; custom study, not an annual case"}
    monthly, components, summaries, failures = [], [], [], []
    validated = False
    loop_finished = False
    try:
        require({p.relative_to(ROOT).as_posix(): digest(p) for p in (ROOT/"src").rglob("*.py")} == app.engine["files"],
            "Store pins different source; select a fresh output directory")
        if old is not None and old["engine_id"] != app.engine["id"]:
            raise ValueError("Resume engine changed; use a fresh output directory")
        if old:
            manifest["cases"] = deepcopy(old["cases"])
        validated = True
        (output/("validation-driver-"+manifest["driver_sha256"][:12]+".py")).write_bytes(Path(__file__).read_bytes())
        write_json(output/"validation.json", manifest)
        for utility, kind, plan in selections:
            for period in periods:
                if utility == "dominion_energy_virginia" and period == "annual" and not (include_va_history and plan in ("VA-1", "VA-GS1")):
                    continue
                suffix = f"custom-{start_date}_to_{end_date}" if period == "custom" else period
                identity = f"{utility}-{plan}-{suffix}"
                if utility == "aep_ohio" and aep_rate_zone is not None:
                    identity += "-" + aep_rate_zone
                prior = next((e for e in manifest["cases"] if e["case"] == identity), None)
                entry = {"case": identity, "utility": utility, "class": kind, "period": period}
                if prior:
                    entry["attempts"] = deepcopy(prior.get("attempts", []))+[archived_attempt(prior)]
                case_started = time.monotonic()
                timing = {}
                reuse = False
                preserve_prior = False
                waiting = None
                try:
                    r = case_request(utility, kind, period, plan="GLP" if plan == "GLP_CIEP" else plan,
                        ciep_inputs=ciep_inputs if plan == "GLP_CIEP" else None, allow_va_history=include_va_history,
                        allow_ohio_provisional=allow_ohio_provisional, allow_we_duke_provisional=allow_we_duke_provisional,
                        aep_rate_zone=aep_rate_zone,
                        start_date=start_date if period == "custom" else None, end_date=end_date if period == "custom" else None)
                    attach_weather(app, r, inputs)
                    timing["input_preparation_seconds"] = time.monotonic()-case_started
                    if prior and prior.get("request_fingerprint") not in (None, value_hash(r)):
                        raise ValueError("Prepared case inputs changed; use a fresh output directory.")
                    if prior and prior.get("study_id"):
                        directory = output/"runs"/prior["study_id"]
                        if reusable(prior, r, directory, app.engine["id"], scenarios=expected_scenarios(utility, plan)):
                            audited = time.monotonic()
                            try:
                                rows, lines, physics = audit(directory, r, app.engine["id"], allow_va_history=include_va_history,
                                    allow_ohio_provisional=allow_ohio_provisional, allow_we_duke_provisional=allow_we_duke_provisional)
                                reuse = True
                            except (AssertionError, ValueError, OSError, KeyError):
                                # Preserve the old attempt; a failed audit cannot stay a pass.
                                reuse = False
                            timing["resume_audit_seconds"] = time.monotonic()-audited
                    if reuse:
                        entry = deepcopy(prior)
                        session["reused_cases"] += 1
                        entry.setdefault("resume_checks", []).append({"checked_at": utc_now(), "timing": timing})
                        print(identity, "reused after fingerprint and independent audit checks", flush=True)
                    else:
                        if prior:
                            entry["attempts"] = deepcopy(prior.get("attempts", []))+[archived_attempt(prior)]
                            if prior.get("study_id"):
                                previous_state = app.store.get(prior["study_id"])
                                if previous_state["status"] in ("queued", "running", "cancelling"):
                                    app.store.cancel(prior["study_id"])
                        entry["request_fingerprint"] = value_hash(r)
                        job = app.store.submit(r, app.engine)
                        session["executed_cases"] += 1
                        entry.update(study_id=job["id"], status="queued", validation="pending", timing=timing)
                        manifest["cases"] = [entry if e["case"] == identity else e for e in manifest["cases"]]
                        if prior is None:
                            manifest["cases"].append(entry)
                        write_json(output/"validation.json", manifest)
                        waiting = time.monotonic()
                        deadline = waiting+case_timeout
                        marker = None
                        while True:
                            state = app.store.get(job["id"])
                            current = (state["status"], state["progress"])
                            if current != marker:
                                print(identity, *current, flush=True)
                                marker = current
                            if state["status"] in ("completed", "failed", "cancelled"):
                                break
                            if time.monotonic() >= deadline:
                                app.store.cancel(job["id"])
                                raise TimeoutError("Regional case exceeded its validation deadline; cancellation requested.")
                            time.sleep(min(1., max(.01, deadline-time.monotonic())))
                        timing["queue_and_worker_wait_seconds"] = time.monotonic()-waiting
                        timing["worker_reported_seconds"] = state.get("runtime_seconds")
                        entry["status"] = state["status"]
                        if state["status"] != "completed":
                            raise ValueError(state.get("error") or "Worker did not complete")
                        directory = output/"runs"/job["id"]
                        audited = time.monotonic()
                        rows, lines, physics = audit(directory, r, app.engine["id"], allow_va_history=include_va_history,
                            allow_ohio_provisional=allow_ohio_provisional, allow_we_duke_provisional=allow_we_duke_provisional)
                        timing["artifact_audit_seconds"] = time.monotonic()-audited
                        entry.update(validation="passed", physics=physics,
                            is_complete_bill=bool(rows.is_complete_bill.all()),
                            objective_scope="provisional_modeled_bill" if (rows.objective_scope=="provisional_modeled_bill").any() else "complete_utility_bill" if rows.is_complete_bill.all() else "verified_charges_subtotal",
                            rate_evidence_status="provisional" if (rows.rate_evidence_status=="provisional").any() else "verified" if (rows.rate_evidence_status=="verified").all() else "not_recorded",
                            request_sha256=digest(directory/"request.json"),
                            source_artifacts={p.name: digest(p) for p in directory.iterdir() if p.suffix in (".csv", ".json")})
                    for frame in (rows, lines):
                        frame.insert(0, "case", identity)
                    monthly.append(rows); components.append(lines)
                    comparison = pd.read_csv(directory/"comparison.csv")
                    comparison.insert(0, "case", identity); summaries.append(comparison)
                except (AssertionError, ValueError, OSError, KeyError) as exc:
                    if "Prepared case inputs changed" in str(exc):
                        # Never replace evidence with results from altered inputs.
                        preserve_prior = True
                        raise
                    entry.update(validation="failed", error=str(exc)); failures.append(identity)
                    if isinstance(exc, TimeoutError):
                        entry["status"] = "timed_out"
                except KeyboardInterrupt:
                    entry.update(validation="interrupted", status="interrupted")
                    raise
                finally:
                    if waiting is not None:
                        timing.setdefault("queue_and_worker_wait_seconds", time.monotonic()-waiting)
                    timing["total_seconds"] = time.monotonic()-case_started
                    if not reuse:
                        entry["timing"] = timing
                    if preserve_prior:
                        pass
                    elif prior is None and not any(e["case"] == identity for e in manifest["cases"]):
                        manifest["cases"].append(entry)
                    elif prior is not None:
                        manifest["cases"] = [entry if e["case"] == identity else e for e in manifest["cases"]]
                    write_json(output/"validation.json", manifest)
        loop_finished = True
    finally:
        app.close()
        session.update(finished_at=utc_now(), elapsed_seconds=time.monotonic()-started,
            status="completed" if loop_finished and not failures else "failed_or_interrupted")
        if validated:
            write_json(output/"validation.json", manifest)
    for filename, frames in (("monthly-comparison.csv", monthly), ("billing-components.csv", components), ("study-comparison.csv", summaries)):
        if frames:
            pd.concat(frames, ignore_index=True).to_csv(output/filename, index=False)
    if components:
        annual = pd.concat(components, ignore_index=True).groupby(["case", "scenario", "component"], as_index=False).agg(
            amount_usd=("amount_usd", "sum"),
            rate_evidence_status=("rate_evidence_status", lambda values: "provisional" if "provisional" in set(values)
                else "verified" if set(values)=={"verified"} else "not_recorded"),
            rate_assumption_ids=("rate_assumption_ids", lambda values: json.dumps(sorted({item for value in values for item in json.loads(value)}))))
        baseline = annual.loc[annual.scenario == "grid_only"].set_index(["case", "component"]).amount_usd
        annual["savings_vs_grid_usd"] = [baseline.get((row.case, row.component), 0.)-row.amount_usd for row in annual.itertuples()]
        annual.to_csv(output/"period-components.csv", index=False)
    summarize(output)
    if failures:
        raise ValueError("Validation failed for "+", ".join(failures)+"; inspect the private validation.json")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, default=ROOT/".cache/regional_historical_inputs/weather")
    parser.add_argument("--output", type=Path, default=ROOT/".cache/regional_validation")
    parser.add_argument("--prepare-inputs", action="store_true", help="Retrieve actual NSRDB2025/ERA5September2026 weather; never silently substitute")
    parser.add_argument("--execute", action="store_true", help="Explicitly run all studies using a new immutable source pin")
    parser.add_argument("--summarize", action="store_true", help="Rebuild the private JSON summary from an existing validation folder, without API calls")
    parser.add_argument("--include-ciep", action="store_true")
    parser.add_argument("--resume", action="store_true", help="Reuse only same-pin/input/validator cases after artifact verification and independent re-audit")
    parser.add_argument("--case-timeout", type=positive_seconds, default=2100., help="Per-case queue/worker deadline in seconds; requests cancellation on expiry")
    parser.add_argument("--allow-ohio-provisional", action="store_true", help="Explicitly accept documented Ohio Edison2025 provisional rate and billing assumptions; never verified coverage")
    parser.add_argument("--allow-we-duke-provisional", action="store_true", help="Explicitly accept documented We Energies/Duke Indiana2025 component assumptions; never verified tariff coverage")
    parser.add_argument("--include-va-history", action="store_true", help="Also prepare/run 2025 VA-1/GS1 verified-charge subtotals, with explicitly missing historical taxes")
    parser.add_argument("--ciep-inputs", type=Path, default=ROOT/".cache/regional_historical_inputs/pseg")
    parser.add_argument("--utility", action="append", choices=tuple(SITES), help="Limit preparation/execution to named utility; repeatable")
    parser.add_argument("--plan", action="append", help="Limit execution to named plan IDs after optional cases are added; repeatable")
    parser.add_argument("--aep-rate-zone", choices=("ohio_power", "columbus_southern"),
                        help="Explicit AEP Ohio legacy district override; enters frozen execution/request identity")
    parser.add_argument("--period", action="append", choices=("monthly","annual","custom"), help="Limit execution period; custom requires explicit inclusive dates and is used alone")
    parser.add_argument("--start-date",help="Custom inclusive local start date YYYY-MM-DD; no weather retrieval or year shifting")
    parser.add_argument("--end-date",help="Custom inclusive local end date YYYY-MM-DD")
    parser.add_argument("--env-file", type=Path)
    args = parser.parse_args()
    try:
        periods=validation_periods(tuple(args.period or ("monthly","annual")),args.start_date,args.end_date)
    except ValueError as exc:
        parser.error(str(exc))
    if "custom" in periods and (not args.execute or args.prepare_inputs):
        parser.error("Custom dates require --execute with explicitly prepared cached weather; custom weather preparation is not implemented.")
    if args.resume and (not args.execute or args.prepare_inputs):
        parser.error("--resume requires --execute without input retrieval")
    if args.prepare_inputs:
        prepare_inputs(args.inputs, env_file=args.env_file, utilities=args.utility, include_va_history=args.include_va_history,
            va_history_only=bool(args.include_va_history and args.plan and set(args.plan).issubset({"VA-1","VA-GS1"})))
    if args.execute:
        try:
            selected = selected_cases(args.utility, args.plan, include_ciep=args.include_ciep,
                                      include_va_history=args.include_va_history)
        except ValueError as exc:
            parser.error(str(exc))
        run(args.output, args.inputs, ciep_inputs=args.ciep_inputs,
            include_va_history=args.include_va_history, allow_ohio_provisional=args.allow_ohio_provisional,
            allow_we_duke_provisional=args.allow_we_duke_provisional, cases=selected, periods=periods,
            aep_rate_zone=args.aep_rate_zone,
            start_date=args.start_date,end_date=args.end_date, resume=args.resume, case_timeout=args.case_timeout)
    if args.summarize:
        summarize(args.output)
    if not args.prepare_inputs and not args.execute and not args.summarize:
        parser.print_help()


if __name__ == "__main__":
    main()
