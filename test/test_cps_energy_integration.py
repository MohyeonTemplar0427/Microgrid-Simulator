"""Exercise CPS plans through the production form, worker and historical driver."""
from copy import deepcopy
from io import BytesIO
import json
from zipfile import ZipFile

import pandas as pd
import pytest

from src.billing.regional import adapter, cycle_account
from src.billing.regional_counterfactual import grid_only_counterfactual
from src.dispatch.regional import optimize_cycle
from src.local_web.regional_study import prepare
from test_local_web import service, wait_for_study
from test_regional_study import browser_request
from tools.run_regional_validation import case_request, expected_scenarios, selected_cases


UTILITY = "cps_energy"


def example(kind, start="2026-10-01", end="2026-10-31"):
    return case_request(UTILITY, kind, "custom", start_date=start, end_date=end)


def test_catalog_scopes_and_form_roundtrip():
    module = adapter(UTILITY)
    assert selected_cases([UTILITY]) == [(UTILITY, "residential", "RE"), (UTILITY, "commercial", "PL")]
    assert expected_scenarios(UTILITY, "RE") == ("grid_only", "pv_only", "pv_battery")
    assert expected_scenarios(UTILITY, "PL") == ("grid_only",)
    for kind, plan in (("residential", "RE"), ("commercial", "PL")):
        assert module.defaults(plan)["class_confirmed"] is False
        request = example(kind)
        roundtrip = browser_request(request)
        assert roundtrip["account"] == request["account"]
        assert roundtrip["billing_cycles"] == request["billing_cycles"]
        region = roundtrip["regional_account"]
        assert (region["distribution_utility"], region["retail_supplier"], region["grid_operator"],
                region["state_jurisdiction"], region["wholesale_pricing_location"]) == (
                    UTILITY, "CPS Energy", "ERCOT", "TX", None)
        prepare(roundtrip)


def test_supplier_node_and_cycle_overrides_cannot_replace_cps_terms():
    req = example("commercial")
    for key, value, reason in (("retail_supplier", "NEC Co-op Energy", "supplier"),
                               ("wholesale_pricing_location", {"node": "HB_SOUTH"}, "settlement point")):
        invalid = deepcopy(req)
        invalid["regional_account"][key] = value
        with pytest.raises(ValueError, match=reason):
            prepare(invalid)
    req["billing_cycles"][0]["account_overrides"]["tariff"] = "RE"
    with pytest.raises(ValueError, match="overrides"):
        prepare(req)


def test_residential_reference_drops_only_der_permissions():
    r = example("residential")
    a = r["account"]
    baseline = grid_only_counterfactual(UTILITY, a)
    assert baseline["applied"]
    assert baseline["account"]["supply"] == a["supply"] == "CPS Energy"
    for field in ("der_ordinary_service_confirmed", "battery_interconnection_confirmed"):
        assert a[field] is True
        assert baseline["account"][field] is False
    assert baseline["account"]["der_activation_date"] == baseline["account"]["der_eligibility_source"] == ""


def test_following_month_invoice_retains_factor_month_and_dates_are_ordered():
    r = example("commercial", "2026-09-01", "2026-10-31")
    r["billing_cycles"][0]["bill_date"] = "2026-10-02"
    _, _, cycles, _ = prepare(browser_request(r))
    assert cycles[0][2]["billing_month"] == "2026-09-01"
    r["billing_cycles"][0]["bill_date"] = r["billing_cycles"][1]["bill_date"]
    with pytest.raises(ValueError, match="successive"):
        prepare(r)


def test_direct_dispatch_uses_actual_equipment():
    r = example("residential")
    grid, load, cycles, equipment = prepare(r)
    _, block, cycle = cycles[0]
    account = cycle_account(r["account"], cycle)
    actual = pd.DataFrame({"timestamp": grid.index[block], "native_load_kw": load[block], "pv_available_kw": 1.0})
    with pytest.raises(ValueError, match="ratings"):
        optimize_cycle(actual, UTILITY, account)
    with pytest.raises(ValueError, match="exceeds"):
        optimize_cycle(actual, UTILITY, account, equipment={**equipment, "pv_ac_kw": .5})
    with pytest.raises(ValueError):
        optimize_cycle(actual, UTILITY, account, equipment=equipment, export_enabled=True)
    commercial = example("commercial")
    with pytest.raises(ValueError):
        optimize_cycle(actual, UTILITY, cycle_account(commercial["account"], commercial["billing_cycles"][0]),
                       equipment={"pv": False, "pv_ac_kw": 1.0, "pv_dc_kw": 1.0})


def test_exact_native_data_and_storage_contract():
    r = example("residential")
    lines = r["load"]["csv"].splitlines()
    r["load"]["csv"] = "\n".join(lines[:6] + lines[7:])
    with pytest.raises(ValueError):
        prepare(r)
    r["load"]["csv"] = "\n".join(lines[:6] + lines[5:])
    with pytest.raises(ValueError):
        prepare(r)
    r["load"]["csv"] = "\n".join(lines)
    r["operating_contract"]["grid_charging_confirmed"] = True
    with pytest.raises(ValueError, match="grid charging"):
        prepare(r)


def test_queued_pl_restores_summer_and_saved_outputs(service):
    _, call, headers = service
    request = browser_request(example("commercial", "2026-09-01", "2026-10-31"))
    job = call("/api/v1/regional/studies", request, headers)
    study = wait_for_study(call, job["id"])
    assert study["status"] == "completed", study.get("error")
    path = "/api/studies/" + job["id"]
    result = study["result"]
    assert set(result["billing"]) == {"grid_only"}
    september, october = result["billing"]["grid_only"]
    assert september["next_state"]["summer_peaks_kw"] == october["next_state"]["summer_peaks_kw"]
    assert september["next_state"]["last_billing_month"] != october["next_state"]["last_billing_month"]
    assert all(not bill["is_complete_bill"] and bill["export_kwh"] == 0 for bill in (september, october))
    with ZipFile(BytesIO(call(path + "/tables.zip"))) as z:
        assert json.loads(z.read("result-manifest.json")) == result
        for table in result["tables"]:
            name = table["id"] + ".csv"
            assert z.read(name) == call(path + "/tables/" + name)
    call(path + "/save", {"name": "San Antonio PL autumn demand"}, headers)
    assert call(path)["saved"] and browser_request(call(path + "/request.json")) == request
