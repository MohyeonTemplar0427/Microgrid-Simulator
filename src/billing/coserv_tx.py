"""CoServ bundled grid-only billing on an assigned, ordinary secondary meter."""
from calendar import monthrange
from datetime import date
from decimal import Decimal

import numpy as np
import pandas as pd

from .coserv_tx_rates import MONTHS, VERIFIED_THROUGH, base_for_month, rates_for_month
from .texas_retail import calendar_cycle, coverage_windows, has_reference, iso_date


UTILITY = "coserv_texas"
SUPPLIER = "CoServ Electric"
RES, COM = "RES", "COM"
PLAN_NAMES = {RES: "Standard Residential", COM: "Commercial (<35 kW)"}
TARIFF = "https://www.coserv.com/about/tariffs-and-filings/"
COMMERCIAL = "https://www.coserv.com/service/commercial/commercial-rates/"
RESIDENTIAL = "https://www.coserv.com/service/residential/residential-rates/"
NOTICE = "https://www.coserv.com/about/tariffs-and-filings/2026-electric-notice/"
EXCLUSIONS = ("franchise_and_gross_receipts_charges", "state_and_local_sales_tax",
              "capital_credits_and_account_specific_adjustments")
FLAGS = {
    "assignment_confirmed": "CoServ assigned the standard rate to this meter for the documented dates.",
    "ordinary_service_confirmed": (
        "One established secondary meter at one point of delivery, no shared or temporary service, "
        "optional riders, generation, storage, or line-extension minimum."
    ),
    "cycle_confirmed": (
        "Actual regular calendar meter cycle and documented CoServ billing month, one full customer charge, "
        "no estimated read, meter replacement, rate switch, correction or proration."
    ),
    "scrf_applicable_confirmed": (
        "This account pays the SCRF. The site is in CoServ's June 18, 2021 territory, "
        "with no excluded account or paid termination fee."
    ),
    "subtotal_scope_confirmed": "Calculate customer, energy, PCRF and SCRF charges before local fees, taxes and individual adjustments.",
}


def _plan(code):
    if code not in (RES, COM):
        raise ValueError("Select CoServ Standard Residential (RES) or Commercial under 35 kW (COM).")
    return code


def _month_dates(month):
    first = date.fromisoformat(month + "-01")
    return first, first.replace(day=monthrange(first.year, first.month)[1])


def account_fields(code):
    fields = [dict(name=k, type="boolean", label=v) for k, v in FLAGS.items()]
    fields.extend([
        dict(name="premises_use", choices=(["unconfirmed", "single_family_domestic", "multifamily_domestic"]
                                          if code == RES else ["unconfirmed", "ordinary_commercial"]),
             label="Use served by this meter"),
        dict(name="assignment_from", label="First date covered by the CoServ class record (YYYY-MM-DD)"),
        dict(name="assignment_through", label="Last date covered by the CoServ class record (YYYY-MM-DD)"),
        dict(name="assignment_source", label="Dated CoServ contract or bill confirming class and service"),
        dict(name="scrf_source", label="CoServ bill or record confirming the securitized charge applies"),
    ])
    if code == COM:
        fields.extend([
            dict(name="commercial_demand_confirmed", type="boolean", label=(
                "CoServ confirms this meter is on the ordinary Commercial rate below 35 kW "
                "and uses standard 15-minute maximum demand."
            )),
            dict(name="demand_source", label="CoServ commercial class and demand-meter evidence"),
        ])
    return fields


def catalog():
    months = sorted(MONTHS)
    periods = [_month_dates(month) for month in months]
    windows = coverage_windows((first, last) for first, last in periods if last <= VERIFIED_THROUGH)
    bill_windows = coverage_windows((first, min(last, VERIFIED_THROUGH)) for first, last in periods
                                    if first <= VERIFIED_THROUGH)
    return [dict(
        id=code, label=f"CoServ · {label}", customer_class="residential" if code == RES else "commercial",
        status="supported", billing_supported=True, dispatch_supported=True, retail_supplier=SUPPLIER,
        supply_arrangements=[SUPPLIER], account_fields=account_fields(code), coverage=windows, bill_date_coverage=bill_windows,
        interval_minutes=[15], equipment_modes=["grid_only"], solar_modes=[], voltage="secondary",
        representative_peak_kw=3 if code == RES else 18,
        eligibility=("CoServ-assigned single- or multifamily domestic service on one meter." if code == RES else
                     "CoServ-assigned ordinary commercial service with maximum 15-minute demand strictly below 35 kW."),
        limitations=["Grid-only, ordinary complete calendar service cycles. Confirm the billing month for PCRF and SCRF. "
                     "Subtotal before taxes, franchise charges and individual adjustments.",
                     ("Residential OpenDSS replay supports 240 V single-phase service. Three-phase residential "
                      "service at 480 V supports billing only." if code == RES else
                      "Commercial OpenDSS replay supports 240 V single-phase and 480 V three-phase service."),
                     "The published monthly customer charge increases from " +
                     ("$15 to $20" if code == RES else "$30 to $40") + " effective December 1, 2026."],
        sources=list(dict.fromkeys([TARIFF, RESIDENTIAL if code == RES else COMMERCIAL, NOTICE,
                                    *(s for m in months for s in rates_for_month(m, code).sources)])),
    ) for code, label in PLAN_NAMES.items()]


