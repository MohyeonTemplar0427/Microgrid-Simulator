"""Jurisdiction-specific retail adapters behind one cycle/reconciliation contract.

Regional market data and electrical circuits are deliberately absent here.
Existing schema-8 Dominion and other utilities keep their original interfaces.
"""
from copy import deepcopy
from decimal import Decimal, ROUND_HALF_UP
from importlib import import_module

import numpy as np
import pandas as pd

from .regional_math import BillingMath


UTILITIES = {
    "oncor_texas": {"label": "Oncor Electric Delivery · Texas", "state": "TX", "zone": None,
        "module": "oncor_tx", "timezone": "America/Chicago", "grid_operator": "ERCOT",
        "grid_sources": ["https://www.ercot.com/about", "https://www.eia.gov/electricity/data/eia861/"]},
    "centerpoint_houston_texas": {"label": "CenterPoint Energy Houston Electric · Texas", "state": "TX", "zone": None,
        "module": "centerpoint_tx", "timezone": "America/Chicago", "grid_operator": "ERCOT",
        "grid_sources": ["https://www.ercot.com/about", "https://www.eia.gov/electricity/data/eia861/"]},
    "aep_texas_central": {"label": "AEP Texas · Central Division", "state": "TX", "zone": None,
        "module": "aep_tx_central", "timezone": "America/Chicago", "grid_operator": "ERCOT",
        "grid_sources": ["https://www.aeptexas.com/company/about/rates/", "https://www.ercot.com/about"]},
    "texas_new_mexico_power": {"label": "Texas-New Mexico Power · Texas", "state": "TX", "zone": None,
        "module": "tnmp_tx", "timezone": "America/Chicago", "grid_operator": "ERCOT",
        "grid_sources": ["https://tnmp.com/about-us/service-areas", "https://www.ercot.com/about"]},
    "coserv_texas": {"label": "CoServ Electric · North Texas", "state": "TX", "zone": None,
        "module": "coserv_tx", "timezone": "America/Chicago", "grid_operator": "ERCOT",
        "grid_sources": ["https://www.coserv.com/about/tariffs-and-filings/", "https://www.ercot.com/about"]},
    "pedernales_electric_texas": {"label": "Pedernales Electric Cooperative · Texas", "state": "TX", "zone": None,
        "module": "pec_tx", "timezone": "America/Chicago", "grid_operator": "ERCOT",
        "grid_sources": ["https://mypec.com/residential-rates/", "https://www.ercot.com/about"]},
    "austin_energy": {"label": "Austin Energy · Austin", "state": "TX", "zone": None,
        "module": "austin_energy", "timezone": "America/Chicago", "grid_operator": "ERCOT",
        "grid_sources": ["https://austinenergy.com/rates/approved-rates-schedules", "https://www.ercot.com/about"]},
    "cps_energy": {"label": "CPS Energy · San Antonio", "state": "TX", "zone": None,
        "module": "cps_energy", "timezone": "America/Chicago", "grid_operator": "ERCOT",
        "grid_sources": ["https://www.cpsenergy.com/en/about-us/who-we-are/financial-information/fuel-charges.html",
                         "https://www.ercot.com/about"]},
    "ugi_electric_pennsylvania": {"label":"UGI Electric · Pennsylvania", "state":"PA", "zone":"UGI", "module":"ugi_pa",
        "grid_sources":["https://emergencyprocedures.pjm.com/ep/pages/regions.jsf"]},
    "kingsport_power_tennessee": {"label":"Kingsport Power · Tennessee", "state":"TN", "zone":"AEP", "module":"kingsport_tn",
        "grid_sources":["https://ferc.gov/sites/default/files/2023-04/E-3-EL22-34-001.pdf"]},
    "naperville_illinois": {"label":"City of Naperville Electric · Illinois", "state":"IL", "zone":"COMED", "module":"naperville_il",
        "timezone":"America/Chicago", "grid_sources":["https://naperville.legistar.com/View.ashx?GUID=26FC62C8-3676-4BAB-8EF5-02B83F9B774A&ID=14589971&M=F","https://emergencyprocedures.pjm.com/ep/pages/regions.jsf"],
        "transmission_ownership_context":"City distribution and IMEA wholesale supply at ComEd delivery points. A wholesale pricing node requires separate evidence."},
    "cleveland_public_power_ohio": {"label":"Cleveland Public Power · Ohio", "state":"OH", "zone":"ATSI", "module":"cleveland_public_oh",
        "emergency_region":"CPP", "grid_sources":["https://www.pjm.com/-/media/DotCom/committees-groups/subcommittees/las/2024/20241025/20241025-item-03g---first-energy-large-load-request.pdf","https://emergencyprocedures.pjm.com/ep/pages/regions.jsf"]},
    "choptank_electric_cooperative": {"label":"Choptank Electric Cooperative · Maryland", "state":"MD", "zone":None, "module":"choptank_md",
        "grid_sources":["https://www.eia.gov/electricity/data/eia861/","https://www.choptankelectric.coop/sites/default/files/07.01.2022%20Choptank%20Electric%20Supplier%20Coordination%20Tariff.pdf"],
        "transmission_ownership_context":"Delmarva Power & Light meters aggregate system load for supplier reconciliation. Customer billing and wholesale node assignment require separate evidence."},
    "rappahannock_electric_cooperative": {"label":"Rappahannock Electric Cooperative · Virginia", "state":"VA", "zone":None, "module":"rappahannock_va",
        "timezone":"America/New_York", "grid_operator":"PJM",
        "grid_sources":["https://www.pjm.com/about-pjm/member-services/member-list"],
        "transmission_ownership_context":"REC has multiple service contexts; no uniform zone or wholesale location is inferred for this unavailable billing scope."},
    "duke_energy_kentucky": {"label":"Duke Energy Kentucky · Electric", "state":"KY", "zone":"DEOK", "module":"duke_ky",
        "timezone":"America/New_York", "grid_operator":"PJM", "emergency_region":"DEOK",
        "grid_sources":["https://emergencyprocedures.pjm.com/ep/pages/regions.jsf", "https://www.pjm.com/directory/etariff/FercOrders/6426/20220804-er20-1832-002.pdf"]},
    "south_central_power_ohio": {"label":"South Central Power Company · Ohio", "state":"OH", "zone":None, "module":"south_central_oh",
        "timezone":"America/New_York", "grid_operator":"PJM",
        "grid_sources":["https://www.eia.gov/electricity/data/eia861/"],
        "transmission_ownership_context":"Cooperative supplier context does not select a transmission zone or wholesale pnode; billing is unavailable."},
    "delaware_electric_cooperative": {"label":"Delaware Electric Cooperative · Delaware", "state":"DE", "zone":"DPL", "module":"delaware_coop_de",
        "timezone":"America/New_York", "grid_operator":"PJM",
        "grid_sources":["https://www.delaware.coop/sites/default/files/2026-06/Tariff%20-%20Revised%20June%202026%20.pdf"],
        "transmission_ownership_context":"DEC's own tariff identifies the Delmarva transmission-zone context; utility eligibility and wholesale location remain independent."},
    "shenandoah_valley_electric_cooperative": {"label":"Shenandoah Valley Electric Cooperative · Virginia", "state":"VA", "zone":None, "module":"shenandoah_va",
        "timezone":"America/New_York", "grid_operator":"PJM",
        "grid_sources":["https://www.eia.gov/electricity/data/eia861/"],
        "transmission_ownership_context":"No zone or wholesale node is inferred from an unavailable tariff or illustrative service location."},
    "potomac_edison_west_virginia": {"label":"Potomac Edison · West Virginia", "state":"WV", "zone":"APS", "module":"potomac_edison_wv",
        "timezone":"America/New_York", "grid_operator":"PJM",
        "grid_sources":["https://emergencyprocedures.pjm.com/ep/pages/regions.jsf"]},
    "wheeling_power_west_virginia": {"label":"Wheeling Power · West Virginia", "state":"WV", "zone":"AEP", "module":"wheeling_wv",
        "timezone":"America/New_York", "grid_operator":"PJM",
        "grid_sources":["https://emergencyprocedures.pjm.com/ep/pages/regions.jsf"]},
    "kentucky_power_kentucky": {"label":"Kentucky Power · Kentucky", "state":"KY", "zone":"AEP", "module":"kentucky_power_ky",
        "timezone":"America/New_York", "grid_operator":"PJM",
        "grid_sources":["https://emergencyprocedures.pjm.com/ep/pages/regions.jsf"]},
    "southern_maryland_electric_cooperative": {"label":"SMECO · Maryland", "state":"MD", "zone":"SMECO", "module":"smeco_md",
        "timezone":"America/New_York", "grid_operator":"PJM", "emergency_region":"SMECO",
        "grid_sources":["https://emergencyprocedures.pjm.com/ep/pages/regions.jsf"]},
    "northern_virginia_electric_cooperative": {"label":"NOVEC · Virginia", "state":"VA", "zone":"DOM", "module":"novec_va",
        "timezone":"America/New_York", "grid_operator":"PJM",
        "grid_sources":["https://www.pjm.com/-/media/DotCom/planning/res-adeq/load-forecast/load-forecast-supplement-2026.pdf", "https://www.pjm.com/-/media/DotCom/planning/res-adeq/load-forecast/novec-documentation.pdf"]},
    "appalachian_power_west_virginia": {"label":"Appalachian Power · West Virginia", "state":"WV", "zone":"AEP", "module":"appalachian_wv",
        "timezone":"America/New_York", "grid_operator":"PJM",
        "grid_sources":["https://emergencyprocedures.pjm.com/ep/pages/regions.jsf"]},
    "pepco_district_of_columbia": {"label":"Pepco · District of Columbia", "state":"DC", "zone":"PEPCO", "module":"pepco_dc",
        "timezone":"America/New_York", "grid_operator":"PJM",
        "grid_sources":["https://emergencyprocedures.pjm.com/ep/pages/regions.jsf"]},
    "delmarva_delaware": {"label":"Delmarva Power · Delaware", "state":"DE", "zone":"DPL", "module":"delmarva_de",
        "timezone":"America/New_York", "grid_operator":"PJM",
        "grid_sources":["https://emergencyprocedures.pjm.com/ep/pages/regions.jsf"]},
    "mon_power_west_virginia": {"label":"Mon Power · West Virginia", "state":"WV", "zone":"APS", "module":"mon_power_wv",
        "timezone":"America/New_York", "grid_operator":"PJM",
        "grid_sources":["https://emergencyprocedures.pjm.com/ep/pages/regions.jsf"]},
    "indiana_michigan_power_michigan": {"label":"Indiana Michigan Power · Michigan", "state":"MI", "zone":"AEP", "module":"im_mi",
        "timezone":"America/New_York", "grid_operator":"PJM",
        "grid_sources":["https://emergencyprocedures.pjm.com/ep/pages/regions.jsf"]},
    "indiana_michigan_power_indiana": {"label":"Indiana Michigan Power · Indiana", "state":"IN", "zone":"AEP",
                                      "module":"im_in", "timezone":"America/Indiana/Indianapolis", "grid_operator":"PJM",
                                      "emergency_region":"AEP",
                                      "grid_sources":["https://emergencyprocedures.pjm.com/ep/pages/regions.jsf"]},
    "appalachian_power_virginia": {"label":"Appalachian Power · Virginia", "state":"VA", "zone":"AEP",
                                  "module":"appalachian_va", "timezone":"America/New_York", "grid_operator":"PJM",
                                  "emergency_region":"AEP",
                                  "grid_sources":["https://emergencyprocedures.pjm.com/ep/pages/regions.jsf"]},
    "duke_energy_ohio": {"label":"Duke Energy Ohio · Electric", "state":"OH", "zone":"DEOK",
                         "module":"duke_oh", "timezone":"America/New_York", "grid_operator":"PJM",
                         "emergency_region":"DEOK",
                         "grid_sources":["https://emergencyprocedures.pjm.com/ep/pages/regions.jsf"]},
    "aes_ohio": {"label":"AES Ohio · Dayton Power and Light", "state":"OH", "zone":"DAY", "module":"aes_ohio", "timezone":"America/New_York",
                 "grid_operator":"PJM", "emergency_region":"DAY", "grid_sources":["https://emergencyprocedures.pjm.com/ep/pages/regions.jsf",
                     "https://www.pjm.com/-/media/DotCom/committees-groups/subcommittees/las/2025/20250916/20250916-item-04k---day-aes-large-load-request.pdf"]},
    "firstenergy_ohio_toledo": {"label":"FirstEnergy Ohio · Toledo Edison", "state":"OH", "zone":"ATSI", "module":"toledo_oh", "timezone":"America/New_York",
                              "grid_operator":"PJM", "emergency_region":"FE-ATSI", "grid_sources":["https://emergencyprocedures.pjm.com/ep/pages/regions.jsf",
                                  "https://www.firstenergycorp.com/customer_choice/ohio_.html"]},
    "firstenergy_ohio_illuminating": {"label":"FirstEnergy Ohio · The Illuminating Company", "state":"OH", "zone":"ATSI", "module":"illuminating_oh", "timezone":"America/New_York",
                                    "grid_operator":"PJM", "emergency_region":"FE-ATSI", "grid_sources":["https://emergencyprocedures.pjm.com/ep/pages/regions.jsf",
                                        "https://www.firstenergycorp.com/customer_choice/ohio_.html"]},
    "duquesne_light_pennsylvania": {"label":"Duquesne Light · Pennsylvania", "state":"PA", "zone":"DLCO", "module":"duquesne_pa", "timezone":"America/New_York",
                                  "grid_operator":"PJM", "emergency_region":"DUQ", "grid_sources":["https://emergencyprocedures.pjm.com/ep/pages/regions.jsf",
                                      "https://www.pjm.com/-/media/DotCom/about-pjm/pjm-zones.pdf"]},
    "firstenergy_pa_penn_power": {"label":"FirstEnergy Pennsylvania · Penn Power district", "state":"PA", "zone":"ATSI", "module":"penn_power_pa", "timezone":"America/New_York",
                                 "grid_operator":"PJM", "emergency_region":"FE-ATSI", "grid_sources":["https://emergencyprocedures.pjm.com/ep/pages/regions.jsf", "https://www.pjm.com/-/media/DotCom/about-pjm/pjm-zones.ashx"]},
    "firstenergy_pa_penelec": {"label":"FirstEnergy Pennsylvania · Penelec district", "state":"PA", "zone":"PENELEC", "module":"penelec_pa", "timezone":"America/New_York",
                              "grid_operator":"PJM", "emergency_region":"FE-PN", "grid_sources":["https://emergencyprocedures.pjm.com/ep/pages/regions.jsf", "https://www.pjm.com/-/media/DotCom/about-pjm/pjm-zones.ashx"]},
    "firstenergy_pa_met_ed": {"label":"FirstEnergy Pennsylvania · Met-Ed district", "state":"PA", "zone":"METED", "module":"met_ed_pa", "timezone":"America/New_York",
                             "grid_operator":"PJM", "emergency_region":"FE-ME", "grid_sources":["https://emergencyprocedures.pjm.com/ep/pages/regions.jsf", "https://www.pjm.com/-/media/DotCom/committees-groups/subcommittees/las/2025/20250613/20250613-post-meeting---review-requested---zonal-msa-map-changes.pdf"]},
    "rockland_electric_new_jersey": {"label":"Rockland Electric · New Jersey (Bergen/Eastern)", "state":"NJ", "zone":"RECO", "module":"rockland_nj", "timezone":"America/New_York",
                                    "grid_operator":"PJM", "grid_sources":["https://emergencyprocedures.pjm.com/ep/pages/regions.jsf"]},
    "jcpl_new_jersey": {"label":"JCP&L · New Jersey", "state":"NJ", "zone":"JCPL", "module":"jcpl_nj", "timezone":"America/New_York",
                        "grid_operator":"PJM", "emergency_region":"FE-JC", "grid_sources":["https://emergencyprocedures.pjm.com/ep/pages/regions.jsf", "https://www.pjm.com/markets-and-operations"]},
    "atlantic_city_electric_new_jersey": {"label":"Atlantic City Electric · New Jersey", "state":"NJ", "zone":"AECO", "module":"atlantic_city_electric", "timezone":"America/New_York",
                                        "grid_operator":"PJM", "grid_sources":["https://emergencyprocedures.pjm.com/ep/pages/regions.jsf"]},
    "potomac_edison_maryland": {"label":"Potomac Edison · Maryland", "state":"MD", "zone":"APS", "module":"potomac_edison_md", "timezone":"America/New_York",
                               "grid_operator":"PJM",
                               "grid_sources":["https://www.firstenergycorp.com/content/dam/customer/Customer%20Choice/Files/maryland/tariffs/PotomacEdisonSupplierTariff.pdf",
                                               "https://emergencyprocedures.pjm.com/ep/pages/regions.jsf"]},
    "delmarva_maryland": {"label":"Delmarva Power · Maryland", "state":"MD", "zone":"DPL", "module":"delmarva_md", "timezone":"America/New_York",
                         "grid_operator":"PJM",
                         "grid_sources":["https://emergencyprocedures.pjm.com/ep/pages/regions.jsf",
                                         "https://www.delmarva.com/my-account/my-dashboard/rates-tariffs/maryland/current-tariffs"]},
    "pepco_maryland": {"label":"Pepco · Maryland", "state":"MD", "zone":"PEPCO", "module":"pepco_md", "timezone":"America/New_York",
                       "grid_operator":"PJM",
                       "grid_sources":["https://emergencyprocedures.pjm.com/ep/pages/regions.jsf",
                                       "https://www.pepco.com/my-account/my-dashboard/rates-tariffs/maryland/current-tariffs"]},
    "bge_maryland": {"label":"Baltimore Gas and Electric · Maryland", "state":"MD", "zone":"BGE", "module":"bge_md", "timezone":"America/New_York",
                     "grid_operator":"PJM",
                     "grid_sources":["https://dataminer2.pjm.com/feed/bill_deter_mnt_load",
                                     "https://www.bge.com/my-account/my-dashboard/rates-tariffs/electric-service-rates-tariffs"]},
    "ppl_electric_pennsylvania": {"label":"PPL Electric Utilities · Pennsylvania", "state":"PA", "zone":"PPL", "module":"ppl_pa", "timezone":"America/New_York",
                                  "grid_operator":"PJM",
                                  "grid_sources":["https://dataminer2.pjm.com/feed/bill_deter_mnt_load",
                                                  "https://www.pplelectric.com/site/Other-Parties/Electricity-Suppliers/Supplier-Reference/Price-Compare"]},
    "aep_ohio": {"label":"AEP Ohio · Ohio Power Company", "state":"OH", "zone":"AEP", "module":"aep_ohio", "timezone":"America/New_York",
                 "grid_operator":"PJM",
                 "grid_sources":["https://dataminer2.pjm.com/feed/bill_deter_mnt_load",
                                 "https://www.aepohio.com/company/about/rates/"]},
    "alliant_energy_iowa": {"label":"Alliant Energy · Iowa (Interstate Power & Light)", "state":"IA", "zone":None, "module":"alliant_ia", "timezone":"America/Chicago",
                            "grid_operator":"MISO", "resource_adequacy_zone":"LRZ3", "transmission_owner":None,
                            "transmission_ownership_context":"Regional transmission charges recover ITC Midwest and other providers' costs; confirm the actual site's transmission ownership independently.",
                            "grid_sources":["https://www.alliantenergy.com/account-and-billing/understanding-bill-rates/iowa/electric/rts",
                                            "https://www.alliantenergy.com/-/media/alliant/documents/accountandbilling/ratesandtariffs/iowaelectricrates/customerhostedrenewablespilotprogram.pdf",
                                            "https://www.misoenergy.org/markets-and-operations/settlements/to-rate-data/itc-midwest-llc-itcm/"]},
    "we_energies_wisconsin": {"label":"We Energies · Wisconsin Electric Power Company", "state":"WI", "zone":None, "module":"we_energies_wi", "timezone":"America/Chicago",
                            "grid_operator":"MISO", "resource_adequacy_zone":"LRZ2", "transmission_owner":"American Transmission Company (ATC)",
                            "grid_sources":["https://cdn.misoenergy.org/2023%20Regional%20Resource%20Assessment%20Report630736.pdf",
                                            "https://www.we-energies.com/services/business/wholesale-services",
                                            "https://cdn.misoenergy.org/ATC-WE%20Energies%201st%20Rev%20GIA%20S1005%20SA%203830%20Public708218.pdf"]},
    "duke_energy_indiana": {"label":"Duke Energy Indiana", "state":"IN", "zone":"DEI", "module":"duke_in", "timezone":"America/Indiana/Indianapolis",
                           "grid_operator":"MISO", "resource_adequacy_zone":"LRZ6", "transmission_owner":None,
                           "transmission_ownership_context":"DEI zone includes Duke Energy Indiana, IMPA and Wabash Valley transmission facilities; the zone does not identify the owner serving a particular site.",
                           "grid_sources":["https://cdn.misoenergy.org/2023%20Regional%20Resource%20Assessment%20Report630736.pdf",
                                           "https://www.in.gov/iurc/files/2024-IRP-Attachments-Volume-II.pdf",
                                           "https://docs.misoenergy.org/miso12-legalcontent/Schedule_38_-_MTEP_Project_Cost_Recovery_for_DEO_and_DEK.pdf"]},
    "xcel_energy_minnesota": {"label":"Xcel Energy · Minnesota (NSP)", "state":"MN", "zone":None, "module":"xcel_mn", "timezone":"America/Chicago",
                            "grid_operator":"MISO", "resource_adequacy_zone":"LRZ1", "transmission_owner":"Northern States Power Company",
                            "grid_sources":["https://cdn.misoenergy.org/2023%20Regional%20Resource%20Assessment%20Report630736.pdf",
                                            "https://transmissionprod2.xcelenergy.com/Planning/Planning-for-the-Northern-States-Power-Company",
                                            "https://docs.misoenergy.org/miso12-legalcontent/Schedule_09_-_Network_Integration_Transmission_Service.pdf"]},
    "ameren_missouri": {"label":"Ameren Missouri", "state":"MO", "zone":None, "module":"ameren_mo", "timezone":"America/Chicago",
                       "grid_operator":"MISO", "resource_adequacy_zone":"LRZ5", "transmission_owner":"Ameren Missouri",
                       "grid_sources":["https://www.ameren.com/-/media/files/our-company/reliability/capacity-rfp/amo-bid-input-form-py2028-2029.ashx",
                                       "https://docs.misoenergy.org/miso12-legalcontent/Schedule_09_-_Network_Integration_Transmission_Service.pdf"]},
    "dominion_energy_virginia": {"label":"Dominion Energy Virginia", "state":"VA", "zone":"DOM", "module":"dominion_va_general"},
    "dominion_energy_north_carolina": {"label":"Dominion Energy North Carolina", "state":"NC", "zone":"DOM", "module":"dominion_nc"},
    "pseg": {"label":"PSE&G", "state":"NJ", "zone":"PSEG", "module":"pseg"},
    "firstenergy_pa_west_penn": {"label":"FirstEnergy Pennsylvania · West Penn district", "state":"PA", "zone":"APS", "module":"firstenergy_pa"},
    "firstenergy_ohio_edison": {"label":"FirstEnergy Ohio · Ohio Edison", "state":"OH", "zone":"ATSI", "module":"firstenergy_oh"},
    "peco": {"label":"PECO · southeastern Pennsylvania", "state":"PA", "zone":"PECO", "module":"peco"},
    "dte_electric": {"label":"DTE Electric · Michigan", "state":"MI", "zone":None, "module":"dte",
                     "grid_operator":"MISO", "resource_adequacy_zone":"LRZ7", "transmission_owner":"ITC Transmission",
                     "grid_sources":["https://cdn.misoenergy.org/2023%20Regional%20Resource%20Assessment%20Report630736.pdf",
                                     "https://www.michigan.gov/mpsc/consumer/electricity/electric-utility-service-area-map"]},
    "consumers_energy": {"label":"Consumers Energy · Michigan", "state":"MI", "zone":None, "module":"consumers",
                         "grid_operator":"MISO", "resource_adequacy_zone":"LRZ7", "transmission_owner":"Michigan Electric Transmission Company (METC)",
                         "grid_sources":["https://www.consumersenergy.com/about-us/electric-generation",
                                         "https://www.sec.gov/Archives/edgar/data/1317630/000131763026000006/itc-20251231.htm",
                                         "https://cdn.misoenergy.org/2023%20Regional%20Resource%20Assessment%20Report630736.pdf",
                                         "https://www.michigan.gov/mpsc/consumer/electricity/electric-utility-service-area-map"]},
    "ameren_illinois": {"label":"Ameren Illinois", "state":"IL", "zone":None, "module":"ameren_il", "timezone":"America/Chicago",
                        "grid_operator":"MISO", "resource_adequacy_zone":"LRZ4", "transmission_owner":"Ameren Illinois",
                        "grid_sources":["https://www.icc.illinois.gov/docket/P2024-0088/documents/361990/files/633929.pdf",
                                        "https://www.ilga.gov/reports/ReportsSubmitted/159RSGAEmail340RSGAAttachICC%20MISO%20Zone%204%20Report%2012-17-2018.pdf"]},
}


