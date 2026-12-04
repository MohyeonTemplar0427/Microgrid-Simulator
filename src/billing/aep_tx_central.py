"""Ordinary AEP Texas Central delivery and NEC Co-op Energy variable import service."""
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal
from functools import lru_cache

import numpy as np

from .texas_business import BusinessPlans, CENTRAL
from .aep_tx_central_business_retail import AMBIT_CENTRAL_OFFERS
from .aep_tx_central_delivery import delivery_rates
from .aep_tx_central_nec import VARIABLE_OFFERS
from .texas_retail import calendar_cycle, coverage_windows, has_reference, iso_date

UTILITY = "aep_texas_central"
RES, SMALL = "nec_aep_central_res", "nec_aep_central_small"
FIRST, LAST = date(2025, 1, 1), date(2026, 11, 30)
REVIEWED = date(2026, 12, 2)
ARCHIVE = "https://www.aeptexas.com/company/about/rates/"
PTO = "https://www.aeptexas.com/business/builders/generating-equipment"
BUYBACK = "https://neccoopenergy.com/for-members/buyback/"
HISTORY = {
    RES: "https://neccoopenergy.com/residential-service/residential-historic-rates/aep-area-historic-rates/",
    SMALL: "https://neccoopenergy.com/commercial-service/commercial-historic-rates/aep-area-historic-rates/",
}
EXCLUSIONS = (
    "State and local taxes, municipal gross-receipts reimbursement and separately billed assessments",
)
FLAGS = {
    "central_territory_confirmed": "The meter qualifies for ordinary legacy Central riders, including the May 1, 1999 TC-3 and Docket 49308 restoration territories when applicable. Excludes former Oncor McAllen/Mission meters transferred under Docket 49402.",
    "ordinary_service_confirmed": "Established private premises on standard 120/240 V single-phase service, one meter and one delivery point for the customer's own use. Fully paid, uncorrected customer and REP bills, ordinary riders, no switch within the cycle, competitive metering, special facilities, exemptions, standby, shared service or resale.",
    "scheduled_read_confirmed": "AEP assigned this meter to cycle 31. Consecutive normal month-end reads, the same designated delivery billing month, one full monthly charge and a delivery invoice rendered on the final service day are documented. Enter the separate NEC bill date for each cycle.",
    "retail_enrollment_confirmed": "Active ordinary NEC IOU variable membership for this meter, without buyback, PowerPerks credits, discounts, patronage refunds or individual price adjustments.",
}
DER_LABEL = (
    "AEP issued permission to operate this zero-export installation under its interconnection agreement. "
    "NEC confirmed ordinary import billing, with no standby, self-generation rider charges, "
    "aggregation or buyback for the specified equipment."
)


BUSINESS = BusinessPlans(CENTRAL, AMBIT_CENTRAL_OFFERS, EXCLUSIONS)


def _schedule(plan):
    if not isinstance(plan, str) or plan not in HISTORY:
        raise ValueError("Select the AEP Texas Central NEC residential or small-commercial plan.")
    return "residential" if plan == RES else "secondary_le_10_kw"


def _rates(plan, first, last, bill):
    schedule = _schedule(plan)
    if not FIRST <= first <= last <= LAST or not last <= bill <= min(REVIEWED, last + timedelta(days=31)):
        raise ValueError(
            "Select a reviewed complete AEP Central cycle and its regular NEC bill within 31 days of the closing read."
        )
    for start, offer in VARIABLE_OFFERS[plan].items():
        if start <= bill.isoformat() <= offer["bill_end"]:
            return offer, delivery_rates(schedule, first, last, bill_date=last, billing_month=first)
    raise ValueError("No reconciled NEC AEP Texas Central price for that retail bill date.")


def _calendar_months(first, stop):
    while first <= stop:
        last = first.replace(day=monthrange(first.year, first.month)[1])
        yield first, last
        first = last + timedelta(days=1)


@lru_cache(maxsize=2)
def _supported_months(plan):
    cycles = []
    for first, last in _calendar_months(FIRST, LAST):
        try:
            _rates(plan, first, last, last)
        except ValueError:
            continue
        cycles.append((first, last))
    return tuple(cycles)


@lru_cache(maxsize=2)
def _delivery_months(plan):
    schedule = _schedule(plan)
    cycles = []
    for first, last in _calendar_months(FIRST, LAST):
        try:
            delivery_rates(schedule, first, last, bill_date=last, billing_month=first)
        except ValueError:
            continue
        cycles.append((first, last))
    return tuple(cycles)


