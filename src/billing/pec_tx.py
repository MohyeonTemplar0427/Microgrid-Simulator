"""PEC standard flat-rate retail service on one ordinary grid-only meter."""
from calendar import monthrange
from datetime import date
from decimal import Decimal, InvalidOperation
from math import isfinite

import numpy as np
import pandas as pd

from .pec_tx_rates import MONTHS, VERIFIED_THROUGH, rates_for_month
from .texas_retail import calendar_cycle, coverage_windows, has_reference, iso_date

UTILITY = "pedernales_electric_texas"
SUPPLIER = "Pedernales Electric Cooperative"
RES, SMALL, THREE_PHASE = "RFR", "SP1", "SP3"
PLAN_NAMES = {RES: "Residential, Farm and Ranch", SMALL: "Single-phase Small Power", THREE_PHASE: "Three-phase Small Power"}
TARIFF = "https://mypec.com/wp-content/uploads/tariff/Tariff_and_Business_Rules.pdf"
SAMPLE = "https://mypec.com/wp-content/uploads/2023/11/PEC-FIXED-SAMPLE-BILL-2025-10.pdf#page=2"
EXCLUSIONS = ("municipal_franchise_fee", "state_and_local_sales_tax", "capital_credit_retirements",
              "voluntary_roundup_and_account_specific_adjustments")
RFR_USES = ("private_dwelling", "multifamily_dwelling", "small_scale_agriculture")
FLAGS = {
    "eligibility_confirmed": "PEC assigned this meter to the selected flat rate for the documented dates.",
    "ordinary_service_confirmed": "One established secondary meter of the selected phase, ordinary service, no DER, optional rate or rider.",
    "cycle_confirmed": "One full calendar meter cycle, one availability charge, no proration, correction or estimated read.",
    "subtotal_scope_confirmed": "Calculate the recurring PEC charges before taxes, franchise fees and individual adjustments.",
}


def _plan(code):
    if not isinstance(code, str) or code not in PLAN_NAMES:
        raise ValueError("Select PEC Residential, Farm and Ranch (RFR) or Small Power (SP1 single-phase, SP3 three-phase).")
    return code


def _dates(month):
    first = date.fromisoformat(month + "-01")
    return first, first.replace(day=monthrange(first.year, first.month)[1])


def _prior_months(month):
    return [str(p) for p in pd.period_range(end=pd.Period(month, freq="M") - 1, periods=11, freq="M")]


def account_fields(code=RES):
    fields = [
        *(dict(name=k, type="boolean", label=v) for k, v in FLAGS.items()),
        dict(name="premises_use", choices=["unconfirmed", *(RFR_USES if code == RES else ("commercial",))],
             label="Documented use of this distribution service location"),
        dict(name="assignment_from", label="First date covered by the PEC flat-rate assignment (YYYY-MM-DD)"),
        dict(name="assignment_through", label="Last date covered by the PEC flat-rate assignment (YYYY-MM-DD)"),
        dict(name="assignment_source", label="PEC bill or dated assignment covering the rate, phase and premises use"),
    ]
    if code == RES:
        fields.extend([
            dict(name="billing_credits_confirmed", type="boolean", label="The documented account record confirms which PEC billing credits apply."),
            dict(name="ebilling_credit", type="boolean", label="PEC eBilling credit applies to this paperless meter this month."),
            dict(name="edraft_credit", type="boolean", label="PEC eDraft credit applies to this bank-draft meter this month."),
        ])
    else:
        fields.extend([
            dict(name="meter_hours_confirmed", type="boolean",
                 label="PEC meter evidence confirms clock-aligned hourly demand intervals and actual monthly maxima."),
            dict(name="opening_hourly_peaks_kw", label="Opening 11 monthly maximum hourly kW, keyed by YYYY-MM"),
            dict(name="history_source", label="Meter or PEC bill reference for the opening monthly hourly maxima"),
            dict(name="sp1_class_record", choices=["unconfirmed", "continuously_small_power", "returned_to_small_power",
                                                  "large_power"], label="PEC classification history"),
            dict(name="retained_class_sources", label="PEC confirmation of continued Small Power by affected YYYY-MM after any 50 kW peak"),
            dict(name="large_power_start_date", label="Effective date of last Large Power reclassification, if returned"),
            dict(name="small_power_return_date", label="Effective date of PEC's return to Small Power, if returned"),
            dict(name="return_source", label="PEC's notice returning the meter to Small Power"),
            dict(name="return_average_kw", label="PEC's rolling 12-month average kW at return, required for an early return"),
        ])
    return fields