def adapter(utility):
    if utility not in UTILITIES:
        raise ValueError("Choose a supported distribution utility and its separate state jurisdiction.")
    return import_module("src.billing."+UTILITIES[utility]["module"])


def catalog():
    return {key: {"id":key, **{k:v for k,v in data.items() if k!="module"},
                  "plans":adapter(key).catalog()} for key,data in UTILITIES.items()}


def account_region(region, utility):
    """No coordinate, state or node can establish retail service eligibility."""
    data=UTILITIES.get(utility)
    if not data or not isinstance(region,dict):
        raise ValueError("Supply explicit distribution utility, jurisdiction and retail supply facts.")
    expected={"distribution_utility":utility,"state_jurisdiction":data["state"],
              "grid_operator":data.get("grid_operator","PJM"),"transmission_zone":data["zone"]}
    if data.get("grid_operator")=="MISO":
        expected.update(resource_adequacy_zone=data["resource_adequacy_zone"],transmission_owner=data["transmission_owner"])
    fields=set(expected)|{"retail_supplier","verification_kind","reference","wholesale_pricing_location"}
    if set(region)!=fields or any(region[k]!=v for k,v in expected.items()):
        raise ValueError("Distribution utility, state jurisdiction and regional grid configuration must be independently consistent; no node-based territory assignment.")
    if (region["verification_kind"] not in ("electricity_bill","utility_confirmation","hypothetical_case")
            or not isinstance(region["reference"],str) or not 1<=len(region["reference"].strip())<=500):
        raise ValueError("Document utility confirmation or explicitly identify a hypothetical account; omit personal identifiers.")
    if not isinstance(region["retail_supplier"],str) or not region["retail_supplier"].strip():
        raise ValueError("Identify the retail supplier separately from distribution utility.")
    location=region["wholesale_pricing_location"]
    if location is not None:
        if data.get("grid_operator") == "ERCOT":
            raise ValueError("These Texas retail contracts do not use a wholesale settlement point. Leave the pricing location unassigned.")
        if data.get("grid_operator")=="MISO":
            if (not isinstance(location,dict) or set(location)!={"cpnode","node_type","source"}
                    or any(not isinstance(v,str) or not 1<=len(v.strip())<=500 for v in location.values())
                    or location["cpnode"].strip().upper()==data["resource_adequacy_zone"]):
                raise ValueError("MISO pricing identity needs an explicitly verified cpnode, node_type and source; a resource-adequacy zone is not a price node and no hub is substituted.")
            return region
        if (not isinstance(location,dict) or set(location)!={"pnode_id","pnode_name","zone","source"}
                or not str(location["pnode_id"]).isdigit()
                or not isinstance(location["zone"],str)
                or any(not isinstance(location[k],str) or not location[k].strip() for k in ("pnode_name","source"))):
            raise ValueError("A wholesale location requires its verified ID, name, native zone and source; no default hub.")
    return region


