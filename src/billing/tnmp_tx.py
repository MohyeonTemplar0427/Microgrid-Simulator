"""TNMP cycle 99 delivery with a separately enrolled NEC variable retail plan."""
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal
from functools import lru_cache

import numpy as np

from .texas_business import BusinessPlans, TNMP
from .tnmp_tx_business_retail import AMBIT_TNMP_OFFERS
from .texas_retail import calendar_cycle, coverage_windows, has_reference, iso_date
from .tnmp_tx_delivery import delivery_bill_date, delivery_rates
from .tnmp_tx_retail import VARIABLE_OFFERS

UTILITY = "texas_new_mexico_power"
RES, SMALL = "nec_tnmp_res", "nec_tnmp_small"
SCHEDULE = {RES: "residential", SMALL: "secondary_le_5_kw"}
HISTORY = {
    RES: "https://neccoopenergy.com/residential-service/residential-historic-rates/tnmp-area-historic-rates/",
    SMALL: "https://neccoopenergy.com/commercial-service/commercial-historic-rates/tnmp-area-historic-rates/",
}
READS = "https://tnmp.com/retail-providers/meter-reading-schedules"
TARIFFS = "https://tnmp.com/customers/rates/prior-tariffs"
PTO = "https://tnmp.com/customers/interconnecting"
BUYBACK = "https://neccoopenergy.com/for-members/buyback/"
REVIEWED = date(2026, 12, 2)
EXCLUSIONS = ("State and local taxes, gross-receipts reimbursement and separately billed assessments",)
FLAGS = {
    "ordinary_service_confirmed": "One TNMP company meter and delivery point, standard single-phase secondary service for own use, ordinary applicable riders and no special facilities, resale or shared service.",
    "scheduled_read_confirmed": "TNMP assigned this meter to cycle 99. Consecutive actual reads, original uncorrected delivery invoices and one full monthly charge are documented. No estimated read, transfer or off-cycle adjustment.",
    "retail_enrollment_confirmed": "Active ordinary NEC IOU variable membership for this TNMP meter, without buyback, discounts, patronage payments or individual adjustments.",
}
DER_LABEL = ("TNMP and NEC confirm ordinary supplemental import service for this installation and its equipment. "
             "The approved DG meter is installed, interconnection is authorized and no additional recurring standby, "
             "maintenance or special metering charges apply. One-time installation charges lie outside the study period.")


BUSINESS = BusinessPlans(TNMP, AMBIT_TNMP_OFFERS, EXCLUSIONS)


def _schedule(plan):
    if not isinstance(plan, str) or plan not in SCHEDULE:
        raise ValueError("Select a TNMP residential or small-commercial NEC plan.")
    return SCHEDULE[plan]


def _months(first, stop):
    while first <= stop:
        last = first.replace(day=monthrange(first.year, first.month)[1])
        yield first, last
        first = last + timedelta(days=1)


def _offer(plan, bill):
    for start, offer in VARIABLE_OFFERS[plan].items():
        if start <= bill.isoformat() <= offer["bill_end"]:
            return offer
    raise ValueError("No reconciled NEC TNMP retail price for this bill date.")


def _rates(plan, first, last, bill):
    invoice = delivery_bill_date(last)
    if not invoice <= bill <= min(REVIEWED, last + timedelta(days=31)):
        raise ValueError("Supply the dated NEC statement on or after the TNMP delivery invoice and within 31 days of the closing read.")
    delivery = delivery_rates(_schedule(plan), first, last, bill_date=invoice)
    return delivery, _offer(plan, bill)


@lru_cache(maxsize=2)
def _coverage(plan):
    """Only advertise delivery cycles with at least one eligible NEC bill date."""
    cycles = []
    for first, last in _months(date(2025, 1, 1), REVIEWED.replace(day=1)):
        if last >= REVIEWED:
            break
        invoice = delivery_bill_date(last)
        try:
            delivery_rates(_schedule(plan), first, last, bill_date=invoice)
        except ValueError:
            continue
        for start, offer in sorted(VARIABLE_OFFERS[plan].items()):
            bill = max(invoice, date.fromisoformat(start))
            if bill <= min(date.fromisoformat(offer["bill_end"]), REVIEWED, last + timedelta(days=31)):
                cycles.append((first, last, bill))
                break
    return tuple(cycles)


