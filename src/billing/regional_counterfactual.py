"""Explicit account transformation for an absent-PV grid-only reference.

This is a study counterfactual, not a utility enrollment change. The reference
keeps the chosen ordinary tariff, supplier, demand history, ratchets and existing
contract obligations. It cannot inherit a PV account's NEM eligibility or credits.
Electrical replay remains free to represent genuinely absent PV and storage.
"""
from copy import deepcopy


MODES = {
    "texas_new_mexico_power": ("export_mode", "none"),
    "coserv_texas": ("export_mode", "none"),
    "pedernales_electric_texas": ("export_mode", "none"),
    "austin_energy": ("export_mode", "none"),
    "cps_energy": ("export_mode", "none"),
    "aep_texas_central": ("export_mode", "none"),
    "centerpoint_houston_texas": ("export_mode", "none"),
    "oncor_texas": ("export_mode", "none"),
    "ugi_electric_pennsylvania": ("export_mode", "none"),
    "kingsport_power_tennessee": ("export_mode", "none"),
    "naperville_illinois": ("export_mode", "none"),
    "rappahannock_electric_cooperative": ("export_mode", "none"),
    "duke_energy_kentucky": ("export_mode", "none"),
    "south_central_power_ohio": ("export_mode", "none"),
    "delaware_electric_cooperative": ("export_mode", "none"),
    "shenandoah_valley_electric_cooperative": ("export_mode", "none"),
    'potomac_edison_west_virginia': ("export_mode", "none"),
    'wheeling_power_west_virginia': ("export_mode", "none"),
    'kentucky_power_kentucky': ("export_mode", "none"),
    'southern_maryland_electric_cooperative': ("export_mode", "none"),
    'northern_virginia_electric_cooperative': ("export_mode", "none"),
    "appalachian_power_west_virginia": ("export_mode", "none"),
    "pepco_district_of_columbia": ("export_mode", "none"),
    "delmarva_delaware": ("export_mode", "none"),
    "mon_power_west_virginia": ("export_mode", "none"),
    "indiana_michigan_power_michigan": ("export_mode", "none"),
    "indiana_michigan_power_indiana": ("export_mode", "none"),
    "appalachian_power_virginia": ("export_mode", "none"),
    "duke_energy_ohio": ("export_mode", "none"),
    "aes_ohio": ("export_mode", "none"),
    "firstenergy_ohio_toledo": ("export_mode", "none"),
    "firstenergy_ohio_illuminating": ("export_mode", "none"),
    "duquesne_light_pennsylvania": ("export_mode", "none"),
    "firstenergy_pa_penn_power": ("export_mode", "none"),
    "firstenergy_pa_penelec": ("export_mode", "none"),
    "firstenergy_pa_met_ed": ("export_mode", "none"),
    "rockland_electric_new_jersey": ("export_mode", "none"),
    "jcpl_new_jersey": ("export_mode", "none"),
    "atlantic_city_electric_new_jersey": ("export_mode", "none"),
    "potomac_edison_maryland": ("export_mode", "none"),
    "delmarva_maryland": ("export_mode", "none"),
    "pepco_maryland": ("export_mode", "none"),
    "bge_maryland": ("export_mode", "none"),
    "ppl_electric_pennsylvania": ("export_mode", "none"),
    "aep_ohio": ("export_mode", "none"),
    "alliant_energy_iowa": ("export_mode", "none"),
    "we_energies_wisconsin": ("export_mode", "none"),
    "duke_energy_indiana": ("export_mode", "none"),
    "xcel_energy_minnesota": ("export_mode", "none"),
    "ameren_missouri": ("export_mode", "none"),
    "dominion_energy_virginia": ("solar_mode", "non_export"),
    "dominion_energy_north_carolina": ("solar_program", "non_export"),
    "pseg": ("export_mode", "none"),
    "firstenergy_pa_west_penn": ("export_mode", "none"),
    "firstenergy_ohio_edison": ("export_mode", "none"),
    "peco": ("export_mode", "none"),
    "dte_electric": ("export_mode", "none"),
    "consumers_energy": ("export_mode", "none"),
    "ameren_illinois": ("export_mode", "none"),
}


