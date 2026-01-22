import pandas as pd
import os

def inspect_fast():
    ll84_path = "data/NYC_Building_Energy_and_Water_Data_Disclosure_for_Local_Law_84_2023_to_Present_(Data_for_Calendar_Year_2022-Present)_20251222.xlsx"
    print("Loading LL84 (First 100 rows to find cols)...")
    df_head = pd.read_excel(ll84_path, nrows=100)
    
    # Identify story column
    cols = [c for c in df_head.columns if 'floor' in c.lower() or 'stor' in c.lower()]
    print(f"Potential columns: {cols}")
    
    # Now find the record
    # We can't iterate efficiently without loading, but we can try reading specific cols if we knew them.
    # Actually, looking at the previous output "Unknown-story" -> `data.get('story_count')`
    # In agent.py: unified['story_count'] = get_val(first_audit, ['number_of_floors', 'numberoffloors']) (FROM LL87)
    
    # IT IS NOT CHECKING LL84 FOR STORIES. That is the bug.
    # I should update agent.py to also look into LL84 for story count.
    
    # Let's confirm LL84 has it.
    print("Checking if LL84 has 'Number of Buildings' or similar...")
    # 'Number of Buildings - Self-reported' usually exists. Stories might not.
    
    # Let's read column names fully first.
    pass

if __name__ == "__main__":
    inspect_fast()