def catalog():
    months = sorted(MONTHS)
    windows = coverage_windows((f, l) for f, l in map(_dates, months) if l <= VERIFIED_THROUGH)
    return [dict(
        id=code, label=f"PEC · {label} flat rate", customer_class="residential" if code == RES else "commercial",
        status="supported", billing_supported=True, dispatch_supported=True, retail_supplier=SUPPLIER,
        supply_arrangements=[SUPPLIER], account_fields=account_fields(code), coverage=windows,
        interval_minutes=[15], equipment_modes=["grid_only"], solar_modes=[], voltage="secondary",
        representative_peak_kw={RES: 3, SMALL: 18, THREE_PHASE: 24}[code],
        eligibility=("PEC-assigned private or multifamily dwelling or small-scale agricultural service."
                     if code == RES else "PEC-assigned commercial service of the selected phase with rolling 12-month "
                     "average of maximum hourly demands below 50 kW. A peak of 50 kW or more requires PEC class evidence."),
        limitations=["One ordinary grid-only meter on a complete calendar cycle. Recurring charges before franchise fees, "
                     "taxes, capital credits and account adjustments."],
        sources=list(dict.fromkeys([TARIFF, SAMPLE, *(s for m in months for s in rates_for_month(m, code).sources)])),
    ) for code, label in PLAN_NAMES.items()]


def defaults(plan_id=RES):
    code = _plan(plan_id)
    first, last = _dates("2025-06")
    a = dict(tariff=code, supply=SUPPLIER, locality="pec_certified_service_area", export_mode="none",
             voltage="secondary", phase="three" if code == THREE_PHASE else "single",
             voltage_v=480 if code == THREE_PHASE else 240, meter_count=1, rate_evidence_mode="verified",
             tax_treatment="recurring_subtotal", opening_credit_usd=0., opening_credit_kwh=0.,
             billing_month=first.isoformat(), bill_date=last.isoformat(), cycle_kind="regular", cycle_source="",
             assignment_from="", assignment_through="", assignment_source="", premises_use="unconfirmed",
             **dict.fromkeys(FLAGS, False))
    if code == RES:
        a.update(billing_credits_confirmed=False, ebilling_credit=False, edraft_credit=False)
    else:
        a.update(meter_hours_confirmed=False, opening_hourly_peaks_kw={}, history_source="",
                 sp1_class_record="unconfirmed", retained_class_sources={}, large_power_start_date="",
                 small_power_return_date="", return_source="", return_average_kw=None)
    return a


