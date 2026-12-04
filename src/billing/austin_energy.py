"""Austin Energy recurring electric bills for standard inside-city metered accounts."""
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

import numpy as np
import pandas as pd

from .austin_energy_rates import MONTHS, VERIFIED_THROUGH, rates_for_month
from .texas_retail import coverage_windows, has_reference, iso_date

UTILITY = "austin_energy"
SUPPLIER = "Austin Energy"
RES, SMALL, DEMAND = "RES", "SV1", "SV2"
PLAN_NAMES = {RES: "Inside-city Residential", SMALL: "Inside-city Secondary Voltage 1 (<10 kW)",
              DEMAND: "Inside-city Secondary Voltage 2 (10 to <300 kW)"}
RES_EXAMPLE = "https://austinenergy.com/rates/residential-rates"
COMMERCIAL_BILL = "https://interchange.puc.texas.gov/Documents/57900_10_1517291.PDF"
TAX_GUIDE = "https://comptroller.texas.gov/taxes/publications/94-105.php"
TAX_AUDIT = "https://services.austintexas.gov/edims/document.cfm?id=292916"
METER_CODE = "https://library.municode.com/tx/austin/codes/code_of_ordinances?nodeId=TIT15UTRE_CH15-9UTSERE"
SOLAR_RATE = "https://austinenergy.com/green-power/solar-solutions/value-of-solar-rate"
SOLAR_FAQ = SOLAR_RATE + "/FAQs"
COMMERCIAL_TAX = {"city_sales_tax": Decimal(".01"), "capital_metro_sales_tax": Decimal(".01"),
                  "state_sales_tax": Decimal(".0625")}
TAX_RATES = {
    RES: {"city_sales_tax": Decimal(".01")},
    SMALL: COMMERCIAL_TAX, DEMAND: COMMERCIAL_TAX,
}
FLAGS = {
    "eligibility_confirmed": "Austin Energy assigned this account to the selected inside-city standard rate.",
    "ordinary_service_confirmed": (
        "One established metered electric service inside Austin city limits, one point of delivery, "
        "ordinary charges, no generation, storage, optional riders, discounts, credits or special fees."
    ),
    "cycle_confirmed": (
        "The meter and bill records confirm a regular complete meter cycle, one full monthly charge, "
        "ordinary tier allowances and an actual bill issue date. No proration or corrections."
    ),
}
DER_LIMIT = (
    "Grid-only studies. For eligible non-demand solar accounts below 1 MW AC, Value of Solar credits "
    "metered production at 9.91¢/kWh through September 2026 and 12.89¢/kWh from October 2026. "
    "Austin bills total consumption, measures production separately from exports and carries excess dollar "
    "credit forward. Storage requires utility-approved interconnection and metering."
)


def _plan(code):
    if not isinstance(code, str) or code not in PLAN_NAMES:
        raise ValueError("Select Austin Energy Residential (RES), Secondary Voltage 1 (SV1) or Secondary Voltage 2 (SV2).")
    return code


def _dates(month):
    first = date.fromisoformat(month + "-01")
    return first, first.replace(day=monthrange(first.year, first.month)[1])


