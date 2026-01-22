import os
import pandas as pd
from sodapy import Socrata
from typing import Optional, List, Dict
from dotenv import load_dotenv

load_dotenv()

# Constants
SOCRATA_DOMAIN = "data.cityofnewyork.us"
LL84_DATASET_ID = "5zyy-y8am" # 2023-Present
LL87_DATASET_ID = "au6c-jqvf" # Energy Audit Data

class DataLoader:
    def __init__(self, file_path: Optional[str] = None):
        self.app_token = os.getenv("SOCRATA_APP_TOKEN")
        self.client = Socrata(SOCRATA_DOMAIN, self.app_token)
        self.local_data = None
        if file_path:
            self.load_local_file(file_path)

    def load_local_file(self, file_path: str):
        """Loads data from a local CSV or Excel file."""
        try:
            if file_path.endswith('.csv'):
                self.local_data = pd.read_csv(file_path, dtype=str)
            elif file_path.endswith(('.xls', '.xlsx')):
                self.local_data = pd.read_excel(file_path, dtype=str)
            
            # Normalize column names: lowercase, replace spaces/hyphens with underscores, remove special chars
            if not self.local_data.empty:
                self.local_data.columns = (
                    self.local_data.columns
                    .str.lower()
                    .str.replace(r'[^a-z0-9]', '', regex=True) # Heavy normalization: only alphanumeric
                )
                
                # Deduplicate columns to prevent Series-return on scalar lookup
                self.local_data = self.local_data.loc[:, ~self.local_data.columns.duplicated()]
                
                print(f"Loaded {len(self.local_data)} records from {file_path}")
                # print(f"Columns: {self.local_data.columns.tolist()[:10]}") # Debug
        except Exception as e:
            print(f"Error loading local file {file_path}: {e}")
            self.local_data = pd.DataFrame()
        
    def _fetch_data(self, dataset_id: str, where_clause: str, limit: int = 1000) -> pd.DataFrame:
        try:
            results = self.client.get(dataset_id, where=where_clause, limit=limit)
            return pd.DataFrame.from_records(results)
        except Exception as e:
            print(f"Error fetching data from {dataset_id}: {e}")
            return pd.DataFrame()

class LL84Loader(DataLoader):
    def get_by_bbl(self, bbl: str) -> pd.DataFrame:
        """Fetches LL84 data for a specific BBL."""
        if self.local_data is not None:
            # Normalized search (only alphanumeric)
            # Common: 'bbl_10_digits' -> 'bbl10digits'
            possible_cols = ['bbl10digits', 'bbl', 'nycbbl', 'boroughblocklot', 'nycboroughblockandlotbbl', 'boroughblocklotbbl'] 
            col = next((c for c in possible_cols if c in self.local_data.columns), None)
            
            if col:
                return self.local_data[self.local_data[col] == str(bbl)]
            else:
                 print(f"Warning: Could not find BBL column in LL84 file. Available: {self.local_data.columns.tolist()[:10]}...")
                 return pd.DataFrame()

        # API Fallback
        where_query = f"bbl_10_digits = '{bbl}'"
        return self._fetch_data(LL84_DATASET_ID, where_query)

    def get_by_address(self, address: str) -> pd.DataFrame:
        """
        Fetches LL84 data by basic address matching. 
        """
        if self.local_data is not None:
             # Local Search
            possible_cols = ['address_1', 'address', 'property_address', 'address1', 'propertyname'] 
            col = next((c for c in possible_cols if c in self.local_data.columns), None)
            
            if col:
                 # Simple substring match
                 return self.local_data[self.local_data[col].astype(str).str.contains(address, case=False, na=False)]
            return pd.DataFrame()

        # API Fallback
        # Socrata SoQL 'like' query
        where_query = f"address_1 like '%{address.upper()}%'" 
        return self._fetch_data(LL84_DATASET_ID, where_query)

class LL87Loader(DataLoader):
    def get_by_bbl(self, bbl: str) -> pd.DataFrame:
        """Fetches LL87 audit data for a BBL."""
        if self.local_data is not None:
             possible_cols = ['bbl', 'boroughblocklot', 'nycbbl', 'boroughblocklotbbl']
             col = next((c for c in possible_cols if c in self.local_data.columns), None)
             if col:
                 return self.local_data[self.local_data[col] == str(bbl)]
             else:
                 print(f"Warning: Could not find BBL column in LL87 file. Available: {self.local_data.columns.tolist()[:10]}...")
                 return pd.DataFrame()

        # API Fallback
        where_query = f"bbl = '{bbl}'" # Note: field name might be different in LL87, checking schema is good practice.
        return self._fetch_data(LL87_DATASET_ID, where_query)

    def get_by_address(self, address: str) -> pd.DataFrame:
        """Fetches LL87 data by address."""
        if self.local_data is not None:
            possible_cols = ['address', 'premises_name', 'street_address']
            col = next((c for c in possible_cols if c in self.local_data.columns), None)
            if col:
                return self.local_data[self.local_data[col].str.contains(address, case=False, na=False)]
            return pd.DataFrame()

        # API Fallback
        where_query = f"address like '%{address.upper()}%'"
        return self._fetch_data(LL87_DATASET_ID, where_query)
