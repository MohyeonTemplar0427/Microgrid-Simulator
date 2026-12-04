"""CPS Energy bundled electric service for ordinary San Antonio RE and PL accounts."""
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal

import numpy as np

from .cps_energy_rates import MONTHS, rates_for_month
from .texas_retail import calendar_cycle, coverage_windows, has_reference, iso_date

UTILITY = "cps_energy"
RES, SMALL = "RE", "PL"
REVIEWED = date(2026, 12, 2)
RATE_SITE = "https://www.cpsenergy.com/content/corporate/en/about-us/who-we-are/rates.html"
DOCS = "https://www.cpsenergy.com/content/dam/corporate/en/Documents/"
BASE_SOURCES = {
    RES: DOCS + "2024_Rate_ResidentialElectric.pdf",
    SMALL: DOCS + "2024_Rate_GeneralService.pdf",
}
BASE_HASHES = {
    RES: "ff3c63eb431c37d7592538e179e473acde1eda00f193419fad2d749951cfd0c4",
    SMALL: "f3a05972e460d33fae682aad7feaa83635c5be0dde8de44e0ae02ead5b5488a2",
}
DG_MANUAL = DOCS + "Distributed%20Generation%20Manual.pdf"
SOLAR_BILL = DOCS + "EnergyEfficiency/Solar_Billing_Facts_12425_ADA.pdf"
BATTERY_PROGRAM = "https://www.cpsenergy.com/en/forms/battery-storage-program-enrollment-form.html"
EXCLUSIONS = [
    "Taxes, separately billed assessments and non-electric City of San Antonio services",
]
FLAGS = {
    "eligibility_confirmed": "CPS assigned this meter to the selected bundled electric rate.",
    "ordinary_service_confirmed": (
        "One established private account inside San Antonio on standard single-phase secondary service, "
        "one 120/240 V meter and delivery point, standard minimum, timely payment and ordinary charges. "
        "No assistance, budget billing, individual credits, standby, rebates, shared service or resale."
    ),
    "cycle_confirmed": (
        "Actual CPS meter reads and the original bill confirm a complete calendar cycle, one full "
        "monthly charge, a matching assigned CPS billing month and one set of fuel and regulatory "
        "factors. Enter its actual issue date. No estimated reads, proration or corrected charges."
    ),
}
PL_DEMAND = (
    "CPS demand-meters this standard PL account at 15 minutes. The metered power factor is at least "
    "85% lagging, with no demand adjustment, higher contract minimum or high-voltage discount."
)
DER_EVIDENCE = (
    "CPS enrolled this customer-owned, behind-the-meter installation in its small net-metered RE service with "
    "physical zero export, sizing to serve onsite use and ordinary billing on metered imports. "
    "The interconnection agreement, permission to operate and required CPS metering are active. "
    "No aggregated meters, opening credits, demand-response payments or special riders."
)


def _plan(code):
    if not isinstance(code, str) or code not in BASE_SOURCES:
        raise ValueError("Select CPS Residential Electric RE or General Service PL.")
    return code


def _dates(month):
    first = date.fromisoformat(month + "-01")
    return first, first.replace(day=monthrange(first.year, first.month)[1])


def account_fields(plan_id=RES):
    common = [dict(name=k, type="boolean", label=v) for k, v in FLAGS.items()]
    common.extend([
        dict(name="class_confirmed", type="boolean", label=(
            "One individually metered dwelling for residential use only, without mixed use or resale."
            if plan_id == RES else
            "Ordinary CPS PL commercial load, all requirements at one point, with no other energy "
            "source used for an equivalent purpose, generator, shared facility or resale."
        )),
        dict(name="account_source", label="Evidence for assigned CPS rate, jurisdiction, ordinary charges and meter conditions"),
    ])
    if plan_id == SMALL:
        return common + [
            dict(name="demand_meter_confirmed", type="boolean", label=PL_DEMAND),
            dict(name="summer_peaks_kw", label="Opening CPS summer demand records by month, e.g. {\"2025-06\": 7.5} (kW)"),
            dict(name="demand_history_source", label="CPS meter or bill evidence for actual summer peaks and applicable power factor"),
        ]
    return common + [
        dict(name="der_ordinary_service_confirmed", type="boolean", label=DER_EVIDENCE),
        dict(name="der_activation_date", label="Effective date of CPS permission to operate the installed system"),
        dict(name="der_eligibility_source", label="Evidence for approved PV, capacity, metering, zero export and import billing"),
        dict(name="battery_interconnection_confirmed", type="boolean", label=(
            "CPS approval includes the installed storage, PV-only charging and physical zero export."
        )),
    ]