def account_fields(code=RES):
    return [
        *(dict(name=key, type="boolean", label=label) for key, label in FLAGS.items()),
        dict(name="class_confirmed", type="boolean", label=(
            "One individually metered dwelling for domestic purposes only." if code == RES else
            "Ordinary private metered business. No unmetered equipment, resale or public-facility discount."
        )),
        dict(name="tax_profile_confirmed", type="boolean", label=(
            "The service address is taxed only at the 1% Austin city rate for domestic electricity."
            if code == RES else
            "This sale is fully taxable. The service address is subject to Austin 1%, Capital Metro 1% "
            "and Texas 6.25%, with no exemption or special district."
        )),
        dict(name="account_source", label="Evidence for the assigned rate, inside-city address and standard service"),
        dict(name="tax_source", label="Dated bill or tax-jurisdiction evidence for this service address"),
        *([] if code == RES else [
            dict(name="off_calendar_reads_confirmed", type="boolean", label=(
                "For a non-calendar cycle, the meter evidence confirms these whole local days exactly span "
                "successive readings. The inclusive end date is the day before the closing meter read."
            )),
            dict(name="annual_assignment_sources", label=(
                f'Annual Austin Energy {code} assignment evidence by bill year, e.g. {{"2025":"utility rate notice"}}'
            )),
            dict(name="summer_peaks_kw", label=(
                'Metered June–September monthly peak kW used in each annual assignment, e.g. {"2024-06":8.2, …}'
            )),
        ]),
        *([] if code != DEMAND else [
            dict(name="peak_power_factors", label=(
                'Lowest meter power factor at the maximum 15-minute kW interval(s), by last service day, '
                'e.g. {"2025-06-30":0.95}. This ordinary bill requires 0.90 or higher.'
            )),
            dict(name="power_factor_source", label="Utility-meter evidence of peak-interval power factor for each cycle"),
        ]),
    ]


def catalog():
    bill_windows = coverage_windows((first, min(last, VERIFIED_THROUGH)) for first, last in map(_dates, MONTHS))
    service_windows = coverage_windows((first, last) for first, last in map(_dates, MONTHS) if last <= VERIFIED_THROUGH)
    return [dict(
        id=code, label=f"Austin Energy · {name}", customer_class="residential" if code == RES else "commercial",
        status="supported", billing_supported=True, dispatch_supported=True,
        retail_supplier=SUPPLIER, supply_arrangements=[SUPPLIER], account_fields=account_fields(code),
        coverage=service_windows, bill_date_coverage=bill_windows, interval_minutes=[15],
        voltage="secondary", representative_peak_kw={RES: 3, SMALL: 6, DEMAND: 30}[code],
        equipment_modes=["grid_only"], solar_modes=[],
        eligibility={
            RES: "Individually metered residence inside Austin city limits.",
            SMALL: "Austin-assigned SV1 with prior June–September mean metered peak strictly below 10 kW.",
            DEMAND: "Austin-assigned SV2 with prior June–September mean metered peak at least 10 and below 300 kW. "
                    "Requires meter-confirmed peak power factor of at least 0.90.",
        }[code],
        limitations=[("Complete calendar meter cycles." if code == RES else
                      "Complete calendar cycles or documented regular 30–31-day meter cycles. A January 2025 "
                      "closing read may include December 2024. Confirm interval alignment with both readings.")
                     + " The rendered bill date selects all rates.",
                     ("Grid-only. Demand-billed Value of Solar requires separate metered production and applicable "
                      "demand-customer credits." if code == DEMAND else DER_LIMIT)],
        sources=list(dict.fromkeys([TAX_GUIDE, TAX_AUDIT, RES_EXAMPLE if code == RES else COMMERCIAL_BILL, SOLAR_RATE, SOLAR_FAQ,
                                     *(source for month in MONTHS for source in rates_for_month(month, code).sources)])),
    ) for code, name in PLAN_NAMES.items()]


def defaults(plan_id=RES):
    code = _plan(plan_id)
    first, last = _dates("2025-06" if "2025-06" in MONTHS else MONTHS[0])
    account = dict(
        tariff=code, supply=SUPPLIER, locality="inside_austin_city_limits", export_mode="none",
        voltage="secondary", phase="single", voltage_v=240,
        meter_count=1, rate_evidence_mode="verified", tax_treatment="standard_sales_tax",
        opening_credit_usd=0., opening_credit_kwh=0., billing_month=first.isoformat(),
        bill_date=last.isoformat(), cycle_kind="regular", cycle_source="", account_source="", tax_source="",
        class_confirmed=False, tax_profile_confirmed=False, **dict.fromkeys(FLAGS, False),
    )
    if code != RES:
        account.update(annual_assignment_sources={}, summer_peaks_kw={}, off_calendar_reads_confirmed=False)
    if code == DEMAND:
        account.update(phase="three", voltage_v=480, peak_power_factors={}, power_factor_source="")
    return account