def account_fields(plan):
    if BUSINESS.supports(plan):
        return BUSINESS.fields()
    small = _schedule(plan) == "secondary_le_5_kw"
    fields = [dict(name=key, type="boolean", label=value) for key, value in FLAGS.items()]
    fields += [
        dict(name="eligibility_confirmed", type="boolean", label=(
            "TNMP assigned nonresidential Secondary Service ≤5 kW. NEC confirmed single-phase small-commercial service below 10 kW."
            if small else "TNMP assigned Residential Service for one permanent private dwelling per parcel or postal address or an individually metered apartment. NEC confirmed residential non-demand service.")),
        dict(name="account_source", label="Meter, delivery class, cycle and NEC enrollment evidence"),
        dict(name="meter_cycle", label="Assigned TNMP meter cycle", choices=["99"]),
        dict(name="tax_treatment", label="Recurring charges before taxes and assessments", choices=["pretax_subtotal"]),
        dict(name="der_ordinary_service_confirmed", type="boolean", label=DER_LABEL),
        dict(name="der_activation_date", label="Effective interconnection and DG meter authorization date"),
        dict(name="der_eligibility_source", label="TNMP and NEC evidence for approved equipment and ordinary import charges"),
    ]
    if small:
        fields += [
            dict(name="monthly_peak_kw", label='Documented TNMP demand in kW for each service month, e.g. {"2025-07": 5}'),
            dict(name="kw_source", label="TNMP demand measurement or utility determination and class assignment"),
        ]
    return fields


def catalog():
    plans = []
    for plan, schedule in SCHEDULE.items():
        small = plan == SMALL
        rows = VARIABLE_OFFERS[plan]
        dates = _coverage(plan)
        plans.append(dict(
            id=plan, label="NEC Co-op Energy · " + ("small-commercial variable" if small else "residential variable"),
            customer_class="commercial" if small else "residential", status="supported" if dates else "unsupported",
            billing_supported=bool(dates), dispatch_supported=bool(dates), tnmp_schedule=schedule,
            retail_supplier="NEC Co-op Energy", supply_arrangements=["NEC Co-op Energy"], account_fields=account_fields(plan),
            coverage=coverage_windows((first, last) for first, last, _ in dates),
            retail_bill_coverage=coverage_windows((date.fromisoformat(k), date.fromisoformat(v["bill_end"])) for k, v in sorted(rows.items())),
            interval_minutes=[15], voltage="secondary", representative_peak_kw=4 if small else 3,
            equipment_modes=["grid_only", "pv_only", "pv_battery"] if dates else [], solar_modes=["non_export"] if dates else [],
            eligibility=("TNMP-assigned single-phase secondary nonresidential service at or below 5 kW; NEC small-commercial enrollment."
                         if small else "Permanent private dwelling or individually metered apartment on TNMP Residential Service and NEC residential non-demand service."),
            limitations=["Complete TNMP cycle 99 service months with a verified NEC price for the documented retail bill date. "
                         "The NEC statement must follow or coincide with the TNMP invoice. Solar and storage require installation-specific approval."],
            sources=list(dict.fromkeys([TARIFFS, READS, HISTORY[plan]] + [v[k] for v in rows.values() for k in ("source", "terms")])),
        ))
    return plans + BUSINESS.catalog()


def defaults(plan_id=RES):
    if BUSINESS.supports(plan_id):
        return BUSINESS.defaults(plan_id)
    plan = RES if plan_id is None else plan_id
    _schedule(plan)
    dates = _coverage(plan)
    if not dates:
        raise ValueError("No verified TNMP cycle with a reconciled NEC retail bill.")
    first, _, bill = next((row for row in dates if row[0] == date(2025, 10, 1)), dates[0])
    account = dict(tariff=plan, supply="NEC Co-op Energy", export_mode="none", voltage="secondary",
                   phase="single", voltage_v=240, meter_count=1, meter_cycle="99", rate_evidence_mode="verified",
                   tax_treatment="pretax_subtotal", opening_credit_kwh=0, opening_credit_usd=0,
                   cycle_kind="regular", billing_month=first.isoformat(), bill_date=bill.isoformat(),
                   account_source="", cycle_source="", eligibility_confirmed=False, der_ordinary_service_confirmed=False,
                   der_activation_date="", der_eligibility_source="", **dict.fromkeys(FLAGS, False))
    if plan == SMALL:
        account.update(monthly_peak_kw={}, kw_source="")
    return account