def catalog():
    windows = coverage_windows(_dates(m) for m in MONTHS)
    return [dict(
        id=code,
        label="CPS Energy · " + ("Residential Electric (RE)" if code == RES else "General Service (PL)"),
        customer_class="residential" if code == RES else "commercial",
        status="supported", billing_supported=True, dispatch_supported=True,
        retail_supplier="CPS Energy", supply_arrangements=["CPS Energy"],
        account_fields=account_fields(code), coverage=windows, interval_minutes=[15],
        voltage="secondary", representative_peak_kw=3 if code == RES else 18,
        equipment_modes=["grid_only", "pv_only", "pv_battery"] if code == RES else ["grid_only"],
        solar_modes=["non_export"] if code == RES else [],
        eligibility=(FLAGS["ordinary_service_confirmed"] if code == RES else PL_DEMAND),
        limitations=[
            "Recurring pretax electric subtotal using confirmed CPS calendar billing months. "
            + ("Approved zero-export PV and PV-charged storage only." if code == RES else
               "Demand-metered PL only. Positive-use bills with unresolved binding minimum treatment reject."),
        ],
        sources=list(dict.fromkeys([BASE_SOURCES[code], RATE_SITE, *(
            source for month in MONTHS for source in rates_for_month(month, code).sources
        )])),
    ) for code in (RES, SMALL)]


def defaults(plan_id=RES):
    code = _plan(plan_id or RES)
    first, last = _dates("2025-06" if "2025-06" in MONTHS else MONTHS[0])
    account = dict(
        tariff=code, supply="CPS Energy", export_mode="none", voltage="secondary", phase="single",
        voltage_v=240, meter_count=1, rate_evidence_mode="verified", tax_treatment="pretax_subtotal",
        opening_credit_usd=0., opening_credit_kwh=0., billing_month=first.isoformat(),
        bill_date=last.isoformat(), cycle_kind="regular", cycle_source="", account_source="",
        class_confirmed=False, **dict.fromkeys(FLAGS, False),
    )
    if code == SMALL:
        account.update(demand_meter_confirmed=False, demand_history_source="", summer_peaks_kw={})
    else:
        account.update(der_ordinary_service_confirmed=False, der_eligibility_source="",
                       der_activation_date="", battery_interconnection_confirmed=False)
    return account


def _summer_before(first):
    """Required actual summer months preceding the cycle, through the last September."""
    year = first.year if first.month >= 6 else first.year - 1
    stop = min(first.month, 10) if first.month >= 6 else 10
    return [f"{year}-{month:02d}" for month in range(6, stop)]


def hypothetical_defaults(plan_id=RES, *, day=None, end_day=None):
    a = defaults(plan_id)
    first = iso_date(day or a["billing_month"], "first CPS service day")
    if first.day != 1:
        raise ValueError("Start a CPS example on the first day of a complete billing cycle.")
    _, last = _dates(first.strftime("%Y-%m"))
    a.update(dict.fromkeys(FLAGS, True))
    a.update(
        hypothetical_account=True, class_confirmed=True, billing_month=first.isoformat(),
        bill_date=last.isoformat(), account_source="Hypothetical established San Antonio CPS meter assigned to "
        + a["tariff"] + " with ordinary single-phase service and standard charges.",
        cycle_source="Hypothetical actual-read CPS cycle aligned to this calendar month and billed on its closing day.",
    )
    if a["tariff"] == SMALL:
        a.update(demand_meter_confirmed=True, summer_peaks_kw=dict.fromkeys(_summer_before(first), 9.),
                 demand_history_source="Hypothetical CPS demand-meter records and confirmed ordinary power factor.")
    else:
        a.update(der_ordinary_service_confirmed=True, der_activation_date=first.isoformat(),
                 battery_interconnection_confirmed=True, der_eligibility_source=(
                     "Hypothetical CPS small net-metered RE enrollment and permission to operate customer-owned "
                     "PV and PV-charged storage with physical zero export."
                 ))
    return a


def _cycle(a, index):
    first, last, issued = calendar_cycle(a, index, "CPS Energy")
    if not last <= issued <= REVIEWED:
        raise ValueError("Supply the actual CPS issue date on or after closing and within the reviewed period.")
    return first, last, rates_for_month(first.strftime("%Y-%m"), a["tariff"])