def account_fields(plan):
    if BUSINESS.supports(plan):
        return BUSINESS.fields()
    small = _schedule(plan) == "secondary_le_10_kw"
    fields = [dict(name=key, type="boolean", label=label) for key, label in FLAGS.items()]
    fields.extend(
        [
            dict(
                name="eligibility_confirmed",
                type="boolean",
                label=(
                    "AEP assigned the meter to secondary service ≤10 kW with no active higher-class assignment. "
                    "NEC confirmed single-phase small-commercial service below 10 kW."
                    if small
                    else "Individually metered private dwelling on AEP Residential Service and NEC residential non-demand service."
                ),
            ),
            dict(
                name="account_source",
                label="Evidence of AEP delivery class, territory, ordinary riders, scheduled dates and NEC enrollment",
            ),
            dict(
                name="meter_cycle",
                label="Documented AEP monthly meter cycle",
                choices=["31"],
            ),
            dict(
                name="tax_treatment",
                label="Recurring charges before taxes and assessments",
                choices=["pretax_subtotal"],
            ),
        ]
    )
    if small:
        fields.extend(
            [
                dict(
                    name="kw_records",
                    label='Documented peaks in kW by service month, e.g. {"2025-06":{"current_peak_kw":7,"prior_11_max_kw":9}}',
                ),
                dict(
                    name="kw_source",
                    label="AEP meter class, monthly demand or utility determination, prior eleven months and higher-class assignment evidence",
                ),
            ]
        )
    fields.extend(
        [
            dict(name="der_ordinary_service_confirmed", type="boolean", label=DER_LABEL),
            dict(name="der_activation_date", label="Effective permission-to-operate date"),
            dict(
                name="der_eligibility_source",
                label="Installation-specific AEP and NEC import-service evidence, including storage if present",
            ),
        ]
    )
    return fields


def catalog():
    plans = []
    for plan in HISTORY:
        rows = VARIABLE_OFFERS[plan]
        months = _supported_months(plan)
        small = plan == SMALL
        plans.append(
            dict(
                id=plan,
                label="NEC Co-op Energy · "
                + ("small-commercial variable" if small else "residential variable"),
                customer_class="commercial" if small else "residential",
                status="supported" if months else "unsupported",
                billing_supported=bool(months),
                dispatch_supported=bool(months),
                retail_supplier="NEC Co-op Energy",
                supply_arrangements=["NEC Co-op Energy"],
                account_fields=account_fields(plan),
                coverage=coverage_windows(_delivery_months(plan)),
                retail_bill_coverage=coverage_windows(
                    (date.fromisoformat(start), date.fromisoformat(row["bill_end"]))
                    for start, row in sorted(rows.items())
                ),
                interval_minutes=[15],
                voltage="secondary",
                representative_peak_kw=5 if small else 3,
                equipment_modes=["grid_only", "pv_only", "pv_battery"] if months else [],
                solar_modes=["non_export"] if months else [],
                eligibility=(
                    "Assigned small secondary meter. Current and prior eleven monthly demand peaks ≤10 kW. NEC requires current peak <10 kW."
                    if small
                    else "Standard individually metered private dwelling with a residential non-demand NEC contract."
                ),
                limitations=[
                    "Verified recurring pretax subtotal. Delivery periods require AEP meter cycle 31 and a month-end AEP invoice. "
                    "A separately documented NEC bill date determines the retail price. Solar/storage requires written approval."
                ],
                sources=list(
                    dict.fromkeys(
                        [ARCHIVE, HISTORY[plan]] + [r[k] for r in rows.values() for k in ("terms", "source")]
                    )
                ),
            )
        )
    return plans + BUSINESS.catalog()


def defaults(plan_id=RES):
    if BUSINESS.supports(plan_id):
        return BUSINESS.defaults(plan_id)
    plan = RES if plan_id is None else plan_id
    _schedule(plan)
    months = _supported_months(plan)
    if not months:
        raise ValueError("No complete AEP Texas Central cycle with verified delivery and NEC supply.")
    first, last = next((m for m in months if m[0] == date(2025, 6, 1)), months[0])
    account = dict(
        tariff=plan,
        supply="NEC Co-op Energy",
        export_mode="none",
        voltage="secondary",
        phase="single",
        voltage_v=240,
        meter_count=1,
        rate_evidence_mode="verified",
        tax_treatment="pretax_subtotal",
        opening_credit_kwh=0,
        opening_credit_usd=0,
        cycle_kind="regular",
        billing_month=first.isoformat(),
        bill_date=last.isoformat(),
        meter_cycle="31",
        account_source="",
        cycle_source="",
        eligibility_confirmed=False,
        der_ordinary_service_confirmed=False,
        der_activation_date="",
        der_eligibility_source="",
        **dict.fromkeys(FLAGS, False),
    )
    if plan == SMALL:
        account.update(kw_records={}, kw_source="")
    return account