def hypothetical_defaults(plan_id=RES, *, day=None, end_day=None):
    a = defaults(plan_id)
    first = iso_date(day or a["billing_month"], "first Austin service day")
    if first.day != 1:
        raise ValueError("Start a hypothetical Austin cycle on the first day of a calendar month.")
    _, last = _dates(first.strftime("%Y-%m"))
    through = iso_date(end_day or last.isoformat(), "last Austin service day")
    a.update(dict.fromkeys(FLAGS, True))
    a.update(
        hypothetical_account=True, class_confirmed=True, tax_profile_confirmed=True,
        billing_month=first.isoformat(), bill_date=last.isoformat(),
        account_source="Hypothetical established inside-city Austin Energy meter assigned to " + a["tariff"] + ".",
        tax_source="Hypothetical standard taxable service address in Austin, Travis County, Texas.",
        cycle_source="Hypothetical ordinary Austin Energy calendar meter cycle billed on its last day.",
    )
    if a["tariff"] != RES:
        years = range(first.year, through.year + 1)
        previous_peak = 30. if a["tariff"] == DEMAND else 6.
        a.update(
            annual_assignment_sources={str(y): f"Hypothetical Austin {a['tariff']} assignment for bills rendered in {y}."
                                       for y in years},
            summer_peaks_kw={f"{y-1}-{m:02}": previous_peak for y in years for m in range(6, 10)},
        )
    if a["tariff"] == DEMAND:
        a["peak_power_factors"] = {
            m.date().isoformat(): .95 for m in pd.date_range(first, through, freq="ME")
        }
        a["power_factor_source"] = "Hypothetical utility meter register showing 0.95 at each cycle's peak."
    return a


def _cycle(a, index):
    idx = pd.DatetimeIndex(index)
    step = pd.Timedelta(minutes=15)
    if (len(idx) < 2 or str(idx.tz) != "America/Chicago" or idx.hasnans
            or not np.all(idx[1:] - idx[:-1] == step) or idx[0] != idx[0].normalize()
            or a.get("cycle_kind") != "regular"):
        raise ValueError("Supply a complete regular calendar month or eligible Austin commercial read cycle of 15-minute Chicago data.")
    first, last = idx[0].date(), idx[-1].date()
    stop = idx[-1] + step
    issued = iso_date(a.get("bill_date"), "Austin rendered bill")
    designation = iso_date(a.get("billing_month"), "Austin statement month")
    full_calendar = first.day == 1 and stop == idx[0] + pd.offsets.MonthBegin()
    if full_calendar:
        if first.year < 2025 or designation != first:
            raise ValueError("Austin calendar studies begin in January 2025 and require the actual cycle month.")
    elif (a["tariff"] == RES or a.get("off_calendar_reads_confirmed") is not True
          or stop != stop.normalize() or (stop.date() - first).days not in (30, 31)
          or not date(2025, 1, 1) <= stop.date() <= issued
          or designation not in (stop.date().replace(day=1), issued.replace(day=1))):
        raise ValueError("Use a complete calendar month or document an eligible 30–31-day Austin commercial meter cycle and closing read.")
    last_service = VERIFIED_THROUGH.replace(day=1) - timedelta(days=1)
    if last > last_service or not last <= issued <= VERIFIED_THROUGH:
        raise ValueError("Use a completed Austin service period with a bill date inside verified statement coverage.")
    return first, last, issued, rates_for_month(issued.strftime("%Y-%m"), a["tariff"])