def hypothetical_defaults(plan_id=RES, *, day=None, end_day=None):
    if BUSINESS.supports(plan_id):
        return BUSINESS.hypothetical_defaults(plan_id, day=day, end_day=end_day)
    a = defaults(plan_id)
    first = iso_date(day or a["billing_month"], "service month").replace(day=1)
    stop = iso_date(end_day, "last service day") if end_day else first
    a.update(dict.fromkeys(FLAGS, True))
    a.update(hypothetical_account=True, eligibility_confirmed=True, billing_month=first.isoformat(),
             bill_date=hypothetical_bill_date(a["tariff"], first).isoformat(),
             account_source="Hypothetical established TNMP company meter, assigned class, and active ordinary NEC membership.",
             cycle_source="Hypothetical cycle 99 month-end read, published TNMP delivery invoice and separate NEC statement.",
             der_ordinary_service_confirmed=True, der_activation_date=first.isoformat(),
             der_eligibility_source="Hypothetical TNMP signed agreement, DG meter and PTO, including storage, and NEC confirmation of ordinary import charges without standby or buyback.")
    if a["tariff"] == SMALL:
        a["monthly_peak_kw"] = {start.strftime("%Y-%m"): 5 for start, _ in _months(first, stop)}
        a["kw_source"] = "Hypothetical utility measurement and assignment to TNMP Secondary Service ≤5 kW."
    return a


def hypothetical_bill_date(plan, first, *, after=None):
    if BUSINESS.supports(plan):
        return BUSINESS.delivery_invoice(first.replace(day=monthrange(first.year, first.month)[1]))
    last = first.replace(day=monthrange(first.year, first.month)[1])
    invoice = delivery_bill_date(last)
    earliest = max(invoice, after + timedelta(days=1)) if after else invoice
    for issue, offer in sorted(VARIABLE_OFFERS[plan].items()):
        bill = max(earliest, date.fromisoformat(issue))
        if bill <= min(date.fromisoformat(offer["bill_end"]), REVIEWED, last + timedelta(days=31)):
            return bill
    # An unpriced example retains its scheduled invoice. Validation reports the gap.
    return earliest


def _peak(a, first):
    records = a.get("monthly_peak_kw")
    peak = records.get(first.strftime("%Y-%m")) if isinstance(records, dict) else None
    if type(peak) not in (int, float) or not 0 <= peak <= 5 or not has_reference(a, "kw_source"):
        raise ValueError("Provide independently documented TNMP demand at or below 5 kW for this service month.")
    return peak


def validate_account(a, index, equipment=None):
    if isinstance(a, dict) and BUSINESS.supports(a.get("tariff")):
        return BUSINESS.validate_account(a, index, equipment)
    if not isinstance(a, dict):
        raise ValueError("Supply the TNMP delivery and NEC retail account.")
    plan = a.get("tariff")
    _schedule(plan)
    required = dict(supply="NEC Co-op Energy", export_mode="none", phase="single", voltage="secondary",
                    voltage_v=240, meter_count=1, meter_cycle="99", opening_credit_kwh=0, opening_credit_usd=0,
                    rate_evidence_mode="verified", tax_treatment="pretax_subtotal")
    if (any(a.get(k) != v or isinstance(a.get(k), bool) for k, v in required.items())
            or any(a.get(k) is not True for k in (*FLAGS, "eligibility_confirmed"))
            or not all(has_reference(a, k) for k in ("account_source", "cycle_source"))
            or a.get("provisional_assumptions_accepted", False) is not False):
        raise ValueError("Confirm ordinary TNMP cycle 99 delivery, meter assignment, the NEC contract and non-export pretax billing.")
    first, last, bill = calendar_cycle(a, index, "TNMP")
    _rates(plan, first, last, bill)
    if plan == SMALL:
        _peak(a, first)
    eq = equipment or {}
    if eq.get("pv") or eq.get("battery"):
        if (not eq.get("pv") or a.get("der_ordinary_service_confirmed") is not True
                or not has_reference(a, "der_eligibility_source") or iso_date(a.get("der_activation_date"), "TNMP PTO") > first
                or eq.get("battery") and (eq.get("renewable_only_charging") is not True or eq.get("no_battery_export") is not True)):
            raise ValueError("TNMP solar and storage require installation-specific approval, an active DG meter and ordinary NEC imports with zero export and PV-only charging.")


