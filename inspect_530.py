import pandas as pd
from nyc_energy_agent.agent import EnergyAgent

# Initialize agent with local files
ll84_path = "data/NYC_Building_Energy_and_Water_Data_Disclosure_for_Local_Law_84_2023_to_Present_(Data_for_Calendar_Year_2022-Present)_20251222.xlsx"
ll87_path = "data/LL87_2019-2024.xlsx"
agent = EnergyAgent(ll84_file=ll84_path, ll87_file=ll87_path)

# Fetch data for 530 5th Ave
# BBL: 1012600001
profile = agent.get_building_profile("1012600001", id_type='bbl')

data = profile['raw_ll84'].iloc[0]
print("--- Non-Empty LL84 Fields ---")
for col, val in data.items():
    if pd.notna(val) and str(val).strip() != '':
        # Print only potentially interesting columns
        if any(x in col for x in ['use', 'fuel', 'steam', 'gas', 'oil', 'water', 'emissions', 'median', 'score']):
            print(f"{col}: {val}")

print("\n--- LL87 Fields ---")
if not profile['raw_ll87'].empty:
    print(profile['raw_ll87'].iloc[0].to_dict())
else:
    print("No LL87 data found via BBL match.")