def _assignment(a, issued):
    evidence = a.get("annual_assignment_sources")
    if not isinstance(evidence, dict) or not has_reference(evidence, str(issued.year)):
        raise ValueError("Document the annual Austin secondary assignment effective in the rendered bill year.")
    history = a.get("summer_peaks_kw")
    if not isinstance(history, dict):
        raise ValueError("Supply the four actual preceding summer monthly meter peaks in kW.")
    peaks = [history.get(f"{issued.year-1}-{m:02d}") for m in range(6, 10)]
    if any(type(p) not in (float, int) or not np.isfinite(p) or p < 0 for p in peaks):
        raise ValueError("Supply finite nonnegative June–September monthly metered peak kW from the prior summer.")
    average = sum(Decimal(str(p)) for p in peaks) / 4
    if a["tariff"] == SMALL and average >= 10:
        raise ValueError("Austin SV1 requires prior summer average metered peak strictly below 10 kW.")
    if a["tariff"] == DEMAND and not 10 <= average < 300:
        raise ValueError("Austin SV2 requires a prior summer average metered peak of at least 10 kW and below 300 kW.")
    return float(average)


def _peak_power_factor(a, last):
    evidence = a.get("peak_power_factors")
    pf = evidence.get(last.isoformat()) if isinstance(evidence, dict) else None
    if type(pf) not in (int, float) or not .90 <= pf <= 1 or not has_reference(a, "power_factor_source"):
        raise ValueError("Austin SV2 requires independent utility-meter evidence of power factor 0.90–1 "
                         "at the maximum kW interval(s) in this cycle.")
    return pf


def validate_account(a, index, equipment=None):
    if not isinstance(a, dict):
        raise ValueError("Supply the Austin Energy account and documented eligibility.")
    code = _plan(a.get("tariff"))
    required = dict(supply=SUPPLIER, locality="inside_austin_city_limits", voltage="secondary", export_mode="none",
                    meter_count=1, rate_evidence_mode="verified", tax_treatment="standard_sales_tax",
                    opening_credit_usd=0, opening_credit_kwh=0)
    if (any(a.get(k) != v or isinstance(a.get(k), bool) for k, v in required.items())
            or any(a.get(k) is not True for k in (*FLAGS, "class_confirmed", "tax_profile_confirmed"))
            or not all(has_reference(a, k) for k in ("account_source", "tax_source", "cycle_source"))
            or a.get("provisional_assumptions_accepted", False) is not False):
        raise ValueError("Confirm Austin's assigned standard inside-city rate, ordinary service, cycle and tax profile.")
    if (a.get("phase") not in ("single", "three") or type(a.get("voltage_v")) not in (int, float)
            or not 0 < a["voltage_v"] < 12470):
        raise ValueError("Austin standard secondary accounts require documented service below 12,470 volts.")
    if equipment and (equipment.get("pv") or equipment.get("battery")
                      or any(equipment.get(k, 0) != 0 for k in ("pv_ac_kw", "pv_dc_kw", "battery_kw"))):
        raise ValueError("Austin's ordinary grid-only bill cannot settle Value of Solar generation or storage.")
    _, last, issued, _ = _cycle(a, index)
    if code != RES:
        _assignment(a, issued)
    if code == DEMAND:
        _peak_power_factor(a, last)


def validate_state(a, index, state=None, equipment=None):
    if state not in (None, {}):
        raise ValueError("An ordinary Austin grid-only account cannot carry energy or bill credits.")


def validate_native_load(account, load):
    values = np.asarray(load, dtype=float)
    if values.ndim != 1 or not values.size or not np.isfinite(values).all() or np.any(values < 0):
        raise ValueError("Austin billing requires finite nonnegative 15-minute consumption.")


def validate_dispatch_inputs(account, native_load, *, export_enabled, grid_charging):
    if export_enabled or grid_charging:
        raise ValueError("Austin's grid-only scope excludes physical export, storage and grid charging.")
    validate_native_load(account, native_load)


def _energy_lines(volume, r):
    if len(r.tier_rates) == 1:
        return {"energy": volume * r.tier_rates[0]}
    remaining = volume
    previous = Decimal(0)
    lines = {}
    for i, rate in enumerate(r.tier_rates):
        used = min(remaining, r.tier_limits[i] - previous) if i < len(r.tier_limits) else remaining
        lines[f"energy_tier_{i+1}"] = used * rate
        remaining -= used
        previous += used
    return lines


