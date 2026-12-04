"""Ordinary CenterPoint Houston delivery with a Houston-specific retail contract."""
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal
from functools import lru_cache

import numpy as np

from .texas_business import BusinessPlans, HOUSTON
from .centerpoint_tx_delivery import ARCHIVE, delivery_rates
from .centerpoint_tx_nec import VARIABLE_OFFERS
from .centerpoint_tx_retail import FIXED_OFFERS
from .texas_retail import calendar_cycle, coverage_windows, fixed_term_end, has_reference, iso_date

UTILITY = "centerpoint_houston_texas"
TIMEZONE = "America/Chicago"
FIRST, LAST = date(2025, 1, 1), date(2026, 10, 31)
REVIEWED_THROUGH = date(2026, 11, 19)
SMALL = "secondary_le_10_kva"
HISTORY = {
    "nec_houston_res": "https://neccoopenergy.com/residential-service/residential-historic-rates/centerpoint-area-historic-rates/",
    "nec_houston_small": "https://neccoopenergy.com/commercial-service/commercial-historic-rates/centerpoint-area-historic-rates/",
}
PTO = "https://www.centerpointenergy.com/en-us/Services/Pages/DGAP-FAQs.aspx?au=res&sa=HO"
BUYBACK = "https://neccoopenergy.com/for-members/buyback/"
EXCLUSIONS = (
    "State and local taxes, municipal gross-receipts reimbursement and separately billed PUC assessments",
)
FLAGS = {
    "eligibility_confirmed": "Confirmed CenterPoint Houston meter assignment and exact Houston retail contract",
    "ordinary_service_confirmed": "Established private premises with one standard 240 V single-phase meter and delivery point. Ordinary recurring rates with fully paid, uncorrected customer and REP bills, no shared service, resale, municipal credit, special facilities, opt-outs or other adjustments",
    "rider_territory_confirmed": "Meter location qualifies for each rider active in this cycle, including the Aug 26 2009 restoration-refund territory, May 1 1999 HL&P TC5 refund territory and June 5 / Oct 23 2025 restoration territories when applicable",
    "scheduled_read_confirmed": "Consecutive normal scheduled CenterPoint reads, with the closing scheduled read and CenterPoint delivery invoice both on the final service day and one full monthly charge",
    "retail_enrollment_confirmed": "Document the ordinary enrolled product and separately established eligibility",
}


BUSINESS = BusinessPlans(HOUSTON, {f"ambit_houston_{offer['term_months']}_demand": {**offer, "schedule": "secondary_gt_10_kva"}
     for offer in FIXED_OFFERS.values() if offer["supplier"] == "Ambit Texas, LLC"}, EXCLUSIONS)


def _plan(plan):
    if isinstance(plan, str):
        if plan in FIXED_OFFERS:
            return FIXED_OFFERS[plan]
        if VARIABLE_OFFERS.get(plan):
            return next(iter(VARIABLE_OFFERS[plan].values()))
    raise ValueError("Select a verified CenterPoint Houston retail contract.")


def _rates(plan, first, last, bill):
    offer = _plan(plan)
    if not FIRST <= first <= last <= LAST or not last <= bill <= min(REVIEWED_THROUGH, last + timedelta(days=31)):
        raise ValueError(
            "Select completed Houston cycles with a documented retail bill date within 31 days of the scheduled read."
        )
    if plan in FIXED_OFFERS:
        if first < iso_date(offer["label_date"], "Houston offer"):
            raise ValueError("Service predates this Houston fixed-price label.")
    else:
        for start, row in VARIABLE_OFFERS[plan].items():
            if start <= bill.isoformat() <= row["bill_end"]:
                offer = row
                break
        else:
            raise ValueError("No reconciled Houston NEC label for this retail bill date.")
    return offer, delivery_rates(offer["schedule"], first, last, bill_date=last)