def defaults(plan_id=RES):
    code = _plan(plan_id)
    first, last = _month_dates(next(m for m in sorted(MONTHS, reverse=True) if _month_dates(m)[1] <= VERIFIED_THROUGH))
    a = dict(tariff=code, supply=SUPPLIER, locality="coserv_electric_territory", export_mode="none",
             voltage="secondary", phase="single", voltage_v=240, meter_count=1, rate_evidence_mode="verified",
             tax_treatment="recurring_subtotal", opening_credit_usd=0., opening_credit_kwh=0., cycle_kind="regular",
             cycle_source="", billing_month=first.isoformat(), bill_date=last.isoformat(), premises_use="unconfirmed",
             assignment_from="", assignment_through="", assignment_source="", scrf_source="",
             **dict.fromkeys(FLAGS, False))
    if code == COM:
        a.update(commercial_demand_confirmed=False, demand_source="")
    return a


def hypothetical_defaults(plan_id=RES, *, day=None, end_day=None):
    a = defaults(plan_id)
    first = iso_date(day or a["billing_month"], "CoServ first service day")
    if first.day != 1:
        raise ValueError("Start a CoServ calendar service month on its first day.")
    _, last = _month_dates(first.strftime("%Y-%m"))
    through = iso_date(end_day or last.isoformat(), "CoServ last service day")
    a.update(dict.fromkeys(FLAGS, True))
    a.update(hypothetical_account=True, billing_month=first.isoformat(), bill_date=last.isoformat(),
             premises_use="single_family_domestic" if a["tariff"] == RES else "ordinary_commercial",
             assignment_from=first.isoformat(), assignment_through=through.isoformat(),
             assignment_source="Hypothetical ordinary CoServ assignment for the specified study period.",
             scrf_source="Hypothetical eligible CoServ meter in the June 18, 2021 service territory with SCRF.",
             cycle_source="Hypothetical regular calendar meter reads and CoServ billing on the last service day.")
    if a["tariff"] == COM:
        a.update(commercial_demand_confirmed=True, demand_source="Hypothetical CoServ Commercial assignment with 15-minute demand below 35 kW.")
    return a


def _cycle(a, index):
    idx = pd.DatetimeIndex(index)
    if not len(idx):
        raise ValueError("Supply a complete CoServ calendar service month.")
    service = idx[0].strftime("%Y-%m")
    # Meter-cycle validation is separate from the utility-designated billing month.
    first, last, issued = calendar_cycle({**a, "billing_month": service + "-01"}, idx, "CoServ")
    billed = iso_date(a.get("billing_month"), "CoServ billing month")
    if (not last <= issued <= VERIFIED_THROUGH or billed.day != 1
            or billed.strftime("%Y-%m") != issued.strftime("%Y-%m")
            or billed not in (first, (pd.Timestamp(first) + pd.offsets.MonthBegin()).date())):
        raise ValueError("Supply a completed CoServ calendar service cycle and its documented billing month and statement date.")
    month = billed.strftime("%Y-%m")
    customer, energy, base_sources = base_for_month(service, a["tariff"])
    rates = rates_for_month(month, a["tariff"])
    if (customer, energy) != (rates.customer, rates.energy):
        raise ValueError("The service cycle and statement span different CoServ base tariffs. Transition allocation is unverified.")
    return first, last, issued, rates, base_sources