def _kw(value):
    return type(value) in (int, float) and np.isfinite(value) and value >= 0


def validate_account(a, index, equipment=None):
    if not isinstance(a, dict):
        raise ValueError("Supply the CPS Energy electric account.")
    code = _plan(a.get("tariff"))
    required = dict(supply="CPS Energy", export_mode="none", voltage="secondary", phase="single",
                    voltage_v=240, meter_count=1, rate_evidence_mode="verified", tax_treatment="pretax_subtotal",
                    opening_credit_usd=0, opening_credit_kwh=0)
    if (any(a.get(k) != v or isinstance(a.get(k), bool) for k, v in required.items())
            or any(a.get(k) is not True for k in (*FLAGS, "class_confirmed"))
            or not all(has_reference(a, k) for k in ("account_source", "cycle_source"))
            or a.get("provisional_assumptions_accepted", False) is not False):
        raise ValueError("Document the assigned CPS rate, ordinary service, monthly cycle and zero-credit pretax account.")
    first, _, _ = _cycle(a, index)
    eq = equipment or {}
    if code == SMALL:
        if a.get("demand_meter_confirmed") is not True or not has_reference(a, "demand_history_source"):
            raise ValueError("PL requires a confirmed 15-minute demand meter, normal power factor and summer history.")
        if eq.get("pv") or eq.get("battery"):
            raise ValueError("General Service PL supports grid-only ordinary commercial loads.")
    elif eq.get("pv") or eq.get("battery"):
        capacity = eq.get("pv_ac_kw")
        battery = eq.get("battery_kw") if eq.get("battery") else 0.
        if (not eq.get("pv") or a.get("der_ordinary_service_confirmed") is not True
                or not has_reference(a, "der_eligibility_source")
                or iso_date(a.get("der_activation_date"), "CPS permission to operate") > first
                or not _kw(capacity) or capacity <= 0 or not _kw(battery) or capacity + battery > 25
                or eq.get("battery") and (
                    battery <= 0 or a.get("battery_interconnection_confirmed") is not True
                    or eq.get("renewable_only_charging") is not True or eq.get("no_battery_export") is not True
                )):
            raise ValueError("CPS RE requires documented approved zero-export PV or PV-charged storage within 25 kW AC.")


def validate_native_load(account, load):
    values = np.asarray(load, dtype=float)
    if values.ndim != 1 or not values.size or not np.isfinite(values).all() or np.min(values) < -1e-7:
        raise ValueError("CPS billing requires complete finite nonnegative 15-minute data.")


def validate_dispatch_inputs(account, native_load, *, export_enabled, grid_charging):
    if export_enabled or grid_charging:
        raise ValueError("CPS dispatch requires non-export operation and PV-only storage charging.")
    validate_native_load(account, native_load)


def _starting_peaks(a, first, state):
    """Return only measured summer history available before this billing cycle."""
    needed = _summer_before(first)
    if state is None:
        values = a.get("summer_peaks_kw")
    else:
        previous = first - timedelta(days=1)
        if (not isinstance(state, dict) or set(state) != {"last_billing_month", "summer_peaks_kw"}
                or state["last_billing_month"] != previous.replace(day=1).isoformat()):
            raise ValueError("PL demand state must continue monthly cycles in chronological order.")
        values = state["summer_peaks_kw"]
        if first.month == 6:
            # May closes with the four previous summer peaks; June starts a fresh summer.
            _check_peaks(values, _summer_before(previous.replace(day=1)))
            return {}
    _check_peaks(values, needed)
    return values.copy()


def _check_peaks(values, needed):
    if (not isinstance(values, dict) or set(values) != set(needed)
            or not all(_kw(value) for value in values.values())):
        raise ValueError("Supply exactly the preceding applicable measured summer monthly peaks in kW.")


def validate_state(a, index, state=None, equipment=None):
    if a.get("tariff") == SMALL:
        _starting_peaks(a, iso_date(a.get("billing_month"), "CPS billing month"), state)
    elif state not in (None, {}):
        raise ValueError("RE has no carried demand or export credits.")