def grid_only_counterfactual(utility, account, state=None):
    """Return copied reference account/state and an auditable explanation.

    Call only for an absent-PV, absent-storage reference. Scenario orchestration
    must still validate the resulting account against its actual service dates;
    this helper does not waive tariff, contract or reclassification restrictions.
    Already non-export accounts are copied without changing their account facts.
    """
    if utility not in MODES or not isinstance(account, dict) or state is not None and not isinstance(state, dict):
        raise ValueError("Grid-only reference requires a supported utility and structured account/state.")
    result, inherited = deepcopy(account), deepcopy(state)
    field, ordinary_mode = MODES[utility]
    mode = account.get(field)
    if utility == "texas_new_mexico_power" and mode != ordinary_mode:
        raise ValueError("TNMP studies require zero export.")
    if utility == "coserv_texas" and mode != ordinary_mode:
        raise ValueError("CoServ requires ordinary grid-only service.")
    if utility == "pedernales_electric_texas" and mode != ordinary_mode:
        raise ValueError("PEC studies require the ordinary grid-only flat-rate account.")
    if utility == "austin_energy" and mode != ordinary_mode:
        raise ValueError("Austin Energy studies require a confirmed ordinary grid-only account.")
    if mode not in (ordinary_mode, "net_metering"):
        raise ValueError("Validate the explicit solar enrollment before creating its grid-only reference.")
    changed_account, changed_state = [], []

    def set_account(key, value):
        if key not in result or result[key] != value:
            changed_account.append(key)
        result[key] = value

    def set_state(key, value):
        if inherited is not None and key in inherited:
            if inherited[key] != value:
                changed_state.append(key)
            inherited[key] = value

    applied = mode == "net_metering"
    if utility in ("ugi_electric_pennsylvania", "kingsport_power_tennessee", "naperville_illinois", "oncor_texas", "centerpoint_houston_texas", "aep_texas_central", "texas_new_mexico_power", "cps_energy"):
        applied = bool(result.get("der_ordinary_service_confirmed") or result.get("nms_approved"))
        for key, value in (("der_ordinary_service_confirmed", False), ("der_activation_date", ""),
                           ("der_eligibility_source", ""), ("battery_interconnection_confirmed", False),
                           ("nms_approved", False), ("nms_projected_annual_kwh", None)):
            if key in result:
                set_account(key, value)
        return dict(account=result, state=inherited, applied=applied, changed_account_fields=changed_account,
                    changed_state_fields=[], label="Ordinary grid-only account with the renewable installation removed",
                    warnings=["The baseline retains the documented supply, account classification, taxes and billing history."])
    if utility in ("dte_electric", "consumers_energy", "ameren_illinois", "ameren_missouri", "xcel_energy_minnesota", "we_energies_wisconsin", "duke_energy_indiana", "alliant_energy_iowa"):
        applied = bool(result.get("dg_enrollment_confirmed"))
        set_account("dg_enrollment_confirmed", False)
        set_account("dg_source", "")
        return {"account":result,"state":inherited,"applied":applied,
                "label":"Absent-DER grid-only counterfactual; ordinary full-service tariff retained without DG enrollment",
                "changed_account_fields":changed_account,"changed_state_fields":[],
                "warnings":["Hypothetical ordinary grid-only reference removes PV/storage and DG assertions; no actual account transition or export credits assumed."]}
    if utility.startswith("firstenergy_") or utility in ("duke_energy_kentucky", "delaware_electric_cooperative", "potomac_edison_west_virginia", "wheeling_power_west_virginia", "kentucky_power_kentucky", "southern_maryland_electric_cooperative", "northern_virginia_electric_cooperative", "appalachian_power_west_virginia", "pepco_district_of_columbia", "delmarva_delaware", "mon_power_west_virginia", "indiana_michigan_power_michigan", "indiana_michigan_power_indiana", "appalachian_power_virginia", "duke_energy_ohio", "aes_ohio", "duquesne_light_pennsylvania", "peco", "ppl_electric_pennsylvania", "aep_ohio", "bge_maryland", "pepco_maryland", "delmarva_maryland", "potomac_edison_maryland", "atlantic_city_electric_new_jersey", "jcpl_new_jersey", "rockland_electric_new_jersey"):
        applied = bool(result.get("der_ordinary_service_confirmed"))
        set_account("der_ordinary_service_confirmed", False)
        set_account("der_eligibility_source", "")
        if utility in ("duke_energy_kentucky", "delaware_electric_cooperative", "potomac_edison_west_virginia", "wheeling_power_west_virginia", "kentucky_power_kentucky", "southern_maryland_electric_cooperative", "northern_virginia_electric_cooperative", "appalachian_power_west_virginia", "pepco_district_of_columbia", "delmarva_delaware", "mon_power_west_virginia", "indiana_michigan_power_michigan", "indiana_michigan_power_indiana", "appalachian_power_virginia", "duke_energy_ohio", "aes_ohio", "firstenergy_ohio_toledo", "firstenergy_ohio_illuminating", "duquesne_light_pennsylvania", "firstenergy_pa_met_ed", "firstenergy_pa_penelec", "firstenergy_pa_penn_power"):
            set_account("der_activation_date", "")
        if utility == "rockland_electric_new_jersey":
            set_account("der_activation_date", "")
        if utility == "jcpl_new_jersey":
            set_account("der_activation_date", "")
            set_account("gs_standby_not_applicable_confirmed", False)
            set_account("gs_standby_source", "")
        return {"account":result,"state":inherited,"applied":applied,
                "label":"Ordinary absent-DER grid-only counterfactual; selected default tariff and demand history retained",
                "changed_account_fields":changed_account,"changed_state_fields":[],
                "warnings":["Grid-only removes the hypothetical renewable installation; no export credits, standby service or actual account transition is assumed."]}
    if applied:
        set_account(field, ordinary_mode)
        if utility == "dominion_energy_virginia":
            set_account("nem", None)
            if inherited is not None and "nem" in inherited:
                del inherited["nem"]
                changed_state.append("nem")
        elif utility == "dominion_energy_north_carolina":
            empty = {"on_peak": 0., "off_peak": 0.}
            set_account("opening_credit_kwh", empty)
            set_account("net_metering_confirmed", False)
            set_state("credit_kwh", deepcopy(empty))
        else:
            set_account("opening_credit_kwh", {})
            set_account("net_metering_confirmed", False)
            set_account("net_metering_size_confirmed", False)
            set_account("anniversary_true_up", False)
            set_state("credit_kwh", {})
    return {"account": result, "state": inherited, "applied": applied,
            "label": "Ordinary grid-only counterfactual without PV or NEM credits" if applied else "Grid-only reference with unchanged non-export account",
            "changed_account_fields": changed_account, "changed_state_fields": changed_state,
            "warnings": ["Grid-only is a counterfactual ordinary/non-export account without installed PV or storage. Solar NEM enrollment, opening credits and true-up settlement are excluded; the selected tariff, supplier, existing contract obligations and demand history are retained. This is not an actual utility enrollment change."] if applied else []}
