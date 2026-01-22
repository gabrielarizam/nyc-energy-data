import pandas as pd
from nyc_energy_agent.agent import EnergyAgent

# Initialize agent with local files (paths from previous turn)
ll84_path = "data/NYC_Building_Energy_and_Water_Data_Disclosure_for_Local_Law_84_2023_to_Present_(Data_for_Calendar_Year_2022-Present)_20251222.xlsx"
ll87_path = "data/LL87_2019-2024.xlsx"
agent = EnergyAgent(ll84_file=ll84_path, ll87_file=ll87_path)

# Fetch data for 55 Water St
# BBL: 1000030001
profile = agent.get_building_profile("1000030001", id_type='bbl')

print("LL84 Columns:", profile['raw_ll84'].columns.tolist())
print("-" * 50)
print("LL87 Columns:", profile['raw_ll87'].columns.tolist())
print("-" * 50)
print("LL84 Data Sample:", profile['raw_ll84'].iloc[0].to_dict())