def validate_account(a, index, equipment=None):
    if not isinstance(a, dict):
        raise ValueError("Supply a dated CoServ class assignment.")
    code = _plan(a.get("tariff"))
    required = dict(supply=SUPPLIER, locality="coserv_electric_territory", voltage="secondary", meter_count=1,
                    rate_evidence_mode="verified", tax_treatment="recurring_subtotal", export_mode="none",
                    opening_credit_usd=0, opening_credit_kwh=0)
    if (any(a.get(k) != v or isinstance(a.get(k), bool) for k, v in required.items())
            or any(a.get(k) is not True for k in FLAGS)
            or not all(has_reference(a, k) for k in ("assignment_source", "scrf_source", "cycle_source"))
            or a.get("provisional_assumptions_accepted", False) is not False
            or (a.get("phase"), a.get("voltage_v")) not in (("single", 240), ("three", 480))):
        raise ValueError("Confirm one ordinary CoServ secondary grid-only meter, its class, SCRF eligibility and subtotal scope.")
    if equipment and (equipment.get("pv") or equipment.get("battery")
                      or any(equipment.get(k, 0) != 0 for k in ("pv_ac_kw", "pv_dc_kw", "battery_kw", "battery_kwh"))):
        raise ValueError("CoServ grid-only billing excludes generation and storage equipment.")
    first, last, _, _, _ = _cycle(a, index)
    if not (iso_date(a.get("assignment_from"), "CoServ assignment start") <= first
            and last <= iso_date(a.get("assignment_through"), "CoServ assignment end")):
        raise ValueError("The CoServ rate assignment must cover the entire service period.")
    if code == RES:
        if a.get("premises_use") not in ("single_family_domestic", "multifamily_domestic"):
            raise ValueError("Confirm domestic use at a CoServ single-family or multifamily installation.")
    elif (a.get("premises_use") != "ordinary_commercial" or a.get("commercial_demand_confirmed") is not True
          or not has_reference(a, "demand_source")):
        raise ValueError("Confirm CoServ's ordinary commercial assignment, standard demand interval and meter evidence.")


def validate_state(a, index, state=None, equipment=None):
    if state not in (None, {}):
        raise ValueError("The ordinary CoServ grid-only rates cannot carry demand history or a credit bank.")


def validate_native_load(account, load):
    readings = np.asarray(load, dtype=float)
    if readings.ndim != 1 or not readings.size or not np.isfinite(readings).all() or np.any(readings < 0):
        raise ValueError("Supply finite nonnegative CoServ meter readings in kW for every 15-minute interval.")
    if account["tariff"] == COM and readings.max() >= 35:
        raise ValueError("CoServ Commercial requires maximum 15-minute demand strictly below 35 kW.")


def validate_dispatch_inputs(account, native_load, *, export_enabled, grid_charging):
    if export_enabled or grid_charging:
        raise ValueError("CoServ grid-only service excludes export settlement and storage charging.")
    validate_native_load(account, native_load)


def charge_lines(index, imports, exports, a, *, math, state=None):
    first, last, issued, rates, base_sources = _cycle(a, index)
    validate_state(a, index, state)
    if math.convex:
        bounds = math._entry_bounds.get(getattr(imports, "id", None))
        if imports.is_constant():
            readings = imports.value
        elif bounds is not None and np.array_equal(bounds[0], bounds[1]):
            readings = bounds[0]
        else:
            raise ValueError("CoServ grid-only billing requires a fixed metered load profile.")
        math.constraints.extend([imports == readings, exports == 0])
    else:
        readings = imports
        if np.shape(exports) != (len(index),) or not np.isfinite(exports).all() or np.any(np.asarray(exports) != 0):
            raise ValueError("CoServ grid-only meter exports must be zero.")
    if np.shape(readings) != (len(index),):
        raise ValueError("Supply one CoServ reading for each 15-minute interval.")
    validate_native_load(a, readings)
    levels, counts = np.unique(readings, return_counts=True)
    kwh = sum(Decimal(str(v)) * int(n) for v, n in zip(levels, counts)) / 4
    lines = dict(customer_charge=rates.customer, base_energy=kwh * rates.energy,
                 pcrf=kwh * rates.pcrf, scrf=kwh * rates.scrf)
    metrics = dict(base_schedule=a["tariff"], retail_supplier=SUPPLIER, service_start=first.isoformat(),
                   service_end=last.isoformat(), service_month=first.strftime("%Y-%m"), billing_month=a["billing_month"],
                   bill_date=issued.isoformat(), rate_month=a["billing_month"][:7], peak_kw=float(np.max(readings)),
                   premises_use=a["premises_use"], assignment_source=a["assignment_source"], scrf_source=a["scrf_source"],
                   cycle_source=a["cycle_source"])
    if a["tariff"] == COM:
        metrics.update(demand_interval_minutes=15, demand_source=a["demand_source"])
    return dict(lines={k: float(v) for k, v in lines.items()} if math.convex else lines, next_state={},
                metrics=metrics, rate_sources=list(dict.fromkeys([*base_sources, *rates.sources, TARIFF])),
                is_complete_bill=False, excluded_components=list(EXCLUSIONS), rate_evidence_status="verified",
                assumption_model=None, rate_assumptions=[],
                warnings=["Recurring CoServ charges before applicable franchise charges, taxes, capital credits and individual adjustments."])