def cycle_partitions(index, cycles):
    """Complete consecutive actual or explicitly hypothetical utility cycles."""
    index=pd.DatetimeIndex(index)
    if index.tz is None or not isinstance(cycles,list) or not 1<=len(cycles)<=13:
        raise ValueError("Supply one to thirteen complete, consecutive, documented billing cycles.")
    cursor=0
    for i,cycle in enumerate(cycles):
        if (not isinstance(cycle,dict) or set(cycle)!={"start_date","end_date","billing_month","bill_date","kind","source","account_overrides"}
                or cycle["kind"] not in ("regular","initial","final","hypothetical_calendar")
                or not isinstance(cycle["source"],str) or not 1<=len(cycle["source"].strip())<=500
                or not isinstance(cycle["account_overrides"],dict)):
            raise ValueError("Every billing cycle needs service dates, designated billing month, bill date, kind, source and explicit account overrides.")
        try:
            start=pd.Timestamp(cycle["start_date"]).tz_localize(index.tz)
            stop=pd.Timestamp(cycle["end_date"]).tz_localize(index.tz)+pd.DateOffset(days=1)
            month=pd.Timestamp(cycle["billing_month"])
            bill_date=pd.Timestamp(cycle["bill_date"])
        except (TypeError,ValueError) as exc:
            raise ValueError("Billing cycle dates must be ISO local dates; billing month is its first day.") from exc
        if (any(len(cycle[k])!=10 for k in ("start_date","end_date","billing_month","bill_date"))
                or month.day!=1 or not 0<(stop.date()-start.date()).days<=45
                or bill_date.date()< (stop-pd.DateOffset(days=1)).date()):
            raise ValueError("Supply whole service dates, a first-of-month designation and a bill date on/after the final service day.")
        selected=np.flatnonzero((index>=start)&(index<stop))
        if (not len(selected) or selected[0]!=cursor or index[selected[0]]!=start
                or index[selected[-1]]+pd.Timedelta(index[1]-index[0])!=stop):
            raise ValueError("Billing cycles must cover every study interval exactly, without gaps, overlaps or truncated meter cycles.")
        if {"tariff","supply","rate_evidence_mode","provisional_assumptions_accepted"}&set(cycle["account_overrides"]):
            raise ValueError("Tariff/supplier changes require independently configured studies; cycle overrides cannot change enrollment.")
        cursor=int(selected[-1])+1
        yield i,slice(int(selected[0]),cursor),cycle
    if cursor!=len(index):
        raise ValueError("Billing cycles leave uncovered study intervals.")