def hypothetical_defaults(plan_id=RES, *, day=None, end_day=None):
    a = defaults(plan_id)
    first = iso_date(day or a["billing_month"], "first PEC service day")
    if first.day != 1:
        raise ValueError("Start a hypothetical PEC cycle on the first of a calendar month.")
    _, last = _dates(first.strftime("%Y-%m"))
    through = iso_date(end_day or last.isoformat(), "last PEC service day")
    a.update(dict.fromkeys(FLAGS, True))
    a.update(hypothetical_account=True, billing_month=first.isoformat(), bill_date=last.isoformat(),
             assignment_from=first.isoformat(), assignment_through=through.isoformat(),
             assignment_source="Hypothetical PEC assignment to " + a["tariff"] + " for the requested study.",
             cycle_source="Hypothetical regular PEC calendar meter cycle billed on the last service day.",
             premises_use="private_dwelling" if a["tariff"] == RES else "commercial")
    if a["tariff"] == RES:
        a["billing_credits_confirmed"] = True
    else:
        peak = 24 if a["tariff"] == THREE_PHASE else 6
        a.update(meter_hours_confirmed=True, sp1_class_record="continuously_small_power",
                 opening_hourly_peaks_kw=dict.fromkeys(_prior_months(first.strftime("%Y-%m")), float(peak)),
                 history_source=f"Hypothetical {peak} kW maximum hourly interval in each preceding meter month.")
    return a


def _cycle(a, index):
    first, last, bill = calendar_cycle(a, index, "PEC")
    if not last <= bill <= VERIFIED_THROUGH:
        raise ValueError("Supply a completed PEC service month with an issued bill within verified coverage.")
    r = rates_for_month(first.strftime("%Y-%m"), a["tariff"])
    return first, last, bill, r


def _peak(v):
    if type(v) not in (int, float) or not isfinite(v) or v < 0:
        raise ValueError("Supply finite nonnegative metered monthly hourly maximum demand in kW.")
    return Decimal(str(v))


def _classification(a, first):
    record = a.get("sp1_class_record")
    if record not in ("continuously_small_power", "returned_to_small_power"):
        raise ValueError("Document PEC's Small Power assignment. An active Large Power classification is unsupported.")
    if record == "returned_to_small_power":
        start = iso_date(a.get("large_power_start_date"), "PEC's Large Power reclassification")
        back = iso_date(a.get("small_power_return_date"), "PEC's return to Small Power")
        if not start < back <= first or not has_reference(a, "return_source"):
            raise ValueError("A reclassified meter requires PEC's documented effective return before the service cycle.")
        if back < (pd.Timestamp(start) + pd.DateOffset(years=1)).date() and _peak(a.get("return_average_kw")) >= 50:
            raise ValueError("A return within twelve months requires a documented rolling average below 50 kW.")
    elif any(a.get(k) not in (None, "") for k in ("large_power_start_date", "small_power_return_date",
                                                  "return_source", "return_average_kw")):
        raise ValueError("Document the PEC return for a previously reclassified meter.")


def validate_account(a, index, equipment=None):
    if not isinstance(a, dict):
        raise ValueError("Supply a PEC meter and dated account assignment.")
    code = _plan(a.get("tariff"))
    required = dict(supply=SUPPLIER, locality="pec_certified_service_area", voltage="secondary",
                    phase="three" if code == THREE_PHASE else "single",
                    meter_count=1, rate_evidence_mode="verified", tax_treatment="recurring_subtotal", export_mode="none",
                    opening_credit_usd=0, opening_credit_kwh=0)
    if (any(a.get(k) != v or isinstance(a.get(k), bool) for k, v in required.items())
            or any(a.get(k) is not True for k in FLAGS)
            or not all(has_reference(a, k) for k in ("assignment_source", "cycle_source"))
            or a.get("provisional_assumptions_accepted", False) is not False
            or type(a.get("voltage_v")) not in (int, float) or a["voltage_v"] != (480 if code == THREE_PHASE else 240)):
        raise ValueError("Confirm one ordinary PEC grid-only meter with the selected service phase and voltage, assigned flat rate and recurring subtotal.")
    if equipment and (equipment.get("pv") or equipment.get("battery")
                      or any(equipment.get(k, 0) != 0 for k in ("pv_ac_kw", "pv_dc_kw", "battery_kw", "battery_kwh"))):
        raise ValueError("PEC grid-only billing excludes PV, storage, parallel operation and exports.")
    first, last, _, _ = _cycle(a, index)
    if not (iso_date(a.get("assignment_from"), "PEC assignment start") <= first
            and last <= iso_date(a.get("assignment_through"), "PEC assignment end")):
        raise ValueError("The dated PEC rate assignment must cover the entire meter cycle.")
    if code == RES:
        if (a.get("premises_use") not in RFR_USES or a.get("billing_credits_confirmed") is not True
                or any(type(a.get(k)) is not bool for k in ("ebilling_credit", "edraft_credit"))):
            raise ValueError("Confirm an eligible PEC dwelling or small-scale farm use and actual billing credits.")
    else:
        if (a.get("premises_use") != "commercial" or a.get("meter_hours_confirmed") is not True
                or not has_reference(a, "history_source") or type(a.get("retained_class_sources")) is not dict
                or a.get("ebilling_credit", False) is not False or a.get("edraft_credit", False) is not False):
            raise ValueError("Document a PEC commercial site and its maximum hourly demand history.")
        _classification(a, first)


