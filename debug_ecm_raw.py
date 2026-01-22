import pandas as pd
import os

LL87_FILE = 'data/LL87_2019-2024.xlsx'
BBL = 1000320001

print(f"Loading {LL87_FILE}...")
df = pd.read_excel(LL87_FILE)
print(f"Loaded {len(df)} records.")

# Normalize columns to match agent logic
print("Normalizing columns...")
df.columns = df.columns.str.lower().str.replace(r'[^a-z0-9]', '', regex=True)

# Search by BBL
BBL_STR = "1000320001"
print(f"Searching for BBL {BBL_STR}...")

# Find BBL column
bbl_col = next((c for c in df.columns if 'bbl' in c), None)
if not bbl_col:
    print("Could not find BBL column")
    exit()

recs = df[df[bbl_col].astype(str).str.replace(r'\.0$', '', regex=True) == BBL_STR]
print(f"Found {len(recs)} records for BBL {BBL_STR}")

for idx, row in recs.iterrows():
    print("="*30)
    print(f"Record Index: {idx}")
    # Inspect packages
    for p in range(1, 11):
        cost_key = f'netmeasurecostpackage{p}'
        cost_val = row.get(cost_key, 'N/A')
        print(f"  PKG {p} Cost: {cost_val}")
        for e in range(1, 11):
            name_key = f'measurenamepackage{p}ecm{e}'
            if name_key in row and pd.notna(row[name_key]):
                 print(f"    ECM {e}: {row[name_key]}")

print("-" * 50)
print("scanning packages...")

for p in range(1, 11):
    for e in range(1, 11):
        name_key = f'measurenamepackage{p}ecm{e}'
        cost_key = f'netmeasurecostpackage{p}' 
        # Note: Cost seems to be per PACKAGE in the code logic I saw? 
        # "cost = rec.get(f'netmeasurecostpackage{p}', 0)" -> This implies cost is for the whole package?
        # If so, multiple ECMs in a package share the cost?
        # But wait, my loop breaks after first ECM.
        
        if name_key in r and pd.notna(r[name_key]):
            m_name = r[name_key]
            m_cost = r.get(cost_key, 'N/A')
            print(f"PKG {p} ECM {e}: Name='{m_name}' Cost={m_cost}")