def cycle_account(account, cycle):
    return {**deepcopy(account),**deepcopy(cycle["account_overrides"]),
            "billing_month":int(cycle["billing_month"][5:7]) if type(account.get("billing_month")) is int else cycle["billing_month"],"bill_date":cycle["bill_date"],
            "cycle_source":cycle["source"],
            "cycle_kind":"regular" if cycle["kind"]=="hypothetical_calendar" else cycle["kind"]}


def calculate_cycle(utility,index,imports,exports,account,*,state=None,equipment=None):
    module=adapter(utility)
    module.validate_account(account,index,equipment=equipment)
    if hasattr(module,"validate_state"):
        module.validate_state(account,index,state=state,equipment=equipment)
    imports,exports=(np.asarray(v,dtype=float) for v in (imports,exports))
    if any(v.shape!=(len(index),) or not np.isfinite(v).all() or (v < -1e-5).any() for v in (imports,exports)):
        raise ValueError("Retail meter flows must be finite nonnegative kW matching every cycle interval.")
    result=module.charge_lines(index,np.maximum(imports,0),np.maximum(exports,0),account,
                               math=BillingMath(index),state=deepcopy(state))
    lines={key:float(value) for key,value in result["lines"].items()}
    if not all(np.isfinite(value) for value in lines.values()):
        raise ValueError("A tariff returned a nonfinite charge; refusing an incomplete arithmetic result.")
    rounded={key:float(Decimal(str(value)).quantize(Decimal(".01"),rounding=ROUND_HALF_UP)) for key,value in lines.items()}
    result={**result,"lines":rounded,"unrounded_lines":lines,
            "total_usd":float(sum(Decimal(str(v)) for v in rounded.values())),
            "unrounded_total_usd":sum(lines.values()),"import_kwh":float(imports.sum()*BillingMath(index).hours),
            "export_kwh":float(exports.sum()*BillingMath(index).hours),"rounding_bound_usd":len(lines)*.005+1e-7,
            "rounding_policy":"Study component half-up cents; unrounded filed arithmetic also retained"}
    return result


def bill_scope(bill):
    """Component completeness and historical evidence are separate claims."""
    if bill.get("rate_evidence_status")=="provisional":
        return "provisional_modeled_bill"
    return "complete_utility_bill" if bill["is_complete_bill"] else "verified_charges_subtotal"
