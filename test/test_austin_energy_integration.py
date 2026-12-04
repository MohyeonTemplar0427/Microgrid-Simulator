"""Austin municipal tariff coverage through the normal regional study entry points."""
from copy import deepcopy
from io import BytesIO
import json
from zipfile import ZipFile

import pandas as pd
import pytest

from src.billing.regional import cycle_account
from src.billing.regional_counterfactual import grid_only_counterfactual
from src.dispatch.regional import optimize_cycle
from src.local_web.regional_study import prepare
from test_local_web import service, wait_for_study
from test_regional_study import browser_request
from tools.run_regional_validation import case_request, expected_scenarios, selected_cases


UTILITY = "austin_energy"


def example(kind, start="2026-10-01", end="2026-10-31", plan=None):
    return case_request(UTILITY, kind, "custom", start_date=start, end_date=end, plan=plan)


def test_form_preserves_municipal_account_and_eligibility():
    assert selected_cases([UTILITY]) == [(UTILITY, "residential", "RES"), (UTILITY, "commercial", "SV1"),
                                        (UTILITY, "commercial", "SV2")]
    for kind, code in (("residential", "RES"), ("commercial", "SV1"), ("commercial", "SV2")):
        request = example(kind, plan=code)
        restored = browser_request(request)
        assert restored["account"] == request["account"]
        assert restored["billing_cycles"] == request["billing_cycles"]
        region = restored["regional_account"]
        assert (region["distribution_utility"], region["retail_supplier"], region["grid_operator"],
                region["state_jurisdiction"], region["wholesale_pricing_location"]) == (
                    UTILITY, "Austin Energy", "ERCOT", "TX", None)
        assert expected_scenarios(UTILITY, code) == ("grid_only",)
        assert restored["battery"] is None and restored["pv_capacity_kw"] == 0
        prepare(restored)


def test_bill_rendered_date_and_account_overrides():
    request = example("residential", "2026-09-01", "2026-10-31")
    request["billing_cycles"][0]["bill_date"] = "2026-10-02"
    _, _, cycles, _ = prepare(browser_request(request))
    assert cycles[0][2]["billing_month"] == "2026-09-01"
    assert cycles[0][2]["bill_date"] == "2026-10-02"
    request["billing_cycles"][0]["bill_date"] = "2026-10-31"
    with pytest.raises(ValueError, match="successive"):
        prepare(request)
    request["billing_cycles"][0]["bill_date"] = "2026-09-30"
    request["billing_cycles"][0]["account_overrides"] = {"voltage": "primary"}
    with pytest.raises(ValueError, match="overrides"):
        prepare(request)


def test_documented_sv1_read_cycle_in_form():
    request = example("commercial", "2025-01-01", "2025-01-31")
    request.update(start_date="2024-12-12", end_date="2025-01-11")
    request["load"].update(mode="synthetic", csv=None, native_basis_confirmed=False,
                           archetype="office", power_kw=6)
    request["account"]["off_calendar_reads_confirmed"] = True
    request["billing_cycles"][0].update(start_date=request["start_date"], end_date=request["end_date"],
        bill_date="2025-01-16", kind="regular", source="Documented regular SV1 read dates and one full customer charge.")
    restored = browser_request(request)
    grid, _, cycles, _ = prepare(restored)
    assert len(grid.index) == 31 * 96
    assert cycles[0][2]["bill_date"] == "2025-01-16"
    restored["billing_cycles"][0]["kind"] = "hypothetical_calendar"
    with pytest.raises(ValueError, match="read dates"):
        prepare(restored)
    restored["billing_cycles"][0]["kind"] = "regular"
    restored["account"]["off_calendar_reads_confirmed"] = False
    with pytest.raises(ValueError):
        prepare(restored)


def test_declared_ordinary_meter_cannot_hide_pv_or_retail_supplier():
    request = example("commercial")
    for key, value, reason in (("retail_supplier", "NEC Co-op Energy", "supplier"),
                               ("wholesale_pricing_location", {"node": "HB_SOUTH"}, "settlement point")):
        invalid = deepcopy(request)
        invalid["regional_account"][key] = value
        with pytest.raises(ValueError, match=reason):
            prepare(invalid)
    with pytest.raises(ValueError, match="grid-only"):
        grid_only_counterfactual(UTILITY, {**request["account"], "export_mode": "net_metering"})
    grid, load, cycles, equipment = prepare(request)
    _, block, cycle = cycles[0]
    inputs = pd.DataFrame({"timestamp": grid.index[block], "native_load_kw": load[block], "pv_available_kw": 1.0})
    with pytest.raises(ValueError):
        optimize_cycle(inputs, UTILITY, cycle_account(request["account"], cycle), equipment=equipment)


@pytest.mark.parametrize("plan,customers", [("SV1", [38.23, 40.14]), ("SV2", [60.08, 63.08])])
def test_worker_preserves_tariff_change_and_saved_tables(service, plan, customers):
    _, call, headers = service
    request = browser_request(example("commercial", "2026-09-01", "2026-10-31", plan=plan))
    job = call("/api/v1/regional/studies", request, headers)
    study = wait_for_study(call, job["id"])
    assert study["status"] == "completed", study.get("error")
    path = "/api/studies/" + job["id"]
    result = study["result"]
    assert set(result["billing"]) == {"grid_only"}
    assert result["ac_validation"]["status"] == "completed"
    replay, = result["ac_validation"]["scenarios"]
    assert replay["checked_intervals"] == replay["passed_intervals"] == 61 * 96
    september, october = result["billing"]["grid_only"]
    assert sorted(bill["lines"]["customer"] for bill in (september, october)) == customers
    assert all(bill["export_kwh"] == 0 and bill["rate_sources"] for bill in (september, october))
    if plan == "SV2":
        assert all(b["metrics"]["billed_demand_kw"] > 10 and b["lines"]["demand"] > 0
                   and b["metrics"]["peak_power_factor"] == .95 for b in (september, october))
    with ZipFile(BytesIO(call(path + "/tables.zip"))) as zipped:
        assert json.loads(zipped.read("result-manifest.json")) == result
        for table in result["tables"]:
            name = table["id"] + ".csv"
            assert zipped.read(name) == call(path + "/tables/" + name)
    call(path + "/save", {"name": f"Austin {plan} tariff change"}, headers)
    assert call(path)["saved"]
    assert browser_request(call(path + "/request.json")) == request