def hypothetical_defaults(plan_id=RES, *, day=None, end_day=None):
    if BUSINESS.supports(plan_id):
        return BUSINESS.hypothetical_defaults(plan_id, day=day, end_day=end_day)
    a = defaults(plan_id)
    first = iso_date(day or a["billing_month"], "service month")
    last = first.replace(day=monthrange(first.year, first.month)[1])
    a.update(dict.fromkeys(FLAGS, True))
    a.update(
        hypothetical_account=True,
        eligibility_confirmed=True,
        billing_month=first.isoformat(),
        bill_date=last.isoformat(),
        account_source="Hypothetical established legacy Central premises, ordinary AEP meter and NEC membership for this class.",
        cycle_source="Hypothetical established AEP cycle 31 meter on the published calendar, both the delivery bill and the separate NEC bill issued on its normal month-end read.",
        der_ordinary_service_confirmed=True,
        der_activation_date=first.isoformat(),
        der_eligibility_source="Hypothetical active AEP interconnection agreement and PTO covering PV and storage, no export and ordinary metered imports under NEC and AEP riders.",
    )
    stop = iso_date(end_day, "last service day") if end_day else last
    if a["tariff"] == SMALL:
        a["kw_records"] = {
            start.strftime("%Y-%m"): dict(current_peak_kw=8, prior_11_max_kw=8)
            for start, _ in _calendar_months(first.replace(day=1), stop)
        }
        a[
            "kw_source"
        ] = "Hypothetical utility-confirmed class and demand history in kW, no higher-class assignment."
    return a


def _demand_record(a, first):
    records = a.get("kw_records")
    row = records.get(first.strftime("%Y-%m")) if isinstance(records, dict) else None
    if (
        not isinstance(row, dict)
        or set(row) != {"current_peak_kw", "prior_11_max_kw"}
        or any(type(v) not in (float, int) or not 0 <= v <= 10 for v in row.values())
        or not has_reference(a, "kw_source")
    ):
        raise ValueError(
            "Supply AEP's current peak and preceding eleven-month maximum in kW, each at most 10."
        )
    if row["current_peak_kw"] >= 10:
        raise ValueError("NEC small-commercial enrollment requires current demand strictly below 10 kW.")
    previous = []
    for offset in range(1, 12):
        first = (first - timedelta(days=1)).replace(day=1)
        if first.strftime("%Y-%m") in records:
            record = records[first.strftime("%Y-%m")]
            peak = record.get("current_peak_kw") if isinstance(record, dict) else None
            if type(peak) not in (float, int) or not 0 <= peak <= row["prior_11_max_kw"]:
                raise ValueError("Supplied monthly peaks conflict with the prior eleven-month maximum.")
            previous.append(peak)
            # A complete intervening sequence bounds any possible increase in
            # the rolling maximum, even when eleven older readings are absent.
            older_max = record.get("prior_11_max_kw")
            if (
                len(previous) == offset
                and type(older_max) in (int, float)
                and row["prior_11_max_kw"] > max(older_max, *previous)
            ):
                raise ValueError("The prior eleven-month maximum conflicts with overlapping utility records.")
    if len(previous) == 11 and max(previous) != row["prior_11_max_kw"]:
        raise ValueError("Recorded monthly peaks do not reproduce the eleven-month maximum.")
    return row


def validate_account(a, index, equipment=None):
    if isinstance(a, dict) and BUSINESS.supports(a.get("tariff")):
        return BUSINESS.validate_account(a, index, equipment)
    if not isinstance(a, dict):
        raise ValueError("Supply the AEP Texas Central account.")
    plan = a.get("tariff")
    _schedule(plan)
    required = dict(
        supply="NEC Co-op Energy",
        export_mode="none",
        phase="single",
        voltage="secondary",
        voltage_v=240,
        meter_count=1,
        meter_cycle="31",
        opening_credit_kwh=0,
        opening_credit_usd=0,
        rate_evidence_mode="verified",
        tax_treatment="pretax_subtotal",
    )
    if (
        any(a.get(k) != v or isinstance(a.get(k), bool) for k, v in required.items())
        or any(a.get(k) is not True for k in (*FLAGS, "eligibility_confirmed"))
        or not all(has_reference(a, k) for k in ("account_source", "cycle_source"))
        or a.get("provisional_assumptions_accepted", False) is not False
    ):
        raise ValueError(
            "Confirm ordinary legacy AEP Central delivery, the NEC contract, dates and non-export pretax billing."
        )
    first, last, bill = calendar_cycle(a, index, "AEP Texas Central")
    _rates(plan, first, last, bill)
    if plan == SMALL:
        _demand_record(a, first)
    eq = equipment or {}
    if eq.get("pv") or eq.get("battery"):
        if (
            not eq.get("pv")
            or a.get("der_ordinary_service_confirmed") is not True
            or not has_reference(a, "der_eligibility_source")
            or iso_date(a.get("der_activation_date"), "permission to operate") > first
            or eq.get("battery")
            and (eq.get("renewable_only_charging") is not True or eq.get("no_battery_export") is not True)
        ):
            raise ValueError(
                "AEP Central DER requires active installation approval and ordinary non-export NEC service with PV-only storage charging."
            )


