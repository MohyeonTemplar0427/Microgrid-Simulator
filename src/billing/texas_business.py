"""Grid-only Ambit small-business contracts on demand-billed secondary delivery."""
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal
from functools import lru_cache

import numpy as np

from .texas_retail import calendar_cycle, coverage_windows, fixed_term_end, has_reference, iso_date

TNMP = "texas_new_mexico_power"
HOUSTON = "centerpoint_houston_texas"
CENTRAL = "aep_texas_central"
REVIEWED = date(2026, 12, 2)
LABELS = {TNMP: "TNMP", HOUSTON: "CenterPoint Houston", CENTRAL: "AEP Texas Central"}
CALENDAR = {TNMP: "99", HOUSTON: "normal_month_end", CENTRAL: "31"}
FLAGS = {
    "eligibility_confirmed": "Delivery utility assigned the greater-demand secondary class and non-4CP billing to this standard company meter. One private commercial delivery point, ordinary recurring charges, no existing generation, standby service, seasonal or agricultural provisions.",
    "contract_confirmed": "Signed territory-specific Ambit commercial EFL. Established, unaggregated account below 50 kW at enrollment, standard non-averaged billing and no optional charges, price adjustments or special terms.",
    "ordinary_riders_confirmed": "Meter and REP qualify for the ordinary riders, refunds and credits applicable to the historical territory. Original uncorrected, fully paid invoices, no exemptions or discretionary charges.",
    "scheduled_read_confirmed": "Consecutive actual reads cover a normal complete calendar month. The delivery invoice follows the documented utility schedule and the retail statement uses the entered date.",
}
REGION_FLAGS = {
    TNMP: "Utility-confirmed annual load-factor assignment, non-IDR/non-4CP class, power factor at least 95% under the tariff, no power-factor adjustment, competitive meter or generator service.",
    HOUSTON: "Ordinary non-IDR billing including applicable historical HL&P transition and restoration rider territories, no municipal account credit or competitive meter.",
    CENTRAL: "Legacy Central, utility-confirmed phase and ordinary noninterruptible TC-3 commercial demand assignment below 12,500 kVA. Applicable restoration territories, no historical 700 kW or 4CP assignment, transferred McAllen/Mission meter, power-factor charge or special facilities.",
}


def month_end(first):
    return first.replace(day=monthrange(first.year, first.month)[1])


def previous_month(first):
    return (first - timedelta(days=1)).replace(day=1).isoformat()


def is_number(value, low, high, *, inclusive=False):
    return (
        type(value) in (int, float)
        and np.isfinite(value)
        and low <= value
        and (value <= high if inclusive else value < high)
    )