@lru_cache(maxsize=None)
def _months(plan):
    offer = _plan(plan)
    end_of_term = fixed_term_end(iso_date(offer["label_date"], "offer"), offer) if plan in FIXED_OFFERS else LAST
    months = []
    start = FIRST
    while start <= LAST:
        end = start.replace(day=monthrange(start.year, start.month)[1])
        if end > end_of_term:
            break
        try:
            _rates(plan, start, end, end)
        except ValueError:
            pass
        else:
            months.append((start, end))
        start = end + timedelta(days=1)
    return tuple(months)


def account_fields(plan):
    if BUSINESS.supports(plan):
        return BUSINESS.fields()
    offer = _plan(plan)
    labels = dict(FLAGS)
    labels["eligibility_confirmed"] = (
        "CenterPoint assigned this nonresidential meter to secondary ≤10 kVA, with no active higher-class lock."
        if offer["schedule"] == SMALL
        else "CenterPoint assigned this individual private dwelling to Residential Service, with ordinary household use."
    )
    if plan in FIXED_OFFERS:
        labels["retail_enrollment_confirmed"] = offer["enrollment_confirmation"]
    elif offer["schedule"] == SMALL:
        labels["retail_enrollment_confirmed"] = (
            "NEC assigned the established private business to its single-phase below-10-kW commercial product. "
            "Ordinary imports, no buyback, member discounts, refunds or additional charges."
        )
    else:
        labels["retail_enrollment_confirmed"] = (
            "Established NEC member on this residential non-demand-meter product. Ordinary imports, "
            "no buyback, member discounts, refunds or additional charges."
        )
    fields = [dict(name=k, label=v, type="boolean") for k, v in labels.items()]
    fields.extend(
        [
            dict(
                name="account_source",
                label="Houston delivery assignment, signed retail enrollment, ordinary charges and scheduled-read evidence",
            ),
            dict(
                name="tax_treatment",
                choices=["pretax_subtotal"],
                label="Verified recurring subtotal before taxes and assessments",
            ),
        ]
    )
    if offer["schedule"] == SMALL:
        fields.extend(
            [
                dict(
                    name="kva_records",
                    label='Meter evidence by service month, e.g. {"2025-06": {"current_peak_kva": 8, "prior_11_max_kva": 9}}',
                ),
                dict(
                    name="minimum_interval_pf",
                    label="Documented lower bound on native-load true power factor over all modeled 15-minute intervals",
                ),
                dict(
                    name="kva_source",
                    label="Source of CenterPoint class assignment, 15-minute apparent-power records, no active higher-class assignment, and native-load power-factor bound",
                ),
            ]
        )
    if plan in FIXED_OFFERS:
        fields.extend(
            [
                dict(name="contract_start", label="Effective start of the signed fixed-price service term"),
                dict(name="contract_end", label="Last service day in this signed term"),
            ]
        )
    else:
        fields.extend(
            [
                dict(
                    name="der_ordinary_service_confirmed",
                    label="Active CenterPoint permission to operate the specified zero-export equipment and NEC agreement to ordinary import billing. No generator-based restoration charges, standby charges or separate buyback",
                ),
                dict(name="der_activation_date", label="Effective permission-to-operate date"),
                dict(
                    name="der_eligibility_source",
                    label="CenterPoint PTO, restoration-rider treatment and NEC import-service evidence for this equipment, including storage if applicable",
                ),
            ]
        )
    return fields


def catalog():
    result = []
    for plan in [*FIXED_OFFERS, *(p for p, rows in VARIABLE_OFFERS.items() if rows)]:
        offer = _plan(plan)
        fixed = plan in FIXED_OFFERS
        small = offer["schedule"] == SMALL
        months = _months(plan)
        label = offer["product"] + (" · " + offer["label_date"] if fixed else "")
        result.append(
            dict(
                id=plan,
                label=label,
                customer_class="commercial" if small else "residential",
                status="supported" if months else "unsupported",
                billing_supported=bool(months),
                dispatch_supported=bool(months),
                retail_supplier=offer["supplier"],
                supply_arrangements=[offer["supplier"]],
                account_fields=account_fields(plan),
                coverage=coverage_windows(months),
                interval_minutes=[15],
                voltage="secondary",
                representative_peak_kw=5 if small else 3,
                equipment_modes=(["grid_only"] if fixed else ["grid_only", "pv_only", "pv_battery"])
                if months
                else [],
                solar_modes=[] if fixed else ["non_export"],
                sources=[
                    ARCHIVE,
                    offer["terms"],
                    *([offer["source"]] if fixed else [r["source"] for r in VARIABLE_OFFERS[plan].values()]),
                ],
                eligibility=(
                    "Assigned private single-meter secondary service with current and preceding eleven monthly 15-minute peaks at or below 10 kVA."
                    if small
                    else "Single private dwelling on ordinary individually metered residential service."
                ),
                limitations=[
                    "Recurring subtotal before taxes and separately billed assessments. Complete calendar cycles with confirmed scheduled reads.",
                    (
                        "Fixed coverage illustrates activation on the label date. Enter the signed term. Grid-only."
                        if fixed
                        else "NEC prices follow actual retail bill dates. Solar and PV-charged storage require written ordinary-import treatment and zero exports."
                    ),
                ],
            )
        )
    return result + BUSINESS.catalog()