def validate_native_load(a, load):
    if BUSINESS.supports(a.get("tariff")):
        return BUSINESS.validate_native_load(a, load)
    v = np.asarray(load, dtype=float)
    if not v.size or not np.isfinite(v).all() or np.min(v) < 0:
        raise ValueError("AEP Texas Central requires complete finite nonnegative intervals.")
    if a["tariff"] == SMALL and np.max(v) >= 10:
        raise ValueError("The NEC small-commercial native load and imports must remain strictly below 10 kW.")


def validate_state(account, index, state=None, equipment=None):
    if BUSINESS.supports(account.get("tariff")):
        return BUSINESS.validate_state(account, index, state, equipment)
    if state not in (None, {}):
        raise ValueError("AEP Texas Central non-export service has no carried credits or demand state.")


def validate_dispatch_inputs(account, native_load, *, export_enabled, grid_charging):
    if export_enabled or grid_charging:
        raise ValueError("AEP Texas Central dispatch requires zero export and PV-only storage charging.")
    validate_native_load(account, native_load)


def charge_lines(index, imports, exports, account, *, math, state=None):
    if BUSINESS.supports(account.get("tariff")):
        return BUSINESS.charge_lines(index, imports, exports, account, math=math, state=state)
    validate_state(account, index, state)
    first, last, bill = calendar_cycle(account, index, "AEP Texas Central")
    plan = account["tariff"]
    offer, delivery = _rates(plan, first, last, bill)
    if math.convex:
        if imports.is_constant():
            validate_native_load(account, imports.value)
        math.constraints.extend([imports >= 0, exports == 0])
        # In the supported dispatch contract PV-only charging keeps imports <= native load.
        if plan == SMALL:
            math.constraints.append(imports <= 10)
        kwh = math.sum(imports) * math.hours
        number = float
    else:
        if np.max(np.abs(exports)) > 1e-5:
            raise ValueError("AEP Texas Central supports zero export only.")
        validate_native_load(account, imports)
        kwh = Decimal(str(math.sum(imports) * math.hours))
        number = Decimal
    lines = {"rep_base_charge": number(offer["monthly"]), "rep_energy": kwh * number(offer["per_kwh"])}
    lines.update({"aep_central_" + k: number(v) for k, v in delivery.monthly.items()})
    lines.update({"aep_central_" + k: kwh * number(v) for k, v in delivery.per_kwh.items()})
    fixed_base = delivery.monthly["customer_charge"] + delivery.monthly["metering_charge"]
    energy_base = delivery.per_kwh["distribution_system_charge"]
    fraction = delivery.income_tax_refund_fraction
    lines["aep_central_income_tax_refund"] = number(fraction) * (
        number(fixed_base) + kwh * number(energy_base)
    )
    metrics = dict(
        service_start=first.isoformat(),
        service_end=last.isoformat(),
        scheduled_read=last.isoformat(),
        delivery_bill_date=last.isoformat(),
        aep_delivery_billing_month=first.isoformat(),
        aep_meter_cycle="31",
        bill_date=bill.isoformat(),
        retail_supplier=offer["supplier"],
        efl_date=offer["label_date"],
        efl_sha256=offer["sha256"],
        aep_central_schedule=_schedule(plan),
        rep_usd_per_kwh=float(offer["per_kwh"]),
        rep_monthly_usd=float(offer["monthly"]),
        income_tax_refund_fraction=float(fraction),
        delivery_usd_per_kwh=float(sum(delivery.per_kwh.values()) + fraction * energy_base),
        delivery_monthly_usd=float(sum(delivery.monthly.values()) + fraction * fixed_base),
    )
    if plan == SMALL:
        metrics.update(_demand_record(account, first))
    sources = [
        offer["source"],
        offer["terms"],
        HISTORY[plan],
        *delivery.sources,
    ]
    if account.get("der_ordinary_service_confirmed"):
        sources += [PTO, BUYBACK]
    return dict(
        lines=lines,
        next_state={},
        is_complete_bill=False,
        excluded_components=list(EXCLUSIONS),
        rate_evidence_status="verified",
        assumption_model=None,
        rate_assumptions=[],
        metrics=metrics,
        rate_sources=sources,
        warnings=[
            "The recurring subtotal itemizes NEC supply and AEP Texas Central delivery before taxes and separately billed assessments."
        ],
    )