class BusinessPlans:
    """The signed REP contract is common. Each territory retains its own delivery rules."""

    def __init__(self, utility, offers, exclusions):
        self.utility = utility
        self.offers = offers
        self.EXCLUSIONS = exclusions
        self.apparent = utility == HOUSTON
        self.unit = "kVA" if self.apparent else "kW"

    def supports(self, plan):
        return isinstance(plan, str) and plan in self.offers

    def delivery_invoice(self, last):
        if self.utility == TNMP:
            from .tnmp_tx_delivery import delivery_bill_date

            return delivery_bill_date(last)
        return last

    def delivery(self, first, last, factor):
        invoice = self.delivery_invoice(last)
        if self.utility == TNMP:
            from .tnmp_tx_demand import demand_rates

            return demand_rates(first, last, bill_date=invoice, annual_load_factor=factor)
        if self.apparent:
            from .centerpoint_tx_demand import demand_rates

            return demand_rates(first, last, bill_date=invoice)
        from .aep_tx_demand import demand_rates

        return demand_rates(first, last, bill_date=invoice, billing_month=first)

    @lru_cache(maxsize=8)
    def months(self, plan):
        offer = self.offers[plan]
        first = iso_date(offer["label_date"], "Ambit EFL").replace(day=1)
        # Catalog shows the May 2025 signing cohort. Different offer editions require verification.
        last_signed = fixed_term_end(iso_date(offer["label_date"], "signed term"), offer)
        cycles = []
        while first <= min(REVIEWED, last_signed):
            last = month_end(first)
            if first.isoformat() >= offer["label_date"] and last <= min(REVIEWED, last_signed):
                try:
                    self.delivery(first, last, 0.4)
                except ValueError:
                    pass
                else:
                    cycles.append((first, last))
            first = last + timedelta(days=1)
        return tuple(cycles)

    def fields(self):
        flags = {**FLAGS, "territory_confirmed": REGION_FLAGS[self.utility]}
        fields = [dict(name=k, type="boolean", label=v) for k, v in flags.items()]
        fields += [
            dict(name="meter_cycle", label="Documented delivery cycle", choices=[CALENDAR[self.utility]]),
            dict(name="enrollment_peak_kw", label="Recorded 12-month peak at Ambit enrollment (kW)"),
            dict(name="contract_start", label="Documented fixed-term service start"),
            dict(name="contract_end", label="Documented fixed-term service end"),
            dict(
                name="account_source",
                label="Record of meter assignment, contract edition, dates and rider eligibility",
            ),
            dict(
                name="prior_ncp",
                type="number_array",
                label=f"Eleven preceding monthly peak readings in {self.unit}, oldest first",
            ),
            dict(name="history_through_month", label="Last month of the initial demand history (YYYY-MM-01)"),
            dict(name="history_source", label="Utility's dated demand history and ongoing class assignment"),
            dict(name="tax_treatment", label="Recurring pretax charges", choices=["pretax_subtotal"]),
        ]
        if self.apparent:
            fields += [
                dict(
                    name="kva_method",
                    label="Source of the monthly 15-minute kVA maximum",
                    choices=["constant_interval_pf", "metered_cycle_peaks"],
                ),
                dict(
                    name="monthly_meter_peaks",
                    label='Meter-recorded maximum kW and kVA by service month, e.g. {"2025-10":{"kw":24,"kva":27}}',
                ),
                dict(
                    name="meter_peak_source",
                    label="Dated meter records for these same grid-only service intervals",
                ),
                dict(
                    name="interval_power_factor",
                    label="Meter-confirmed constant true power factor across the modeled 15-minute intervals",
                ),
                dict(
                    name="power_factor_source",
                    label="Meter records supporting the constant kW/kVA ratio for the study",
                ),
            ]
        if self.utility == TNMP:
            fields += [
                dict(
                    name="annual_load_factors",
                    label='Utility-assigned load factor by billing year, as fractions (e.g. {"2025":0.40})',
                ),
                dict(
                    name="load_factor_source", label="TNMP annual classification record for each billing year"
                ),
            ]
        return fields

    def catalog(self):
        plans = []
        for plan, offer in self.offers.items():
            cycles = self.months(plan)
            threshold = 5 if self.utility == TNMP else 10
            plans.append(
                dict(
                    id=plan,
                    label=f"{offer['product']} · secondary >{threshold} {self.unit}",
                    customer_class="commercial",
                    status="supported" if cycles else "unsupported",
                    billing_supported=bool(cycles),
                    dispatch_supported=bool(cycles),
                    retail_supplier=offer["supplier"],
                    supply_arrangements=[offer["supplier"]],
                    account_fields=self.fields(),
                    coverage=coverage_windows(cycles),
                    interval_minutes=[15],
                    voltage="secondary",
                    representative_peak_kw=24,
                    equipment_modes=["grid_only"] if cycles else [],
                    solar_modes=[],
                    eligibility=f"Assigned {LABELS[self.utility]} demand class above {threshold} {self.unit} and signed Ambit small-business contract. Modeled peaks below 50 kW.",
                    limitations=[
                        "Grid-only recurring pretax charges. Use complete, verified meter cycles within the May 2025 contract cohort and document the demand history."
                    ],
                    sources=[offer["source"], offer["terms"], *self.delivery(*cycles[-1], 0.4).sources]
                    if cycles
                    else [offer["source"]],
                )
            )
        return plans

    def defaults(self, plan):
        cycles = self.months(plan)
        if not cycles:
            raise ValueError("No verified complete demand-billed cycle for this signed offer.")
        first, last = next((c for c in cycles if c[0] == date(2025, 10, 1)), cycles[0])
        account = dict(
            tariff=plan,
            supply=self.offers[plan]["supplier"],
            voltage="secondary",
            phase="three",
            voltage_v=480,
            meter_count=1,
            export_mode="none",
            opening_credit_kwh=0,
            opening_credit_usd=0,
            rate_evidence_mode="verified",
            tax_treatment="pretax_subtotal",
            meter_cycle=CALENDAR[self.utility],
            billing_month=first.isoformat(),
            bill_date=self.delivery_invoice(last).isoformat(),
            cycle_kind="regular",
            cycle_source="",
            account_source="",
            history_source="",
            contract_start="",
            contract_end="",
            prior_ncp=[],
            history_through_month="",
            enrollment_peak_kw=None,
            territory_confirmed=False,
            **dict.fromkeys(FLAGS, False),
        )
        if self.apparent:
            account.update(
                kva_method="constant_interval_pf",
                monthly_meter_peaks={},
                meter_peak_source="",
                interval_power_factor=None,
                power_factor_source="",
            )
        if self.utility == TNMP:
            account.update(annual_load_factors={}, load_factor_source="")
        return account

    def hypothetical_defaults(self, plan, *, day=None, end_day=None):
        a = self.defaults(plan)
        first = iso_date(day or a["billing_month"], "service start").replace(day=1)
        end = iso_date(end_day, "service end") if end_day else month_end(first)
        offer = self.offers[plan]
        start = iso_date(offer["label_date"], "signed example offer")
        a.update(
            hypothetical_account=True,
            territory_confirmed=True,
            enrollment_peak_kw=32,
            contract_start=start.isoformat(),
            contract_end=fixed_term_end(start, offer).isoformat(),
            billing_month=first.isoformat(),
            bill_date=self.delivery_invoice(month_end(first)).isoformat(),
            prior_ncp=[30.0] * 11,
            history_through_month=previous_month(first),
            cycle_source="Hypothetical original scheduled month-end cycle and invoice.",
            account_source=f"Hypothetical documented {LABELS[self.utility]} delivery assignment and signed, unadjusted Ambit EFL.",
            history_source=f"Hypothetical established utility NCP meter with eleven monthly {self.unit} peaks.",
            **dict.fromkeys(FLAGS, True),
        )
        if self.apparent:
            a.update(
                interval_power_factor=0.96,
                power_factor_source="Hypothetical meter-confirmed constant true power factor for every grid-only interval.",
            )
        if self.utility == TNMP:
            a.update(
                annual_load_factors={str(y): 0.40 for y in range(first.year, end.year + 1)},
                load_factor_source="Hypothetical TNMP load-factor assignments for the billing years in this study.",
            )
        return a

    def factor(self, account, first):
        if self.utility != TNMP:
            return None
        rows = account.get("annual_load_factors")
        factor = rows.get(str(first.year)) if isinstance(rows, dict) else None
        if (
            not is_number(factor, 0, 1, inclusive=True)
            or factor == 0
            or not has_reference(account, "load_factor_source")
        ):
            raise ValueError(
                "Document TNMP's load-factor assignment for this billing year as a positive fraction at most one."
            )
        return factor

    def validate_account(self, account, index, equipment=None):
        a = account
        plan = a["tariff"]
        offer = self.offers[plan]
        required = dict(
            supply=offer["supplier"],
            voltage="secondary",
            meter_count=1,
            meter_cycle=CALENDAR[self.utility],
            export_mode="none",
            tax_treatment="pretax_subtotal",
            rate_evidence_mode="verified",
            opening_credit_kwh=0,
            opening_credit_usd=0,
        )
        if (
            any(a.get(k) != v or isinstance(a.get(k), bool) for k, v in required.items())
            or any(a.get(k) is not True for k in (*FLAGS, "territory_confirmed"))
            or not all(has_reference(a, k) for k in ("account_source", "cycle_source", "history_source"))
            or (a.get("phase"), a.get("voltage_v")) not in (("single", 240), ("three", 480))
            or a.get("provisional_assumptions_accepted", False) is not False
            or not is_number(a.get("enrollment_peak_kw"), 0, 50)
        ):
            raise ValueError(
                "Confirm demand service, dated meter records, ordinary riders and a signed Ambit small-business contract below 50 kW."
            )
        if self.apparent:
            method = a.get("kva_method")
            if method == "constant_interval_pf":
                if (
                    not is_number(a.get("interval_power_factor"), 0, 1, inclusive=True)
                    or a["interval_power_factor"] == 0
                    or not has_reference(a, "power_factor_source")
                ):
                    raise ValueError(
                        "Document the constant true interval power factor for the CenterPoint kVA demand bill."
                    )
            elif method == "metered_cycle_peaks":
                if not isinstance(a.get("monthly_meter_peaks"), dict) or not has_reference(
                    a, "meter_peak_source"
                ):
                    raise ValueError(
                        "Provide dated CenterPoint kW and kVA meter records for the grid-only service cycle."
                    )
            else:
                raise ValueError("Select the source of the CenterPoint monthly kVA demand.")
        first, last, bill = calendar_cycle(a, index, LABELS[self.utility])
        if not self.delivery_invoice(last) <= bill <= min(REVIEWED, last + timedelta(days=31)):
            raise ValueError("Verify the separate Ambit bill date following the scheduled delivery invoice.")
        signed = iso_date(a.get("contract_start"), "signed service start")
        expires = iso_date(a.get("contract_end"), "signed service end")
        if (
            not offer["label_date"] <= signed.isoformat() <= first.isoformat()
            or not last <= expires <= fixed_term_end(signed, offer)
            or (first, last) not in self.months(plan)
        ):
            raise ValueError("Cycle falls outside the verified delivery and signed Ambit term coverage.")
        self.factor(a, first)
        eq = equipment or {}
        if (
            eq.get("pv")
            or eq.get("battery")
            or eq.get("pv_dc_kw", 0)
            or eq.get("pv_ac_kw", 0)
            or eq.get("battery_kw", 0)
        ):
            raise ValueError("These demand-billed Ambit contracts support grid-only equipment.")

    def validate_native_load(self, account, load):
        v = np.asarray(load, dtype=float)
        if not v.size or not np.isfinite(v).all() or np.min(v) < 0 or np.max(v) >= 50:
            raise ValueError(
                "Ambit commercial studies require finite nonnegative 15-minute native load below 50 kW."
            )

    def validate_dispatch_inputs(self, account, native_load, *, export_enabled, grid_charging):
        if export_enabled or grid_charging:
            raise ValueError("Ambit demand service is grid-only.")
        self.validate_native_load(account, native_load)

    def history(self, account, index, state):
        row = account if state in (None, {}) else state
        if row is not account and (
            not isinstance(row, dict)
            or set(row) != {"tariff", "prior_ncp", "history_through_month"}
            or row["tariff"] != account["tariff"]
        ):
            raise ValueError("Keep the same Ambit contract and its consecutive demand history.")
        peaks = row.get("prior_ncp")
        limit = 700 if self.apparent else 50
        if (
            row.get("history_through_month") != previous_month(index[0].date())
            or not isinstance(peaks, list)
            or len(peaks) != 11
            or any(not is_number(v, 0, limit) for v in peaks)
        ):
            raise ValueError(
                f"Supply eleven consecutive preceding utility NCPs in {self.unit}, ending immediately before this month."
            )
        return peaks

    def validate_state(self, account, index, state=None, equipment=None):
        self.history(account, index, state)

    def meter_demand(self, account, index, readings, state=None):
        history = self.history(account, index, state)
        peak_kw = Decimal(str(max(readings)))
        ncp = peak_kw
        if self.apparent and account["kva_method"] == "metered_cycle_peaks":
            row = account["monthly_meter_peaks"].get(index[0].strftime("%Y-%m"))
            if (
                not isinstance(row, dict)
                or not is_number(row.get("kw"), 0, 50)
                or abs(float(peak_kw) - row["kw"]) > 1e-7
                or not is_number(row.get("kva"), row["kw"], 700)
            ):
                raise ValueError(
                    "Match this month's recorded peak kW to the native intervals and provide its measured maximum kVA below 700."
                )
            ncp = Decimal(str(row["kva"]))
        elif self.apparent:
            ncp = peak_kw / Decimal(str(account["interval_power_factor"]))
        if max(ncp, max(history)) <= (5 if self.utility == TNMP else 10):
            raise ValueError(
                "Twelve consecutive peaks fall outside the modeled greater-demand assignment. Verify reclassification."
            )
        if self.apparent and ncp >= 700:
            raise ValueError(
                "CenterPoint non-4CP studies require historical and modeled demand below 700 kVA."
            )
        next_state = dict(
            tariff=account["tariff"],
            prior_ncp=history[1:] + [float(ncp)],
            history_through_month=index[0].date().isoformat(),
        )
        return peak_kw, ncp, next_state

    def charge_lines(self, index, imports, exports, account, *, math, state=None):
        # Grid-only EFL fee and metered demand depend on a known interval profile.
        if math.convex and (not imports.is_constant() or not exports.is_constant()):
            raise ValueError("The signed Ambit demand contract requires fixed grid-only meter readings.")
        readings = imports.value if math.convex else imports
        self.validate_native_load(account, readings)
        if np.any(np.abs(exports.value if math.convex else exports) > 1e-5):
            raise ValueError("The signed Ambit demand contract supports zero export only.")
        first, last, bill = calendar_cycle(account, index, LABELS[self.utility])
        history = self.history(account, index, state)
        factor = self.factor(account, first)
        d = self.delivery(first, last, factor)
        offer = self.offers[account["tariff"]]
        energy = sum(Decimal(str(p)) for p in readings) * Decimal(".25")
        peak_kw, ncp, next_state = self.meter_demand(account, index, readings, state)
        billed = ncp
        if self.utility == TNMP:
            from .tnmp_tx_demand import billed_demand

            billed = billed_demand(ncp, history, factor, math)
        elif self.utility == CENTRAL:
            billed = max(ncp, Decimal(".8") * Decimal(str(max(history))))
        prefix = {TNMP: "tnmp_", HOUSTON: "centerpoint_", CENTRAL: "aep_central_"}[self.utility]
        lines = dict(
            rep_energy=energy * Decimal(offer["per_kwh"]),
            rep_base_charge=Decimal(offer["monthly"]),
            rep_low_usage_fee=Decimal(offer["usage_fee_usd"])
            if energy < offer["usage_fee_below_kwh"]
            else Decimal(0),
        )
        lines.update({prefix + k: v for k, v in d.monthly.items()})
        lines.update({prefix + k: energy * v for k, v in d.per_kwh.items()})
        actual_rates = d.per_ncp_kva if self.apparent else d.per_ncp_kw
        lines.update({prefix + k: ncp * v for k, v in actual_rates.items()})
        if not self.apparent:
            lines.update({prefix + k: billed * v for k, v in d.per_billing_kw.items()})
        if self.utility == CENTRAL:
            base = sum(d.monthly.values()) + lines[prefix + "distribution_system_charge"]
            lines[prefix + "income_tax_refund"] = base * d.income_tax_refund_fraction
        if math.convex:
            lines = {k: float(v) for k, v in lines.items()}
        metrics = dict(
            delivery_schedule=offer["schedule"],
            scheduled_read=last.isoformat(),
            delivery_bill_date=self.delivery_invoice(last).isoformat(),
            bill_date=bill.isoformat(),
            retail_supplier=offer["supplier"],
            efl_date=offer["label_date"],
            efl_sha256=offer["sha256"],
            contract_start=account["contract_start"],
            contract_end=account["contract_end"],
            meter_cycle=account["meter_cycle"],
            measured_peak_kw=float(peak_kw),
            measured_ncp=float(ncp),
            prior_ncp_max=max(history),
            demand_unit=self.unit,
            billed_demand=float(billed),
            rep_usd_per_kwh=float(offer["per_kwh"]),
        )
        if self.apparent:
            metrics["kva_method"] = account["kva_method"]
            if account["kva_method"] == "metered_cycle_peaks":
                metrics["meter_peak_source"] = account["meter_peak_source"]
            else:
                metrics["interval_power_factor"] = account["interval_power_factor"]
        if factor is not None:
            metrics["annual_load_factor"] = factor
        return dict(
            lines=lines,
            next_state=next_state,
            metrics=metrics,
            is_complete_bill=False,
            excluded_components=list(self.EXCLUSIONS),
            rate_evidence_status="verified",
            assumption_model=None,
            rate_assumptions=[],
            rate_sources=[offer["source"], offer["terms"], *d.sources],
            warnings=[
                "Recurring pretax subtotal for the documented grid-only demand class and signed Ambit contract."
            ],
        )