def defaults(plan_id=None):
    if BUSINESS.supports(plan_id):
        return BUSINESS.defaults(plan_id)
    if plan_id is None:
        plan_id = next(iter(FIXED_OFFERS))
    offer = _plan(plan_id)
    months = _months(plan_id)
    if not months:
        raise ValueError("No verified complete calendar cycle for this Houston contract.")
    first, last = next((p for p in months if p[0] == date(2025, 6, 1)), months[0])
    a = dict(
        tariff=plan_id,
        supply=offer["supplier"],
        export_mode="none",
        voltage="secondary",
        phase="single",
        voltage_v=240,
        meter_count=1,
        rate_evidence_mode="verified",
        tax_treatment="pretax_subtotal",
        cycle_kind="regular",
        billing_month=first.isoformat(),
        bill_date=last.isoformat(),
        account_source="",
        cycle_source="",
        opening_credit_kwh=0,
        opening_credit_usd=0,
        **dict.fromkeys(FLAGS, False)
    )
    if offer["schedule"] == SMALL:
        a.update(kva_records={}, minimum_interval_pf=None, kva_source="")
    if plan_id in FIXED_OFFERS:
        a.update(contract_start="", contract_end="")
    else:
        a.update(der_ordinary_service_confirmed=False, der_activation_date="", der_eligibility_source="")
    return a


def hypothetical_defaults(plan_id=None, *, day=None, end_day=None):
    if BUSINESS.supports(plan_id):
        return BUSINESS.hypothetical_defaults(plan_id, day=day, end_day=end_day)
    a = defaults(plan_id)
    plan_id = a["tariff"]
    offer = _plan(plan_id)
    first = iso_date(day or a["billing_month"], "service month")
    last = first.replace(day=monthrange(first.year, first.month)[1])
    a.update(dict.fromkeys(FLAGS, True))
    a.update(
        hypothetical_account=True,
        billing_month=first.isoformat(),
        bill_date=last.isoformat(),
        account_source="Illustrative ordinary private Houston meter within all applicable historical rider territories, with standard recurring charges and the selected Houston contract.",
        cycle_source="Hypothetical consecutive scheduled monthly reads with a final-day retail bill.",
    )
    if plan_id in FIXED_OFFERS:
        issued = iso_date(offer["label_date"], "Houston offer")
        a.update(contract_start=issued.isoformat(), contract_end=fixed_term_end(issued, offer).isoformat())
    else:
        a.update(
            der_ordinary_service_confirmed=True,
            der_activation_date=first.isoformat(),
            der_eligibility_source="Hypothetical active CenterPoint PTO for non-export PV and PV-charged storage, ordinary metered-import restoration charges and NEC import billing.",
        )
    if offer["schedule"] == SMALL:
        stop = iso_date(end_day, "ending date") if end_day else last
        month = first.replace(day=1)
        while month <= stop:
            a["kva_records"][month.isoformat()[:7]] = dict(current_peak_kva=8.0, prior_11_max_kva=8.0)
            month = month.replace(day=monthrange(month.year, month.month)[1]) + timedelta(days=1)
        a.update(
            minimum_interval_pf=0.9,
            kva_source="Hypothetical CenterPoint small-secondary assignment with no higher-class lock, metered monthly and preceding-eleven maxima and native true PF of at least 0.90.",
        )
    return a