def charge_lines(index, imports, exports, a, *, math, state=None):
    first, last, issued, r = _cycle(a, index)
    validate_state(a, index, state)
    if math.convex:
        # A grid-only bill has one physical demand profile and no dispatch choices.
        # Exact posted-line rounding therefore uses the fixed metered quantity.
        bounds = math._entry_bounds.get(getattr(imports, "id", None))
        if imports.is_constant():
            readings = imports.value
        elif bounds is not None and np.array_equal(bounds[0], bounds[1]):
            readings = bounds[0]
        else:
            raise ValueError("Austin grid-only billing requires fixed metered kWh for exact cent-based sales taxes.")
        math.constraints.extend([imports == readings, exports == 0])
    else:
        readings = imports
        if (np.shape(exports) != (len(index),) or not np.isfinite(exports).all()
                or np.max(np.abs(exports)) > 1e-7):
            raise ValueError("Austin grid-only billing requires matching 15-minute meter flows and zero exports.")
    validate_native_load(a, readings)
    if np.shape(readings) != (len(index),):
        raise ValueError("Supply one Austin meter reading per 15-minute interval.")
    # Adding binary floats before conversion can move an exact half-cent below
    # the rounding boundary. Count repeated readings and integrate decimal kW.
    levels, counts = np.unique(readings, return_counts=True)
    volume = sum(Decimal(str(p)) * int(n) for p, n in zip(levels, counts)) * Decimal(".25")
    lines = {
        "customer": r.customer, **_energy_lines(volume, r),
        "power_supply_adjustment": r.psa * volume,
        "psa_administrative_adjustment": r.psa_adjustment * volume,
        "regulatory": r.regulatory * volume,
        "customer_assistance": r.customer_assistance * volume,
        "service_area_lighting": r.service_area * volume,
        "energy_efficiency": r.energy_efficiency * volume,
    }
    code = a["tariff"]
    if code == DEMAND:
        billed_demand = Decimal(str(levels[-1]))
        lines["demand"] = billed_demand * r.demand_per_kw
        lines["regulatory"] = billed_demand * r.regulatory_per_kw
    # The city's statements post each service component at cents before assessing
    # each applicable taxing authority's percentage of the same taxable subtotal.
    taxable = sum(v.quantize(Decimal(".01"), rounding=ROUND_HALF_UP) for v in lines.values())
    lines.update({name: taxable * rate for name, rate in TAX_RATES[code].items()})
    metrics = dict(base_schedule=code, service_start=first.isoformat(), service_end=last.isoformat(),
                   billing_month=a["billing_month"], bill_date=issued.isoformat(), retail_supplier=SUPPLIER,
                   rate_month=issued.strftime("%Y-%m"), taxable_amount_usd=float(taxable),
                   psa_usd_per_kwh=float(r.psa), psa_adjustment_usd_per_kwh=float(r.psa_adjustment),
                   sales_tax_rates={k: float(v) for k, v in TAX_RATES[code].items()})
    if code != RES:
        metrics.update(assignment_year=issued.year, prior_summer_average_kw=_assignment(a, issued))
    if code == DEMAND:
        metrics.update(billed_demand_kw=float(billed_demand), peak_power_factor=_peak_power_factor(a, last),
                       demand_usd_per_kw=float(r.demand_per_kw), regulatory_usd_per_kw=float(r.regulatory_per_kw))
    sources = [*r.sources, TAX_GUIDE, TAX_AUDIT, RES_EXAMPLE if code == RES else COMMERCIAL_BILL]
    if code != RES and a.get("off_calendar_reads_confirmed"):
        sources.append(METER_CODE)
    return dict(lines={k: float(v) for k, v in lines.items()} if math.convex else lines, next_state={}, metrics=metrics,
                rate_sources=list(dict.fromkeys(sources)), is_complete_bill=True, excluded_components=[],
                rate_evidence_status="verified", assumption_model=None, rate_assumptions=[],
                warnings=["Ordinary electric charges only. The combined City of Austin utility statement may include other services."])
