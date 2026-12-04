"""PEC grid-only billing through the form, worker and historical driver."""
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


UTILITY = "pedernales_electric_texas"


def example(kind, start="2026-02-01", end="2026-03-31", *, plan=None):
    return case_request(UTILITY, kind, "custom", start_date=start, end_date=end, plan=plan)


def test_pec_form_and_catalog_preserve_account_facts():
    assert selected_cases([UTILITY]) == [
        (UTILITY, "residential", "RFR"), (UTILITY, "commercial", "SP1"), (UTILITY, "commercial", "SP3")]
    for kind, code in (("residential", "RFR"), ("commercial", "SP1"), ("commercial", "SP3")):
        request = example(kind, plan=code)
        restored = browser_request(request)
        assert restored["account"] == request["account"]
        assert restored["billing_cycles"] == request["billing_cycles"]
        region = restored["regional_account"]
        assert (region["distribution_utility"], region["retail_supplier"], region["grid_operator"],
                region["state_jurisdiction"], region["wholesale_pricing_location"]) == (
                    UTILITY, request["account"]["supply"], "ERCOT", "TX", None)
        assert expected_scenarios(UTILITY, code) == ("grid_only",)
        assert restored["battery"] is None and restored["pv_capacity_kw"] == 0
        prepare(restored)


def test_reject_changed_account_rates_history_and_der():
    request = example("commercial")
    invalid = deepcopy(request)
    invalid["billing_cycles"][1]["account_overrides"] = {"phase": "three"}
    with pytest.raises(ValueError, match="overrides"):
        prepare(invalid)
    for key, value, reason in (("retail_supplier", "Austin Energy", "supplier"),
                               ("wholesale_pricing_location", {"node": "HB_HUBAVG"}, "settlement point")):
        invalid = deepcopy(request)
        invalid["regional_account"][key] = value
        with pytest.raises(ValueError, match=reason):
            prepare(invalid)
    with pytest.raises(ValueError, match="grid-only"):
        grid_only_counterfactual(UTILITY, {**request["account"], "export_mode": "net_metering"})
    grid, load, cycles, equipment = prepare(request)
    _, block, cycle = cycles[0]
    inputs = pd.DataFrame({"timestamp": grid.index[block], "native_load_kw": load[block], "pv_available_kw": 1.})
    with pytest.raises(ValueError):
        optimize_cycle(inputs, UTILITY, cycle_account(request["account"], cycle), equipment=equipment)


@pytest.mark.parametrize("plan", ["SP1", "SP3"])
def test_queued_small_power_history_and_rate_change(service, plan):
    _, call, headers = service
    request = browser_request(example("commercial", plan=plan))
    job = call("/api/v1/regional/studies", request, headers)
    study = wait_for_study(call, job["id"])
    assert study["status"] == "completed", study.get("error")
    result = study["result"]
    assert set(result["billing"]) == {"grid_only"}
    feb, mar = result["billing"]["grid_only"]
    for bill, month, rate in ((feb, "2026-02", .0619), (mar, "2026-03", .0659)):
        assert bill["next_state"]["through_month"] == month
        assert len(bill["next_state"]["monthly_hourly_peaks_kw"]) == 11
        assert bill["unrounded_lines"]["flat_base_power"] / bill["import_kwh"] == pytest.approx(rate)
        assert bill["export_kwh"] == 0 and bill["rate_sources"]
    assert mar["next_state"]["monthly_hourly_peaks_kw"]["2026-02"] == feb["metrics"]["current_peak_kw"]
    assert feb["lines"]["service_availability"] == (57.50 if plan == "SP3" else 37.50)
    assert result["ac_validation"]["status"] == "completed"
    replay, = result["ac_validation"]["scenarios"]
    assert replay["checked_intervals"] == replay["passed_intervals"] == 59 * 96 - 4
    path = "/api/studies/" + job["id"]
    with ZipFile(BytesIO(call(path + "/tables.zip"))) as zipped:
        assert json.loads(zipped.read("result-manifest.json")) == result
        for table in result["tables"]:
            name = table["id"] + ".csv"
            assert zipped.read(name) == call(path + "/tables/" + name)
    call(path + "/save", {"name": "PEC Small Power March rate change"}, headers)
    assert call(path)["saved"]
    assert browser_request(call(path + "/request.json")) == request


@pytest.mark.parametrize("plan", ["SP1", "SP3"])
def test_small_power_preflight_checks_each_month_with_a_peak_in_its_history(plan):
    request = example("commercial", plan=plan)
    request["account"]["opening_hourly_peaks_kw"]["2026-01"] = 50
    request["account"]["retained_class_sources"] = {"2026-02": "Hypothetical February PEC assignment"}
    with pytest.raises(ValueError, match="2026-03"):
        prepare(request)
    request["account"]["retained_class_sources"]["2026-03"] = "Hypothetical March PEC assignment"
    prepare(request)