def _kva_evidence(a, first):
    records = a.get("kva_records")
    row = records.get(first.isoformat()[:7]) if isinstance(records, dict) else None
    pf = a.get("minimum_interval_pf")
    if (
        not isinstance(row, dict)
        or set(row) != {"current_peak_kva", "prior_11_max_kva"}
        or any(type(v) not in (int, float) or not 0 <= v <= 10 for v in row.values())
        or type(pf) not in (int, float)
        or not 0 < pf <= 1
        or not has_reference(a, "kva_source")
    ):
        raise ValueError(
            "Document the current and preceding 11-month 15-minute kVA peaks, eligible assignment and a verified interval power-factor bound."
        )
    prior = []
    month = first
    for _ in range(11):
        month = (month - timedelta(days=1)).replace(day=1)
        previous = records.get(month.isoformat()[:7])
        if previous is not None:
            value = previous.get("current_peak_kva") if isinstance(previous, dict) else None
            if type(value) not in (int, float) or not 0 <= value <= row["prior_11_max_kva"]:
                raise ValueError("Metered peaks conflict with the preceding eleven-month maximum.")
            prior.append(value)
    if len(prior) == 11 and max(prior) != row["prior_11_max_kva"]:
        raise ValueError("Documented eleven-month maximum differs from the recorded monthly peaks.")
    return row


def validate_account(a, index, equipment=None):
    if isinstance(a, dict) and BUSINESS.supports(a.get("tariff")):
        return BUSINESS.validate_account(a, index, equipment)
    if not isinstance(a, dict):
        raise ValueError("Supply the Houston meter and enrolled retail contract.")
    plan = a.get("tariff")
    offer = _plan(plan)
    scope = dict(
        supply=offer["supplier"],
        export_mode="none",
        tax_treatment="pretax_subtotal",
        voltage="secondary",
        phase="single",
        voltage_v=240,
        meter_count=1,
        rate_evidence_mode="verified",
        opening_credit_kwh=0,
        opening_credit_usd=0,
    )
    if (
        any(a.get(k) != v or isinstance(a.get(k), bool) for k, v in scope.items())
        or any(a.get(k) is not True for k in FLAGS)
        or not has_reference(a, "account_source")
        or not has_reference(a, "cycle_source")
        or a.get("provisional_assumptions_accepted", False) is not False
    ):
        raise ValueError(
            "Confirm the Houston retailer, signed terms, delivery assignment, ordinary scheduled reads and recurring non-export subtotal."
        )
    first, last, bill = calendar_cycle(a, index, "CenterPoint Houston")
    offer, _ = _rates(plan, first, last, bill)
    if offer["schedule"] == SMALL:
        _kva_evidence(a, first)
    if plan in FIXED_OFFERS:
        start, end = iso_date(a.get("contract_start"), "contract start"), iso_date(
            a.get("contract_end"), "contract end"
        )
        if (
            not iso_date(offer["label_date"], "Houston EFL")
            <= start
            <= first
            <= last
            <= end
            <= fixed_term_end(start, offer)
        ):
            raise ValueError("The whole cycle must fall within the signed Houston offer and unexpired fixed term.")
    eq = equipment or {}
    if eq.get("pv") or eq.get("battery"):
        if (
            plan in FIXED_OFFERS
            or not eq.get("pv")
            or a.get("der_ordinary_service_confirmed") is not True
            or not has_reference(a, "der_eligibility_source")
            or iso_date(a.get("der_activation_date"), "PTO") > first
            or (
                eq.get("battery")
                and (eq.get("renewable_only_charging") is not True or eq.get("no_battery_export") is not True)
            )
        ):
            raise ValueError(
                "Houston DER requires an eligible NEC contract, active installation approval, ordinary import riders, non-export PV and PV-only storage charging."
            )


