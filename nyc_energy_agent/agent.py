from typing import Dict, Any, List
import pandas as pd
from datetime import datetime
from nyc_energy_agent.data_loader import LL84Loader, LL87Loader
from nyc_energy_agent.utils import normalize_address, format_bbl

class EnergyAgent:
    def __init__(self, ll84_file: str = None, ll87_file: str = None, app_id: str = None, app_key: str = None, subscription_key: str = None):
        self.ll84_loader = LL84Loader(ll84_file)
        self.ll87_loader = LL87Loader(ll87_file)
        self.app_id = app_id
        self.app_key = app_key
        self.subscription_key = subscription_key

    def get_building_profile(self, identifier: str, id_type: str = 'bbl') -> Dict[str, Any]:
        """
        Retrieves comprehensive building profile.
        id_type: 'bbl' or 'address'
        """
        ll84_data = pd.DataFrame()
        ll87_data = pd.DataFrame()
        
        if id_type == 'bbl':
            print(f"DEBUG: Fetching by BBL {identifier}")
            ll84_data = self.ll84_loader.get_by_bbl(identifier)
            ll87_data = self.ll87_loader.get_by_bbl(identifier)
        elif id_type == 'address':
            norm_addr = normalize_address(identifier)
            print(f"DEBUG: Fetching by Address {norm_addr}")
            ll84_data = self.ll84_loader.get_by_address(norm_addr)
            ll87_data = self.ll87_loader.get_by_address(norm_addr)
            
        return {
            'll84': ll84_data,
            'll87': ll87_data,
            'identifier': identifier,
            'id_type': id_type
        }

    def unify_data(self, ll84: pd.DataFrame, ll87: pd.DataFrame) -> Dict[str, Any]:
        """
        Harmonizes LL84 and LL87 data into a single schema.
        Note: DataFrames passed here might have normalized (alphanumeric) columns if from local file,
        or original columns if from API. We need to handle both or assume standard.
        For now, let's try to grab by standard names but fall back to checking keys.
        """
        # Helper to get value loosely
        import re
        def get_val(row, keys):
            # 1. Exact match
            for k in keys:
                if k in row: return row[k]
            
            # 2. Underscore removal (legacy)
            for k in keys:
                nk = k.replace('_', '')
                if nk in row: return row[nk]
            
            # 3. Heavy normalization (matches data_loader)
            for k in keys:
                clean_k = re.sub(r'[^a-z0-9]', '', str(k).lower())
                if clean_k in row: return row[clean_k]
                
            return None

        # Default Schema
        unified = {
            'property_name': 'Unknown Property',
            'bbl': None,
            'bin': None,
            'address': None,
            'energy_star_score': None,
            'site_eui': None, # kBtu/ft2
            'source_eui': None, # kBtu/ft2
            'ghg_emissions': None, # Metric Tons CO2e
            'year_built': None,
            'dof_gross_floor_area': None,
            'property_use_type': None,
            'occupancy': None,
            
            # Physical Specs
            'building_count': None,
            'story_count': None,
            'height_ft': None,
            'apartment_count': None, 
            
            # Fuel Mix
            'electricity_kbtu': None,
            'natural_gas_kbtu': None,
            'district_steam_kbtu': None,
            'fuel_oil_kbtu': None,
            
            # Water
            'water_use': None, # kgal
            
            # GHG Breakdown
            'direct_ghg': None,
            'indirect_ghg': None,
            
            # Benchmarking Context
            'national_median_eui': None,
            
            # LL87 Deep Data
            'audit_years': [],
            'audit_status': 'No recent audit found',
            'll87_financials': {
                'cost_savings': 0,
                'measure_cost': 0,
                'roi_years': None
            }
        }

        # 1. Process LL84 (Benchmarking) - Primary Source for Performance
        if not ll84.empty:
            # Sort by calendar year descending to get latest
            if 'calendaryear' in ll84.columns:
                 ll84 = ll84.sort_values('calendaryear', ascending=False)
            
            latest = ll84.iloc[0] 
            
            unified['property_name'] = get_val(latest, ['property_name', 'propertyname']) or unified['property_name']
            unified['bbl'] = get_val(latest, ['bbl_10_digits', 'bbl10digits', 'bbl', 'nycboroughblockandlotbbl'])
            unified['bin'] = get_val(latest, ['nyc_bin', 'nycbin', 'bin'])
            unified['address'] = get_val(latest, ['address_1', 'address1'])
            unified['year_built'] = get_val(latest, ['year_built', 'yearbuilt'])
            unified['dof_gross_floor_area'] = get_val(latest, ['dof_gross_floor_area', 'dofgrossfloorarea', 'gross_floor_area', 'propertygfabuildingsft', 'largestpropertyusetypegrossfloorareaft'])
            unified['property_use_type'] = get_val(latest, ['primary_property_type_self_selected', 'primarypropertytypeselfselected'])
            unified['occupancy'] = get_val(latest, ['occupancy', 'occupancy_percent', 'occupancypercent'])

            # Numeric conversions
            def get_float(keys):
                val = get_val(latest, keys)
                if val is None: return 0
                s_val = str(val).lower().replace(',', '').strip()
                if s_val in ['not available', 'nan', 'none', '']: return 0
                try:
                    return float(s_val)
                except (ValueError, TypeError):
                    return 0

            # Scores and Intensities
            unified['energy_star_score'] = get_float(['energy_star_score', 'energystarscore'])
            unified['site_eui'] = get_float(['site_eui_kbtu_ft', 'siteeuikbtuft'])
            unified['source_eui'] = get_float(['source_eui_kbtu_ft', 'sourceeuikbtuft'])
            unified['national_median_eui'] = get_float(['national_median_site_eui_kbtu_ft', 'nationalmediansiteeuikbtuft'])
            
            # GHG
            unified['ghg_emissions'] = get_float(['ghg_emissions_metric_tons_co2e', 'ghgemissionsmetrictonsco2e'])
            unified['direct_ghg'] = get_float(['direct_ghg_emissions_metric_tons', 'directghgemissionsmetrictons'])
            unified['indirect_ghg'] = get_float(['indirect_ghg_emissions_metric_tons', 'indirectghgemissionsmetrictons'])
            
            # Fuels
            unified['electricity_kbtu'] = get_float(['electricity_use_grid_purchase_kbtu', 'electricityusegridpurchasekbtu', 'electricity_use_kbtu'])
            unified['natural_gas_kbtu'] = get_float(['natural_gas_use_kbtu', 'naturalgasusekbtu'])
            unified['district_steam_kbtu'] = get_float(['district_steam_use_kbtu', 'districtsteamusekbtu'])
            
            # Oil (Sum of types)
            oil2 = get_float(['fuel_oil_2_use_kbtu', 'fueloil2usekbtu'])
            oil4 = get_float(['fuel_oil_4_use_kbtu', 'fueloil4usekbtu'])
            unified['fuel_oil_kbtu'] = oil2 + oil4

            # Water
            unified['water_use'] = get_float(['water_use_all_water_sources_kgal', 'wateruseallwatersourceskgal'])
        
        # 2. Process LL87 (Audit) - Source for Compliance/Systems
        if not ll87.empty:
            # Audit years logic
            col = next((c for c in ['calendar_year', 'calendaryear'] if c in ll87.columns), None)
            if col:
                unified['audit_years'] = sorted(ll87[col].unique().tolist())
                unified['audit_status'] = f"Audits on file for: {', '.join(map(str, unified['audit_years']))}"
            else:
                 cols = [c for c in ['completion_date', 'completiondate'] if c in ll87.columns]
                 if cols:
                     unified['audit_status'] = "Audit data found (dates parsing pending)"

            # Fallback for BBL/Address
            first_audit = ll87.iloc[0]
            if not unified['bbl']:
                unified['bbl'] = get_val(first_audit, ['bbl', 'borough_block_lot', 'boroughblocklot'])
            
            # Specs extraction
            unified['building_count'] = get_val(first_audit, ['number_of_buildings', 'numberofbuildings'])
            unified['story_count'] = get_val(first_audit, ['number_of_floors', 'numberoffloors'])
            unified['apartment_count'] = get_val(first_audit, ['number_of_apartments', 'numberofapartments']) # unlikely in LL87 but checking
            
            # Deep Financials Extraction (from most recent audit if varied, or Sum)
            def get_ll87_float(keys):
                val = get_val(first_audit, keys)
                try: return float(val) if val else 0
                except: return 0
            
            cost_savings = get_ll87_float(['totalcostsavings', 'total_cost_savings'])
            measure_cost = get_ll87_float(['totalmeasurecost', 'total_measure_cost'])
            
            unified['ll87_financials']['cost_savings'] = cost_savings
            unified['ll87_financials']['measure_cost'] = measure_cost
            if cost_savings > 0:
                unified['ll87_financials']['roi_years'] = measure_cost / cost_savings

            # Calculate LL97 Metrics
            unified['ll97'] = self.calculate_ll97_metrics(unified)

            # Extract ECMs from Raw LL87 (Moved from generate_roadmap)
            ecms = []
            seen_ecms = set()
            if not ll87.empty:
                rec = ll87.iloc[0]
                import re
                
                # Try variations of key names (API vs local file headers)
                # normalize basic function
                def n(s): return str(s).lower().replace('_', '').replace(' ', '')
                
                # We need to iterate 10 packages / 10 ecms
                for p in range(1, 11): # Check up to 10 packages
                    for e in range(1, 11): # Check up to 10 ecms
                        found_name = None
                        found_status = None
                        found_cost = 0
                        found_sav = ''
                        
                        # Search keys for this package/ecm combo
                        # Pattern: measure_name_package_1_ecm_1
                        # Note: The data loader heavily normalizes columns to 'measurenamepackage1ecm1'
                        # But loop below checks rec.keys() again with 'n(col)'. 
                        # Since we know the pattern, we can try to find it directly or search.
                        # Searching is safer given the variations.
                        
                        suffix = f"package{p}ecm{e}"
                        cost_suffix_pkg = f"netmeasurecostpackage{p}" # Package level cost
                        
                        # Helper vars
                        pkg_cost = 0
                        
                        for col in rec.keys():
                            c = n(col)
                            if f"measurename{suffix}" in c: found_name = rec[col]
                            if f"measurestatus{suffix}" in c: found_status = rec[col]
                            
                            # Cost logic: prefer package cost if ECM cost missing? 
                            # Or just grab the cost associated with this package?
                            # LL87 usually has 'Net Measure Cost (Package X)'
                            if f"netmeasurecost{suffix}" in c: 
                                 try: found_cost = float(rec[col])
                                 except: pass
                            elif cost_suffix_pkg in c:
                                 try: pkg_cost = float(rec[col])
                                 except: pass
                                 
                            if f"annualfuel1annualenergyandcostsavingsenergytype{suffix}" in c: found_sav = rec[col]

                        # Fallback cost
                        final_cost = found_cost if found_cost > 0 else pkg_cost

                        if found_name and pd.notna(found_name):
                            clean_name = re.sub(r'\s+', ' ', str(found_name).strip().lower())
                            sig = clean_name
                            
                            if sig not in seen_ecms:
                                ecms.append({
                                    'name': found_name,
                                    'status': found_status or 'Proposed',
                                    'cost': final_cost,
                                    'savings_elec': found_sav,
                                })
                                seen_ecms.add(sig)
            unified['ecms'] = ecms

        return unified

    def calculate_ll97_metrics(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Calculates LL97 limits, penalties, and status."""
        try:
            gfa_str = str(data.get('dof_gross_floor_area', '0')).replace(',', '')
            gfa = float(gfa_str) if gfa_str and gfa_str != 'nan' else 0
            
            primary_use = str(data.get('property_use_type', '')).lower()
            ghg_reported = float(data.get('ghg_emissions') or 0)
            
            elec_kbtu = float(data.get('electricity_kbtu') or 0)
            gas_kbtu = float(data.get('natural_gas_kbtu') or 0)
            steam_kbtu = float(data.get('district_steam_kbtu') or 0)
            oil_kbtu = float(data.get('fuel_oil_kbtu') or 0)

            # Energy Units for Calculation
            kwh = elec_kbtu / 3.412
            thms = gas_kbtu / 100
            mlbs = steam_kbtu / 1194
            gals = oil_kbtu / 138

            # Coefficients (tCO2e per unit)
            # 2024-2029
            coef_elec_24 = 0.000288962
            coef_gas = 0.005311
            coef_steam = 0.04493
            coef_oil = 0.01021 # #2 oil
            
            # 2030-2034 (Grid Decarbonization)
            coef_elec_30 = 0.000145
            
            calc_ghg_24 = (kwh * coef_elec_24) + (thms * coef_gas) + (mlbs * coef_steam) + (gals * coef_oil)
            calc_ghg_30 = (kwh * coef_elec_30) + (thms * coef_gas) + (mlbs * coef_steam) + (gals * coef_oil)
            
            # Determine GHG Values to use
            # If reported is missing (0), use calculated.
            if ghg_reported == 0:
                ghg_val_24 = calc_ghg_24
            else:
                ghg_val_24 = ghg_reported
                
            # For 2030, always use calculated 2030 value (or adjusted reported?)
            # Valid approach: If we used reported for 2024, adjust it by the delta of grid cleanup?
            # Simpler approach: Use calculated 2030 for consistency.
            ghg_val_30 = calc_ghg_30

            # Factors (kgCO2e/sf) - Limits
            # Default: Office (Group B)
            f24 = 8.46; f30 = 4.53; f40 = 1.40; f50 = 0.0
            
            if 'multifamily' in primary_use or 'residential' in primary_use:
                f24 = 6.75; f30 = 3.32; f40 = 1.00; f50 = 0.0 
            elif 'assembly' in primary_use or 'worship' in primary_use:
                f24 = 10.74; f30 = 5.26; f40 = 1.60; f50 = 0.0
            elif 'retail' in primary_use or 'store' in primary_use:
                 f24 = 11.81; f30 = 4.09; f40 = 1.30; f50 = 0.0
                 
            # Limits (kgCO2e -> Tons)
            limit_24 = (gfa * f24) / 1000
            limit_30 = (gfa * f30) / 1000
            limit_40 = (gfa * f40) / 1000
            limit_50 = (gfa * f50) / 1000
            
            # Penalties ($268/ton) - prevent negative penalties
            pen_24 = max(0, (ghg_val_24 - limit_24) * 268)
            pen_30 = max(0, (ghg_val_30 - limit_30) * 268)
            pen_40 = max(0, (ghg_val_30 - limit_40) * 268) # 2030-level emissions vs 2040 limit
            pen_50 = max(0, (ghg_val_30 - limit_50) * 268)

            # Construct Result Dict
            return {
                'ghg_intensity': (ghg_val_24 * 1000) / gfa if gfa else 0,
                '2024': {
                    'range': '2024-2029',
                    'limit_total_tons': limit_24,
                    'penalty': pen_24,
                    'status': 'Non-Compliant' if pen_24 > 0 else 'Compliant',
                    'ghg_val': ghg_val_24
                },
                '2030': {
                    'range': '2030-2034',
                    'limit_total_tons': limit_30,
                    'penalty': pen_30,
                    'status': 'Non-Compliant' if pen_30 > 0 else 'Compliant',
                    'ghg_val': ghg_val_30
                },
                 '2035': {
                    'range': '2035-2039',
                    'limit_total_tons': limit_30, # Same limit as 2030
                    'penalty': pen_30,
                    'status': 'Non-Compliant' if pen_30 > 0 else 'Compliant',
                    'ghg_val': ghg_val_30
                },
                '2040': {
                    'range': '2040-2049',
                    'limit_total_tons': limit_40,
                    'penalty': pen_40,
                    'status': 'Non-Compliant' if pen_40 > 0 else 'Compliant',
                    'ghg_val': ghg_val_30
                },
                '2050': {
                    'range': '2050-',
                    'limit_total_tons': limit_50,
                    'penalty': pen_50,
                    'status': 'Non-Compliant' if pen_50 > 0 else 'Compliant',
                    'ghg_val': ghg_val_30
                }
            }
        except Exception as e:
            print(f"Error calculating LL97: {e}")
            import traceback
            traceback.print_exc()
            return {}


    # ... imports ...
    def get_building_profile(self, identifier: str, id_type: str = 'bbl', research: bool = False) -> Dict[str, Any]:
        """
        Retrieves comprehensive building profile.
        id_type: 'bbl' or 'address'
        research: If True, uses AI to fill data gaps.
        
        Strategy:
        1. If identifier is Address, try to resolve to BBL using both datasets.
        2. Once BBL is known, fetch complete records from both datasets using BBL.
        """
        ll84_data = pd.DataFrame()
        ll87_data = pd.DataFrame()
        resolved_bbl = None
        
        if id_type == 'bbl':
            resolved_bbl = identifier
        elif id_type == 'address':
            norm_addr = normalize_address(identifier)
            print(f"DEBUG: Searching for Address '{norm_addr}' to resolve BBL...")
            
            # 1a. Geoclient Lookup
            if self.subscription_key or (self.app_id and self.app_key):
                from nyc_energy_agent.utils import resolve_address_to_bbl
                api_bbl = resolve_address_to_bbl(identifier, app_id=self.app_id, app_key=self.app_key, subscription_key=self.subscription_key)
                if api_bbl:
                    resolved_bbl = str(api_bbl).strip()
                    print(f"DEBUG: Geoclient API resolved to BBL '{resolved_bbl}'")

            # 1b. Fallback (or if API failed): Search data files
            if not resolved_bbl:
                print(f"DEBUG: Searching local files for Address '{norm_addr}'...")
                # search both to find a BBL
                ll84_temp = self.ll84_loader.get_by_address(norm_addr)
                ll87_temp = self.ll87_loader.get_by_address(norm_addr)
                
                # Extract BBL from LL84 if found
                if not ll84_temp.empty:
                    # Try standard keys or normalized keys
                    unified_temp = self.unify_data(ll84_temp, pd.DataFrame())
                    if unified_temp['bbl']:
                        resolved_bbl = unified_temp['bbl']
                        print(f"DEBUG: Resolved BBL {resolved_bbl} from LL84 data.")

                # Extract BBL from LL87 if found (and not yet resolved)
                if not resolved_bbl and not ll87_temp.empty:
                     unified_temp = self.unify_data(pd.DataFrame(), ll87_temp)
                     if unified_temp['bbl']:
                         resolved_bbl = unified_temp['bbl']
                         print(f"DEBUG: Resolved BBL {resolved_bbl} from LL87 data.")

        # If we have a BBL (either passed in or resolved), perform the Master Join
        if resolved_bbl:
            print(f"DEBUG: Fetching married datasets for BBL {resolved_bbl}...")
            ll84_data = self.ll84_loader.get_by_bbl(resolved_bbl)
            ll87_data = self.ll87_loader.get_by_bbl(resolved_bbl)
        elif id_type == 'address': 
            # Fallback: If address match failed to yield a BBL (unlikely if data exists), 
            # return the partial data we found by address search
            print("DEBUG: Could not resolve BBL. Returning data found by address match only.")
            ll84_data = self.ll84_loader.get_by_address(normalize_address(identifier))
            ll87_data = self.ll87_loader.get_by_address(normalize_address(identifier))

        # Unify
        unified_profile = self.unify_data(ll84_data, ll87_data)
        
        # AI Research Step
        if research:
            try:
                from nyc_energy_agent.researcher import BuildingResearcher
                print("DEBUG: Starting AI Research to fill gaps...")
                researcher = BuildingResearcher()
                # We pass the full profile struct
                profile_shim = {'unified': unified_profile} 
                profile_shim = researcher.fill_gaps(profile_shim)
                unified_profile = profile_shim['unified']
            except ImportError:
                print("Warning: could not import researcher module.")
            except Exception as e:
                print(f"Error during AI Research: {e}")

        return {
            'raw_ll84': ll84_data,
            'raw_ll87': ll87_data,
            'unified': unified_profile,
            'identifier': identifier,
            'id_type': id_type,
            'resolved_bbl': resolved_bbl
        }

    def generate_roadmap(self, profile: Dict[str, Any]) -> str:
        """
        Generates a comprehensive 'Building Discovery Report' for Fischer Energy Partners.
        Target length: 3-4 pages of detailed analysis.
        """
        data = profile['unified']
        raw_ll87 = profile.get('raw_ll87', pd.DataFrame())
        
        # -- Helpers --
        def s(key, default='-'): 
            val = data.get(key)
            return str(val) if val is not None and str(val) not in ['0', 'nan', 'None'] else default
        
        def f(key, fmt="{:,.1f}", default='N/A'):
             val = data.get(key)
             if isinstance(val, (int, float)) and val != 0:
                 return fmt.format(val)
             return default
             
        def pct(val):
            return (val / total_kbtu * 100) if total_kbtu > 0 else 0

        # -- Data Extraction --
        prop_name = s('property_name', 'Unknown Property')
        address = s('address', 'Unknown Address')
        bbl = s('bbl', 'Unknown')
        _bin = s('bin', 'Unknown')
        year_built = s('year_built', 'Unknown')
        gfa = s('dof_gross_floor_area', '0')
        primary_use = s('property_use_type', 'Unknown')
        occupancy = s('occupancy', 'Unknown')
        
        bldg_count = s('building_count', '1')
        stories = s('story_count', 'Unknown')
        
        # Financials (User Rates)
        elec_kbtu = data.get('electricity_kbtu') or 0
        gas_kbtu = data.get('natural_gas_kbtu') or 0
        steam_kbtu = data.get('district_steam_kbtu') or 0
        oil_kbtu = data.get('fuel_oil_kbtu') or 0
        total_kbtu = elec_kbtu + gas_kbtu + steam_kbtu + oil_kbtu
        
        cost_elec = (elec_kbtu / 3.412) * 0.22
        cost_gas = (gas_kbtu / 100) * 1.00
        cost_steam = (steam_kbtu / 1194) * 35.00
        cost_oil = (oil_kbtu / 138) * 4.00
        total_cost = cost_elec + cost_gas + cost_steam + cost_oil
        cost_sqft = total_cost / float(gfa) if gfa != '0' else 0
        
        # Extract ECMs from Raw LL87
        ecms = []
        seen_ecms = set()
        
        if not raw_ll87.empty:
            rec = raw_ll87.iloc[0]
            for p in range(1, 11): # Check up to 10 packages
                for e in range(1, 11): # Check up to 10 ecms
                    name_key = f'measurenamepackage{p}ecm{e}'
                    if name_key in rec and pd.notna(rec[name_key]):
                        m_name = rec[name_key]
                        m_status = rec.get(f'measurestatuspackage{p}ecm{e}', 'Proposed')
                        
                        # Cost is usually per package, but let's try to find per-ecm cost if available or fall back to package
                        # Note: LL87 schema usually has 'netmeasurecostpackageX' (package level).
                        # We use it, but if multiple ECMs exist in a package, they might share this cost?
                        # Or maybe we should only assign cost to the first one?
                        # For now, we assign to all, but deduplication might filter distinct ones.
                        m_cost = rec.get(f'netmeasurecostpackage{p}', 0)
                        
                        # Handle potential Series/Object if duplicate cols exist (though data_loader handles this)
                        if isinstance(m_cost, (pd.Series, list)):
                            m_cost = m_cost.iloc[0] if isinstance(m_cost, pd.Series) else m_cost[0]

                        try:
                           norm_cost = float(m_cost)
                        except:
                           norm_cost = 0.0
                           
                        # Aggressive name normalization
                        import re
                        clean_name = re.sub(r'\s+', ' ', str(m_name).strip().lower())
                        
                        # Deduplication Signature (Name Only as requested to "void duplicates")
                        sig = clean_name
                        
                        if sig not in seen_ecms:
                            ecms.append({
                                'name': m_name,
                                'status': m_status,
                                'cost': m_cost, 
                                'savings_elec': rec.get(f'annualfuel1annualenergyandcostsavingsenergytypepackage{p}', ''),
                            })
                            seen_ecms.add(sig)
                        
                        # DO NOT BREAK here. We want to check ecm2, ecm3, etc. for the same package.
                        # break 

        # -- REPORT GENERATION --
        r = []
        r.append(f"# Fischer Energy | Building Discovery Report: {address}\n")
        r.append(f"**Date**: {datetime.now().strftime('%B %d, %Y')}")
        r.append(f"**BBL**: {bbl} | **BIN**: {_bin}")
        
        # 1. Executive Summary
        r.append("\n## 1. Executive Summary")
        
        # Story logic
        story_text = ""
        if stories not in ['Unknown', '0', 0, 'nan', None]:
            story_text = f"**{stories}-story**, "
            
        r.append(f"**{prop_name}** is a {story_text}**{int(float(str(gfa))):,} sq. ft.** commercial asset located in Manhattan.")
        r.append(f"Completed in **{year_built}**, the building operates primarily as **{primary_use}**.")
        r.append(f"\nOur preliminary engineering analysis identifies **${total_cost:,.0f}** in annual energy spend, equating to **${cost_sqft:.2f}/sq. ft.**.")
        r.append(f"The building has an Energy Star Score of **{s('energy_star_score', 'N/A')}**, indicating it performs better than {(int(float(s('energy_star_score', '0'))))}% of its peers.")
        r.append("\n> [!NOTE]\n> This report synthesizes public benchmarking and audit data to provide a directional roadmap for decarbonization and efficiency upgrades.")
        
        # 2. Detailed Asset Specifications
        r.append("\n## 2. Detailed Asset Specifications")
        r.append("| Attribute | Detail | Attribute | Detail |")
        r.append("| :--- | :--- | :--- | :--- |")
        r.append(f"| **Address** | {address} | **Year Built** | {year_built} |")
        r.append(f"| **Gross Floor Area** | {gfa} sf | **Stories** | {stories} |")
        r.append(f"| **Primary Use** | {primary_use} | **Occupancy** | {occupancy}% |")
        r.append(f"| **Building Count** | {bldg_count} | **Metered Areas** | Whole Building |")
        r.append(f"| **LPC Status** | Verification Req. | **Tax Class** | 4 |")

        # 3. Energy Systems Narrative
        r.append("\n## 3. Building Systems Narrative")
        r.append("The following system descriptions are inferred based on the building's vintage, typology, and utility usage profile. On-site verification is recommended to confirm specific equipment models and conditions.")
        
        r.append("### Thermal Envelope")
        r.append(f"Typical of {year_built} construction, the building envelope likely consists of masonry curtain walls with single or double-pane glazing. Infiltration rates are estimated to be moderate. The lack of thermal breaks in window systems of this era often leads to significant perimeter heat loss.")
        
        r.append("\n### Heating & Cooling Plants")
        if steam_kbtu > 0:
            r.append(f"**Heating**: The facility relies on **ConEd District Steam**. Steam enters via a high-pressure station and is typically reduced for distribution to perimeter radiators and air handling unit (AHU) coils.")
            r.append(" * **Engineering Insight**: Steam dependency is the primary driver of carbon intensity. Immediate focus should be on steam trap maintenance and insulation integrity.")
        else:
             r.append("**Heating**: Gas-fired hydronic boilers provide hot water to perimeter induction units and VAV reheat coils.")
             
        r.append(f"\n**Cooling**: Cooling is provided by water-cooled centrifugal electric chillers located in the mechanical penthouse. Condenser water is heat-rejected via cooling towers.")
        # Retrofit context based on age
        try:
             year_int = int(str(year_built).replace(',',''))
             if year_int < 1960:
                  r.append(" * **Retrofit Context**: Buildings of this vintage often have oversized chillers. Installing Variable Frequency Drives (VFDs) on pumps and tower fans is a high-value measure.")
        except (ValueError, TypeError):
             pass

        r.append("\n### Distribution & Ventilation")
        r.append("Air distribution is handled by a VAV (Variable Air Volume) system with terminal reheat. Ventilation is provided by dedicated Outdoor Air Systems (DOAS) or mixed-air AHUs.")
        r.append(" * **Controls**: Existing pneumatic controls should be upgraded to DDC (Direct Digital Control) to enable advanced strategies like Static Pressure Reset and Optimal Start/Stop.")

        # 4. Energy Analysis
        r.append("\n## 4. Energy & Financial Analysis")
        r.append("### Annual Energy Spend Profile")
        r.append(f"Based on consumption data and standardized rates ($0.22/kWh, $35/Mlb Steam, $1.00/Therm Gas), the estimated operational spend is **${total_cost:,.0f}**.")
        
        # 4a. Energy Consumption Mix (kBtu)
        r.append("\n### Energy Consumption Profile (kBtu)")
        r.append("| Utility | Consumption (kBtu) | % Mix |")
        r.append("| :--- | :--- | :--- |")
        
        # Calculate totals for percentage
        total_kbtu_safe = total_kbtu if total_kbtu > 0 else 1
        
        # Rows
        if elec_kbtu > 0:
            pct = (elec_kbtu / total_kbtu_safe) * 100
            r.append(f"| **Electricity** | {elec_kbtu:,.0f} | {pct:.1f}% |")
        if steam_kbtu > 0:
            pct = (steam_kbtu / total_kbtu_safe) * 100
            r.append(f"| **District Steam** | {steam_kbtu:,.0f} | {pct:.1f}% |")
        if gas_kbtu > 0:
            pct = (gas_kbtu / total_kbtu_safe) * 100
            r.append(f"| **Natural Gas** | {gas_kbtu:,.0f} | {pct:.1f}% |")
        if oil_kbtu > 0:
            pct = (oil_kbtu / total_kbtu_safe) * 100
            r.append(f"| **Fuel Oil** | {oil_kbtu:,.0f} | {pct:.1f}% |")
            
        r.append(f"| **Totals** | **{total_kbtu:,.0f}** | **100%** |")

        # 4b. Financial Spend Profile
        r.append("\n### Financial Spend Profile")
        r.append("| Utility | Consumer Units | Unit | Est. Annual Cost | Cost/SF |")
        r.append("| :--- | :--- | :--- | :--- | :--- |")
        
        # Ensure gfa_float is defined for use here
        gfa_float = float(gfa.replace(',','')) if gfa and gfa != '0' else 0.0

        if elec_kbtu > 0:
            kwh = elec_kbtu / 3.412
            c = kwh * 0.22
            csf = c / gfa_float if gfa_float else 0
            r.append(f"| **Electricity** | {kwh:,.0f} | kWh | ${c:,.0f} | ${csf:.2f} |")
            
        if steam_kbtu > 0:
            mlb = steam_kbtu / 1194
            c = mlb * 35
            csf = c / gfa_float if gfa_float else 0
            r.append(f"| **District Steam** | {mlb:,.0f} | Mlbs | ${c:,.0f} | ${csf:.2f} |")
            
        if gas_kbtu > 0:
            thm = gas_kbtu / 100
            c = thm * 1.00
            csf = c / gfa_float if gfa_float else 0
            r.append(f"| **Natural Gas** | {thm:,.0f} | Therms | ${c:,.0f} | ${csf:.2f} |")
            
        if oil_kbtu > 0:
            gal = oil_kbtu / 138
            c = gal * 4.00
            csf = c / gfa_float if gfa_float else 0
            r.append(f"| **Fuel Oil** | {gal:,.0f} | Gal | ${c:,.0f} | ${csf:.2f} |")

        r.append(f"| **Totals** | - | - | **${total_cost:,.0f}** | **${cost_sqft:.2f}** |")

        # 5. Local Law 97 Analysis(Expanded)
        # -- LL97 / GHG INTENSITY Analysis --
        limit_2024 = 0; limit_2030 = 0; limit_2035 = 0; limit_2040 = 0; limit_2050 = 0
        penalty_2024 = 0; penalty_2030 = 0; penalty_2035 = 0; penalty_2040 = 0; penalty_2050 = 0
        status_2024 = "Unknown"; status_2030 = "Unknown"; status_2035 = "Unknown"; status_2040 = "Unknown"; status_2050 = "Unknown"
        
        limit_intensity_24 = 0; limit_intensity_30 = 0; limit_intensity_40 = 0; limit_intensity_50 = 0
        
        try:
             gfa_float = float(gfa.replace(',',''))
             
             # Factors (Office B default)
             f24 = 8.46; f30 = 4.53; f40 = 1.40; f50 = 0.0
             limit_type = "Office (Group B)"
             
             if 'multifamily' in primary_use.lower() or 'residential' in primary_use.lower():
                 f24 = 6.75; f30 = 3.32; f40 = 1.00; f50 = 0.0
                 limit_type = "Residential (Group R-2)"
             elif 'assembly' in primary_use.lower() or 'worship' in primary_use.lower():
                 f24 = 10.74; f30 = 5.26; f40 = 1.60; f50 = 0.0
                 limit_type = "Assembly (Group A)"
             elif 'retail' in primary_use.lower() or 'store' in primary_use.lower():
                  f24 = 11.81; f30 = 4.09; f40 = 1.30; f50 = 0.0
                  limit_type = "Mercantile (Group M)"
             
             limit_intensity_24 = f24
             limit_intensity_30 = f30
             limit_intensity_35 = f30 # Same as 2030
             limit_intensity_40 = f40
             limit_intensity_50 = f50

             limit_2024 = (gfa_float * f24) / 1000 
             limit_2030 = (gfa_float * f30) / 1000
             limit_2035 = (gfa_float * f30) / 1000
             limit_2040 = (gfa_float * f40) / 1000
             limit_2050 = (gfa_float * f50) / 1000
             
             # GHG Calculation with Fallback
             ghg_val_24 = data.get('ghg_emissions') or 0
             
             # Calculate raw energy components for custom emission factors
             # If reported ghg is 0, we MUST calculate it.
             # Even if reported ghg is > 0, we can't easily "adjust" it for 2030 without knowing the mix.
             # So we will ALWAYS calculate the component-based emissions for the projection.
             
             # Energy Units
             kwh = elec_kbtu / 3.412
             thms = gas_kbtu / 100
             mlbs = steam_kbtu / 1194
             gals = oil_kbtu / 138
             
             # Coefficients (tCO2e per unit)
             # 2024-2029
             coef_elec_24 = 0.000288962
             coef_gas = 0.005311
             coef_steam = 0.04493
             coef_oil = 0.01021 # #2 oil
             
             # 2030-2034 (Grid Decarbonization)
             coef_elec_30 = 0.000145
             
             calc_ghg_24 = (kwh * coef_elec_24) + (thms * coef_gas) + (mlbs * coef_steam) + (gals * coef_oil)
             calc_ghg_30 = (kwh * coef_elec_30) + (thms * coef_gas) + (mlbs * coef_steam) + (gals * coef_oil)
             
             # If reported GHG is available and non-zero, use it for 2024, but rely on calculated for 2030 projection relative delta
             # Or just use calculated for consistency in projection?
             # Let's use calculated if reported is missing.
             if ghg_val_24 == 0:
                 ghg_val_24 = calc_ghg_24
             
             # For 2030, we must use the calculated one because the reported one is static 2024 data
             ghg_val_30 = calc_ghg_30
             
             # Update Intensity
             ghg_intensity = (ghg_val_24 * 1000) / gfa_float if gfa_float else 0
             
             # Penalties (Using appropriate GHG val for the period)
             penalty_2024 = max(0, (ghg_val_24 - limit_2024) * 268)
             penalty_2030 = max(0, (ghg_val_30 - limit_2030) * 268)
             penalty_2035 = max(0, (ghg_val_30 - limit_2035) * 268) # 2035 limit is same as 2030, emissions assume same
             penalty_2040 = max(0, (ghg_val_30 - limit_2040) * 268)
             penalty_2050 = max(0, (ghg_val_30 - limit_2050) * 268)
             
             status_2024 = "Non-Compliant" if penalty_2024 > 0 else "Compliant"
             status_2030 = "Non-Compliant" if penalty_2030 > 0 else "Compliant"
             status_2035 = "Non-Compliant" if penalty_2035 > 0 else "Compliant"
             status_2040 = "Non-Compliant" if penalty_2040 > 0 else "Compliant"
             status_2050 = "Non-Compliant" if penalty_2050 > 0 else "Compliant"
             
             ll97_dict = {
                 '2024': {'limit_intensity': f24, 'limit_total_tons': limit_2024, 'penalty': penalty_2024, 'status': status_2024, 'ghg_val': ghg_val_24},
                 '2030': {'limit_intensity': f30, 'limit_total_tons': limit_2030, 'penalty': penalty_2030, 'status': status_2030, 'ghg_val': ghg_val_30},
                 '2035': {'limit_intensity': f30, 'limit_total_tons': limit_2035, 'penalty': penalty_2035, 'status': status_2035, 'ghg_val': ghg_val_30},
                 '2040': {'limit_intensity': f40, 'limit_total_tons': limit_2040, 'penalty': penalty_2040, 'status': status_2040, 'ghg_val': ghg_val_30},
                 '2050': {'limit_intensity': f50, 'limit_total_tons': limit_2050, 'penalty': penalty_2050, 'status': status_2050, 'ghg_val': ghg_val_30}
             }
             
             # CRITICAL: Update the profile object so the frontend gets these calculated values
             profile['ll97'] = ll97_dict

        except Exception as e:
             print(f"Error calculating LL97 Report: {e}")
             pass

        r.append("\n## 5. Local Law 97 Carbon Liability")
        r.append(f"**Limit Category**: {limit_type}")
        r.append(f"**Current GHG Intensity**: {ghg_intensity:.2f} kgCO2e/sf")
        if data.get('ghg_emissions') == 0 and total_kbtu > 0:
            r.append("*(GHG Estimated from fuel inputs due to missing reported emissions data)*")
        
        r.append("\n| Period | Cost Limit (kg/sf) | Limit (tCO2e) | Emissions (tCO2e) | Status | Est. Penalty |")
        r.append("| :--- | :--- | :--- | :--- | :--- | :--- |")
        r.append(f"| 2024-2029 | {limit_intensity_24:.2f} | {limit_2024:,.0f} | {ghg_val_24:,.0f} | **{status_2024}** | ${penalty_2024:,.0f} |")
        r.append(f"| 2030-2034 | {limit_intensity_30:.2f} | {limit_2030:,.0f} | {ghg_val_30:,.0f} | **{status_2030}** | ${penalty_2030:,.0f} |")
        r.append(f"| 2035-2039 | {limit_intensity_35:.2f} | {limit_2035:,.0f} | {ghg_val_30:,.0f} | **{status_2035}** | ${penalty_2035:,.0f} |")
        r.append(f"| 2040-2049 | {limit_intensity_40:.2f} | {limit_2040:,.0f} | {ghg_val_30:,.0f} | **{status_2040}** | ${penalty_2040:,.0f} |")
        r.append(f"| 2050- | {limit_intensity_50:.2f} | {limit_2050:,.0f} | {ghg_val_30:,.0f} | **{status_2050}** | ${penalty_2050:,.0f} |")

        # 6. Proposed Capital Measures (LL87)
        r.append("\n## 6. Proposed Capital Measures (Iterated from Audit)")
        r.append("The following Energy Conservation Measures (ECMs) were identified in the most recent Local Law 87 Audit. Costs and savings are estimates derived from standard engineering practices.")
        
        if ecms:
            r.append("\n| Measure Description | Status | Est. Cost (pkg) | Recommendation |")
            r.append("| :--- | :--- | :--- | :--- |")
            for e in ecms:
                # Deduplicate check one last time? No, rely on extraction logic.
                cost_str = f"${float(e['cost']):,.0f}" if e['cost'] and str(e['cost']) not in ['0','nan','-'] else '-'
                r.append(f"| {e['name']} | {e['status']} | {cost_str} | Evaluate w/ Engineering Team |")
        else:
             r.append("\n**Note**: No specific Energy Conservation Measures (ECMs) were reported in the specific Local Law 87 public dataset for this property. This can occur if the audit was filed under a different BBL or if detailed measures were not digitized in the public record.")

        return "\n".join(r)
