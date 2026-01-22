import sys
import os
import pandas as pd
sys.path.append(os.getcwd())
from nyc_energy_agent.agent import EnergyAgent
from nyc_energy_agent.data_loader import DataLoader

def inspect_32_old_slip():
    # Load LL84 directly to inspect raw columns for Story info
    ll84_path = "data/NYC_Building_Energy_and_Water_Data_Disclosure_for_Local_Law_84_2023_to_Present_(Data_for_Calendar_Year_2022-Present)_20251222.xlsx"
    loader = DataLoader(ll84_path)
    
    bbl = "1000350001"
    print(f"--- Inspecting LL84 for {bbl} ---")
    
    # Try to find records
    # loader.local_data is already loaded and normalized
    
    # Filter by BBL
    mask = loader.local_data.apply(lambda row: str(bbl) in str(row.values), axis=1)
    df = loader.local_data[mask]
    
    if not df.empty:
        rec = df.iloc[0]
        print("Found Record match via brute scan:")
        # Print keys that might contain "floor" or "story"
        for k, v in rec.items():
            if 'stor' in str(k) or 'floor' in str(k) or 'height' in str(k):
                print(f"  {k}: {v}")
    else:
        print("No match in LL84 via brute scan.")

    # LL87 Check
    ll87_path = "data/LL87_2019-2024.xlsx"
    loader87 = DataLoader(ll87_path)
    mask87 = loader87.local_data.apply(lambda row: str(bbl) in str(row.values), axis=1)
    df87 = loader87.local_data[mask87]
    
    if not df87.empty:
        rec = df87.iloc[0]
        print("\nFound LL87 Record:")
        for k, v in rec.items():
            if 'stor' in str(k) or 'floor' in str(k):
                print(f"  {k}: {v}")
    else:
        print("\nNo match in LL87.")

if __name__ == "__main__":
    inspect_32_old_slip()
