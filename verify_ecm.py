import sys
import os
import json
import pandas as pd

# Add current dir to path
sys.path.append(os.getcwd())

from nyc_energy_agent.agent import EnergyAgent

def verify():
    print("Initializing Agent...")
    # Use known paths
    ll84 = "data/NYC_Building_Energy_and_Water_Data_Disclosure_for_Local_Law_84_2023_to_Present_(Data_for_Calendar_Year_2022-Present)_20251222.xlsx"
    ll87 = "data/LL87_2019-2024.xlsx"
    
    agent = EnergyAgent(ll84_file=ll84, ll87_file=ll87)
    
    # Test BBL with known LL87 data (from inspect_ll87_deep.py) -> 1012600001 (530 5th Ave)
    bbl = "1012600001" 
    print(f"Fetching profile for {bbl}...")
    
    profile = agent.get_building_profile(bbl, 'bbl')
    unified = profile.get('unified', {})
    
    # Check LL97 Expanded Years
    print("\n--- LL97 Verification ---")
    ll97 = unified.get('ll97', {})
    years = ['2024', '2030', '2035', '2040', '2050']
    missing = [y for y in years if y not in ll97]
    if missing:
        print(f"FAILED: Missing LL97 years: {missing}")
    else:
        print("SUCCESS: All LL97 years present.")
        for y in years:
            d = ll97[y]
            print(f"  {y}: Limit={d.get('limit_total_tons'):.1f}, Penalty=${d.get('penalty'):.2f}")

    # Check ECMs
    print("\n--- ECM Verification ---")
    ecms = unified.get('ecms', [])
    if ecms:
        print(f"SUCCESS: Found {len(ecms)} ECMs.")
        for e in ecms[:3]: # Show first 3
            print(f"  - {e['name']} (Cost: ${e['cost']}, Status: {e['status']})")
    else:
        print("WARNING: No ECMs found. (Verify if this BBL actually has them in the source file)")

if __name__ == "__main__":
    verify()
