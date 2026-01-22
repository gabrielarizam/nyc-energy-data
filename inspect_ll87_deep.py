import pandas as pd
from nyc_energy_agent.agent import EnergyAgent

# Initialize agent with local files
ll84_path = "data/NYC_Building_Energy_and_Water_Data_Disclosure_for_Local_Law_84_2023_to_Present_(Data_for_Calendar_Year_2022-Present)_20251222.xlsx"
ll87_path = "data/LL87_2019-2024.xlsx"
agent = EnergyAgent(ll84_file=ll84_path, ll87_file=ll87_path)

# Fetch data for 530 5th Ave
# BBL: 1012600001
profile = agent.get_building_profile("1012600001", id_type='bbl')

print("\n--- LL87 Full Record Analysis ---")
if not profile['raw_ll87'].empty:
    record = profile['raw_ll87'].iloc[0]
    # Filter for relevant keys to avoid massive output
    relevant_keys = [k for k in record.keys() if 'description' in k.lower() or 'measure' in k.lower() or 'ecm' in k.lower()]
    
    for k in sorted(relevant_keys):
        val = record[k]
        if pd.notna(val) and str(val).strip():
             print(f"{k}: {val}")
else:
    print("No LL87 data found via BBL match.")