def _history(a, month, state):
    months = _prior_months(month)
    if not state:
        if state not in (None, {}):
            raise ValueError("Supply a PEC demand record for the preceding month.")
        values = a.get("opening_hourly_peaks_kw")
    else:
        if (not isinstance(state, dict) or set(state) - {"through_month", "monthly_hourly_peaks_kw", "exact_hourly_peaks_kw"}
                or state.get("through_month") != months[-1]):
            raise ValueError("PEC demand state must carry the immediately preceding month and its 11-month history.")
        values = state.get("monthly_hourly_peaks_kw")
    if not isinstance(values, dict) or set(values) != set(months):
        raise ValueError("Supply all 11 consecutive prior PEC monthly maximum hourly kW, keyed by YYYY-MM.")
    peaks = {m: _peak(values[m]) for m in months}
    # Most meter maxima survive JSON floats exactly. Preserve the original decimal only when necessary.
    precise = (state or {}).get("exact_hourly_peaks_kw", {})
    if not isinstance(precise, dict) or precise.keys() - peaks.keys():
        raise ValueError("Exact PEC demand records must belong to the carried months.")
    for month, text in precise.items():
        try:
            value = Decimal(text) if isinstance(text, str) else None
        except InvalidOperation:
            value = None
        if value is None or not value.is_finite() or value < 0 or float(value) != values[month]:
            raise ValueError("Exact PEC hourly maximum does not match the reported demand.")
        peaks[month] = value
    return peaks


def validate_state(a, index, state=None, equipment=None):
    if a["tariff"] in (SMALL, THREE_PHASE):
        _history(a, pd.Timestamp(index[0]).strftime("%Y-%m"), state)
    elif state not in (None, {}):
        raise ValueError("PEC RFR grid-only service cannot carry a bank or demand history.")


def validate_native_load(account, load):
    readings = np.asarray(load, dtype=float)
    if readings.ndim != 1 or not readings.size or not np.isfinite(readings).all() or np.any(readings < 0):
        raise ValueError("PEC requires finite nonnegative 15-minute meter demand.")


def validate_dispatch_inputs(account, native_load, *, export_enabled, grid_charging):
    if export_enabled or grid_charging:
        raise ValueError("PEC grid-only service cannot settle export or battery charging.")
    validate_native_load(account, native_load)