def validate_native_load(a, load):
    if BUSINESS.supports(a.get("tariff")):
        return BUSINESS.validate_native_load(a, load)
    v = np.asarray(load, dtype=float)
    if not v.size or not np.isfinite(v).all() or v.min() < 0:
        raise ValueError("Houston meter intervals must be complete, finite and nonnegative.")
    offer = _plan(a["tariff"])
    if offer.get("positive_usage_required") and not v.any():
        raise ValueError("This Houston fixed offer excludes zero-use months with possible inactivity fees.")
    if offer["schedule"] == SMALL:
        if v.max() > 10 * a["minimum_interval_pf"] or (a["tariff"] in VARIABLE_OFFERS and v.max() >= 10):
            raise ValueError(
                "Native real power exceeds the supported apparent-power or NEC small-commercial limit."
            )


def validate_state(account, index, state=None, equipment=None):
    if BUSINESS.supports(account.get("tariff")):
        return BUSINESS.validate_state(account, index, state, equipment)
    if state not in (None, {}):
        raise ValueError("Houston non-export service cannot carry credits or other state.")


def charge_lines(index, imports, exports, account, *, math, state=None):
    if BUSINESS.supports(account.get("tariff")):
        return BUSINESS.charge_lines(index, imports, exports, account, math=math, state=state)
    validate_state(account, index, state)
    first, last, bill = calendar_cycle(account, index, "CenterPoint Houston")
    plan = account["tariff"]
    offer, delivery = _rates(plan, first, last, bill)
    if math.convex:
        math.constraints.extend([imports >= 0, exports == 0])
        if offer["schedule"] == SMALL:
            math.constraints.append(imports <= 10 * account["minimum_interval_pf"])
        kwh = math.sum(imports) * math.hours
        number = float
    else:
        if np.max(np.abs(exports)) > 1e-5:
            raise ValueError("Houston retail contracts require zero export.")
        validate_native_load(account, imports)
        kwh = Decimal(str(math.sum(imports) * math.hours))
        number = Decimal
    lines = {"rep_base_charge": number(offer["monthly"]), "rep_energy": kwh * number(offer["per_kwh"])}
    if "usage_fee_below_kwh" in offer:
        if math.convex and not imports.is_constant():
            raise ValueError("This fixed contract requires known grid-only imports for its usage fee.")
        readings = imports.value if math.convex else imports
        usage = sum(Decimal(str(v)) for v in readings) * Decimal(".25")
        lines["rep_low_usage_fee"] = (
            number(offer["usage_fee_usd"]) if usage < offer["usage_fee_below_kwh"] else number("0")
        )
    lines.update({"centerpoint_" + key: number(rate) for key, rate in delivery.monthly.items()})
    lines.update({"centerpoint_" + key: kwh * number(rate) for key, rate in delivery.per_kwh.items()})
    metrics = dict(
        service_start=first.isoformat(),
        service_end=last.isoformat(),
        scheduled_read=last.isoformat(),
        bill_date=bill.isoformat(),
        retail_supplier=offer["supplier"],
        efl_date=offer["label_date"],
        efl_sha256=offer["sha256"],
        centerpoint_schedule=offer["schedule"],
        rep_usd_per_kwh=float(offer["per_kwh"]),
        rep_monthly_usd=float(offer["monthly"]),
        delivery_usd_per_kwh=float(sum(delivery.per_kwh.values())),
        delivery_monthly_usd=float(sum(delivery.monthly.values())),
    )
    if offer["schedule"] == SMALL:
        metrics.update(_kva_evidence(account, first), minimum_interval_pf=account["minimum_interval_pf"])
    return dict(
        lines=lines,
        next_state={},
        is_complete_bill=False,
        excluded_components=list(EXCLUSIONS),
        rate_evidence_status="verified",
        assumption_model=None,
        rate_assumptions=[],
        metrics=metrics,
        rate_sources=[offer["source"], offer["terms"], *delivery.sources]
        + ([HISTORY[plan]] if plan in VARIABLE_OFFERS else [])
        + ([PTO, BUYBACK] if account.get("der_ordinary_service_confirmed") else []),
        warnings=[
            "Houston retail supply and CenterPoint delivery are itemized separately. The total is a recurring pretax subtotal."
        ],
    )