def validate_native_load(a, load):
    if BUSINESS.supports(a.get("tariff")):
        return BUSINESS.validate_native_load(a, load)
    v = np.asarray(load, dtype=float)
    if not v.size or not np.isfinite(v).all() or np.min(v) < 0:
        raise ValueError("TNMP requires finite, nonnegative native load intervals.")
    if a["tariff"] == SMALL and v.max() > 5:
        raise ValueError("TNMP small-secondary modeled native demand and imports must stay at or below 5 kW.")


def validate_state(account, index, state=None, equipment=None):
    if BUSINESS.supports(account.get("tariff")):
        return BUSINESS.validate_state(account, index, state, equipment)
    if state not in (None, {}):
        raise ValueError("TNMP non-export service has no carried credits or demand state.")


def validate_dispatch_inputs(account, native_load, *, export_enabled, grid_charging):
    if export_enabled or grid_charging:
        raise ValueError("TNMP dispatch requires zero export and PV-only storage charging.")
    validate_native_load(account, native_load)


def charge_lines(index, imports, exports, account, *, math, state=None):
    if BUSINESS.supports(account.get("tariff")):
        return BUSINESS.charge_lines(index, imports, exports, account, math=math, state=state)
    validate_state(account, index, state)
    plan = account["tariff"]
    first, last, bill = calendar_cycle(account, index, "TNMP")
    delivery, offer = _rates(plan, first, last, bill)
    if math.convex:
        if imports.is_constant():
            validate_native_load(account, imports.value)
        math.constraints.extend([imports >= 0, exports == 0])
        if plan == SMALL:
            math.constraints.append(imports <= 5)
        kwh, number = math.sum(imports) * math.hours, float
    else:
        if np.max(np.abs(exports)) > 1e-5:
            raise ValueError("TNMP supports zero export only.")
        validate_native_load(account, imports)
        kwh, number = Decimal(str(math.sum(imports) * math.hours)), Decimal
    lines = {"rep_base_charge": number(offer["monthly"]), "rep_energy": kwh * number(offer["per_kwh"])}
    lines.update({"tnmp_" + k: number(v) for k, v in delivery.monthly.items()})
    lines.update({"tnmp_" + k: kwh * number(v) for k, v in delivery.per_kwh.items()})
    metrics = dict(service_start=first.isoformat(), service_end=last.isoformat(), scheduled_read=last.isoformat(),
                   delivery_bill_date=delivery_bill_date(last).isoformat(), bill_date=bill.isoformat(), meter_cycle="99",
                   retail_supplier=offer["supplier"], efl_date=offer["label_date"], efl_sha256=offer["sha256"],
                   tnmp_schedule=SCHEDULE[plan], rep_usd_per_kwh=float(offer["per_kwh"]), rep_monthly_usd=float(offer["monthly"]),
                   delivery_monthly_usd=float(sum(delivery.monthly.values())), delivery_usd_per_kwh=float(sum(delivery.per_kwh.values())))
    if plan == SMALL:
        metrics["documented_demand_kw"] = _peak(account, first)
    sources = [TARIFFS, READS, *delivery.sources, HISTORY[plan], offer["source"], offer["terms"]]
    if account.get("der_ordinary_service_confirmed"):
        sources += [PTO, BUYBACK]
    return dict(lines=lines, next_state={}, is_complete_bill=False, excluded_components=list(EXCLUSIONS),
                rate_evidence_status="verified", assumption_model=None, rate_assumptions=[], metrics=metrics,
                rate_sources=list(dict.fromkeys(sources)),
                warnings=["Recurring pretax subtotal with TNMP delivery and NEC retail supply itemized separately."])
