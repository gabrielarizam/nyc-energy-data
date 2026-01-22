import os
import sys
from nyc_energy_agent.agent import EnergyAgent
from nyc_energy_agent.utils import format_bbl

# Setup paths (same as server.py)
LL84_FILE = "data/NYC_Building_Energy_and_Water_Data_Disclosure_for_Local_Law_84_2023_to_Present_(Data_for_Calendar_Year_2022-Present)_20251222.xlsx"
LL87_FILE = "data/LL87_2019-2024.xlsx"

print("Initializing Agent...")
agent = EnergyAgent(ll84_file=LL84_FILE, ll87_file=LL87_FILE)

TARGET = "55 Water" # Or use BBL if known "1000320001"
print(f"Fetching profile for '{TARGET}'...")

profile = agent.get_building_profile(TARGET, 'address')
unified = profile.get('unified', {})

print("-" * 30)
print("DEBUG: UNIFIED KEYS (Snippet)")
keys = list(unified.keys())
# Filter for 'kbtu' to see what we have
kbtu_keys = [k for k in keys if 'kbtu' in str(k).lower()]
for k in kbtu_keys:
    print(f"Key: {k} | Val: {unified[k]}")

# Check specifically for normalized electricity
print(f"Direct check 'electricityusegridpurchasekbtu': {unified.get('electricityusegridpurchasekbtu')}")

print("-" * 30)
print("DEBUG: LL97 DICT RESULTS")
ll97 = profile.get('ll97', {})
if not ll97:
    print("NO LL97 DICT FOUND!")
else:
    for year, data in ll97.items():
        if isinstance(data, dict):
            print(f"{year}: Emissions={data.get('ghg_val')} Limit={data.get('limit_total_tons')}")

print("-" * 30)
print("DEBUG: ECMs")
if 'ecms' in unified:
    for e in unified['ecms']:
        print(f"ECM: {e['name']} | Cost: {e['cost']}")
else:
    print("No 'ecms' key in unified profile.")