def review_demand(a, index, load, state=None):
    """Check independently documented class against measured demand and advance the 11-month history."""
    validate_native_load(a, load)
    values = np.asarray(load, dtype=float)
    if values.shape != (len(index),):
        raise ValueError("Supply one PEC meter reading per 15-minute interval.")
    if a["tariff"] == RES:
        validate_state(a, index, state)
        return {}, {}
    first, _, _, _ = _cycle(a, index)
    month = first.strftime("%Y-%m")
    previous = _history(a, month, state)
    # Four clock-aligned quarters per elapsed hour. The repeated fall hour has two distinct readings.
    current = max(sum(Decimal(str(v)) for v in hour) for hour in values.reshape(-1, 4)) / 4
    history = {**previous, month: current}
    average = sum(history.values()) / 12
    if average >= 50:
        raise ValueError("PEC Small Power requires a rolling 12-month average of maximum hourly demands below 50 kW.")
    decision = None
    if max(history.values()) >= 50:
        sources = a.get("retained_class_sources")
        if not isinstance(sources, dict) or not has_reference(sources, month):
            raise ValueError(f"An hourly maximum reached 50 kW. Document PEC's continued Small Power assignment for {month}.")
        decision = sources[month]
    metrics = dict(current_peak_kw=float(current), rolling_average_kw=float(average),
                   retained_class_source=decision, prior_peaks_kw={m: float(v) for m, v in previous.items()},
                   history_source=a["history_source"], sp1_class_record=a["sp1_class_record"])
    if a["sp1_class_record"] == "returned_to_small_power":
        metrics.update({k: a[k] for k in ("large_power_start_date", "small_power_return_date", "return_source", "return_average_kw")})
    carry = dict(list(history.items())[1:])
    next_state = dict(through_month=month, monthly_hourly_peaks_kw={m: float(v) for m, v in carry.items()})
    precise = {m: str(v) for m, v in carry.items() if Decimal(str(float(v))) != v}
    if precise:
        next_state["exact_hourly_peaks_kw"] = precise
    metrics["current_peak_kw_decimal"] = str(current)
    metrics["rolling_average_kw_decimal"] = str(average)
    return metrics, next_state


def charge_lines(index, imports, exports, a, *, math, state=None):
    first, last, issued, r = _cycle(a, index)
    if math.convex:
        bounds = math._entry_bounds.get(getattr(imports, "id", None))
        if imports.is_constant():
            readings = imports.value
        elif bounds is not None and np.array_equal(bounds[0], bounds[1]):
            readings = bounds[0]
        else:
            raise ValueError("PEC grid-only billing requires a fixed metered profile.")
        math.constraints.extend([imports == readings, exports == 0])
    else:
        readings = imports
        if np.shape(exports) != (len(index),) or not np.isfinite(exports).all() or np.any(np.asarray(exports) != 0):
            raise ValueError("PEC grid-only billing requires matching meter flows and zero exports.")
    metrics, next_state = review_demand(a, index, readings, state)
    levels, counts = np.unique(readings, return_counts=True)
    kwh = sum(Decimal(str(v)) * int(n) for v, n in zip(levels, counts)) / 4
    lines = dict(service_availability=r.availability, delivery=kwh * r.delivery,
                 flat_base_power=kwh * r.base_power, tcos=kwh * r.tcos)
    if a["tariff"] == RES:
        lines.update(ebilling_credit=-r.paperless_credit if a["ebilling_credit"] else Decimal(0),
                     edraft_credit=-r.bank_draft_credit if a["edraft_credit"] else Decimal(0))
    metrics.update(base_schedule=a["tariff"], retail_supplier=SUPPLIER, service_start=first.isoformat(),
                   service_end=last.isoformat(), billing_month=a["billing_month"], bill_date=issued.isoformat(),
                   rate_month=first.strftime("%Y-%m"), assignment_source=a["assignment_source"],
                   assignment_from=a["assignment_from"], assignment_through=a["assignment_through"],
                   premises_use=a["premises_use"], cycle_source=a["cycle_source"])
    return dict(lines={k: float(v) for k, v in lines.items()} if math.convex else lines,
                next_state=next_state, metrics=metrics, rate_sources=list(dict.fromkeys([*r.sources, TARIFF, SAMPLE])),
                is_complete_bill=False, excluded_components=list(EXCLUSIONS), rate_evidence_status="verified",
                assumption_model=None, rate_assumptions=[],
                warnings=["Recurring PEC charges before applicable franchise fees, taxes, capital credits and individual adjustments."])
