"""CoServ rate selection, eligibility and artifacts through the regional form and worker."""
from copy import deepcopy
from io import BytesIO
import json
from zipfile import ZipFile

import pytest

from src.billing.regional_counterfactual import grid_only_counterfactual
from src.local_web.regional_study import prepare
from test_local_web import service, wait_for_study
from test_regional_study import browser_request
from tools.run_regional_validation import case_request, expected_scenarios, selected_cases


UTILITY = "coserv_texas"


def example(kind):
    return case_request(UTILITY, kind, "custom", start_date="2026-09-01", end_date="2026-11-30")


def test_restored_form_preserves_coserv_class_and_grid_only_service():
    assert selected_cases([UTILITY]) == [(UTILITY, "residential", "RES"), (UTILITY, "commercial", "COM")]
    for kind, plan in (("residential", "RES"), ("commercial", "COM")):
        original = example(kind)
        restored = browser_request(original)
        assert restored["account"] == original["account"]
        assert restored["billing_cycles"] == original["billing_cycles"]
        assert restored["account"]["tariff"] == plan
        region = restored["regional_account"]
        assert (region["distribution_utility"], region["retail_supplier"], region["grid_operator"],
                region["state_jurisdiction"], region["wholesale_pricing_location"]) == (
                    UTILITY, "CoServ Electric", "ERCOT", "TX", None)
        assert expected_scenarios(UTILITY, plan) == ("grid_only",)
        assert restored["battery"] is None and restored["pv_capacity_kw"] == 0
        prepare(restored)


def test_commercial_preflight_rejects_threshold_and_substituted_accounts():
    request = example("commercial")
    request["load"].update(mode="constant", power_kw=35., archetype="office", csv=None, native_basis_confirmed=False)
    with pytest.raises(ValueError, match="35"):
        prepare(request)
    request["load"]["power_kw"] = 34.999
    prepare(request)
    for key, value, message in (("retail_supplier", "Pedernales Electric Cooperative", "supplier"),
                                ("wholesale_pricing_location", {"node": "HB_NORTH"}, "settlement point")):
        invalid = deepcopy(request)
        invalid["regional_account"][key] = value
        with pytest.raises(ValueError, match=message):
            prepare(invalid)
    request["billing_cycles"][0]["account_overrides"] = {"tax_treatment": "exempt"}
    with pytest.raises(ValueError, match="overrides"):
        prepare(request)
    with pytest.raises(ValueError, match="grid-only"):
        grid_only_counterfactual(UTILITY, {**request["account"], "export_mode": "net_metering"})


def test_queued_coserv_rates_dst_and_saved_tables(service):
    _, call, headers = service
    original = example("commercial")
    original["account"].update(phase="three", voltage_v=480)
    original["electrical_service"].update(phase="three", nominal_voltage_v=480)
    request = browser_request(original)
    job = call("/api/v1/regional/studies", request, headers)
    path = "/api/studies/" + job["id"]
    study = wait_for_study(call, job["id"])
    assert study["status"] == "completed", study.get("error")
    result = study["result"]
    assert set(result["billing"]) == {"grid_only"}
    september, october, november = result["billing"]["grid_only"]
    for bill, factor in ((september, -.010), (october, -.013), (november, -.013)):
        lines = bill["unrounded_lines"]
        assert lines["pcrf"] == pytest.approx(bill["import_kwh"] * factor)
        assert lines["scrf"] == pytest.approx(bill["import_kwh"] * .0045)
        assert lines["customer_charge"] == 30
        assert bill["export_kwh"] == 0 and bill["rate_sources"]
        assert bill["is_complete_bill"] is False
    replay, = result["ac_validation"]["scenarios"]
    assert replay["checked_intervals"] == replay["passed_intervals"] == 91 * 96 + 4
    with ZipFile(BytesIO(call(path + "/tables.zip"))) as archive:
        assert json.loads(archive.read("result-manifest.json")) == result
        for table in result["tables"]:
            name = table["id"] + ".csv"
            assert archive.read(name) == call(path + "/tables/" + name)
    call(path + "/save", {"name": "CoServ Commercial recovery factors"}, headers)
    assert call(path)["saved"] and browser_request(call(path + "/request.json")) == request