def charge_lines(index, imports, exports, a, *, math, state=None):
    first, last, factors = _cycle(a, index)
    validate_state(a, index, state)
    if math.convex:
        math.constraints.extend([imports >= 0, exports == 0])
        volume = math.sum(imports) * math.hours
        number = float
    else:
        validate_native_load(a, imports)
        if len(imports) != len(index) or np.shape(exports) != (len(index),) or not np.isfinite(exports).all() or np.max(np.abs(exports)) > 1e-5:
            raise ValueError("CPS billing requires matching meter flows and zero exports throughout.")
        volume = Decimal(str(math.sum(imports) * math.hours))
        number = Decimal
    summer = 6 <= first.month <= 9
    zero = number("0")
    fixed = number("9.50")
    minimum = fixed
    metrics = {}
    next_state = {}
    if a["tariff"] == SMALL:
        peaks = _starting_peaks(a, first, state)
        measured = math.demand(imports, index, minutes=15, exact=math.convex)
        if not math.convex:
            measured = Decimal(str(measured))
        ratchet = zero if summer else number("0.8") * number(str(max(peaks.values())))
        billed = math.maximum(measured, ratchet, exact=True)
        excess = math.maximum(billed - number("5"), zero, exact=True)
        block = number("1600") + number("200") * excess
        # A falling marginal price requires an exactly filled first block.
        block_kwh = math.minimum(volume, block)
        energy = number("0.07817") * block_kwh + number("0.03610") * (volume - block_kwh)
        minimum += number("4.35") * excess
        metrics.update(measured_peak_kw=measured, previous_summer_ratchet_kw=ratchet,
                       billing_demand_kw=billed, first_block_limit_kwh=block)
        if summer:
            peaks[first.strftime("%Y-%m")] = measured if math.convex else float(measured)
        next_state = dict(last_billing_month=first.isoformat(), summer_peaks_kw=peaks)
    else:
        energy = number("0.07503") * volume
    capacity_rate = number("0.02150" if summer else "0.01087" if a["tariff"] == SMALL else "0")
    capacity = capacity_rate * math.maximum(volume - number("600"), zero, exact=math.convex and a["tariff"] == SMALL)
    lines = dict(service_availability=fixed, energy=energy, peak_capacity=capacity,
                 fuel_adjustment=number(factors.fuel) * volume,
                 regulatory_adjustment=number(factors.regulatory) * volume)
    # Both readings of the credit protection yield the same result on this domain.
    # For positive-use PL cycles with a binding minimum, the relative ordering
    # of the fuel/regulatory increments and the minimum has not been verified.
    raw = sum(lines.values())
    # The verified RE volumetric rate including both adjustments is positive.
    # RE's base charge alone is its minimum, even for a month with no imports.
    uplift = zero
    if a["tariff"] == SMALL:
        uplift = math.maximum(minimum - raw, zero, exact=math.convex)
        base = fixed + energy + capacity
        base_uplift = math.maximum(minimum - base, zero, exact=math.convex)
        after_base_floor = math.maximum(minimum - (raw + base_uplift), zero, exact=math.convex)
        if math.convex:
            math.constraints.append(uplift == base_uplift + after_base_floor)
        elif abs(uplift - (base_uplift + after_base_floor)) > Decimal("0.00000001"):
            raise ValueError("CPS PL minimum bill treatment with positive usage and adjustments is unresolved for this cycle.")
    lines["minimum_bill_adjustment"] = uplift
    metrics.update(
        billing_month=first.isoformat(), service_start=first.isoformat(), service_end=last.isoformat(),
        bill_date=a["bill_date"], summer_billing=summer, standard_minimum_usd=minimum,
        peak_capacity_usd_per_kwh=float(capacity_rate), fuel_usd_per_kwh=float(factors.fuel),
        regulatory_usd_per_kwh=float(factors.regulatory), base_schedule=a["tariff"],
        base_tariff_sha256=BASE_HASHES[a["tariff"]], adjustment_source_sha256=list(factors.source_sha256),
    )
    if not math.convex:
        metrics = {k: float(v) if isinstance(v, Decimal) else v for k, v in metrics.items()}
    sources = [BASE_SOURCES[a["tariff"]], *factors.sources]
    if a.get("der_ordinary_service_confirmed") and a["tariff"] == RES:
        sources.extend((DG_MANUAL, SOLAR_BILL))
        if a.get("battery_interconnection_confirmed"):
            sources.append(BATTERY_PROGRAM)
    return dict(lines=lines, next_state=next_state, metrics=metrics, rate_sources=list(dict.fromkeys(sources)),
                is_complete_bill=False, rate_evidence_status="verified", assumption_model=None, rate_assumptions=[],
                excluded_components=list(EXCLUSIONS), warnings=[
                    "Recurring CPS electricity charges before taxes, separately billed assessments and non-electric city services."
                ])
