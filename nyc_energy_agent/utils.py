import re
import requests
from typing import Optional

def normalize_address(address: str) -> str:
    """
    Basic address normalization to improve matching success 
    (e.g., 'Street' -> 'ST', 'Avenue' -> 'AVE').
    """
    if not address:
        return ""
        
    address = address.upper().strip()
    
    # Common suffix replacements
    replacements = {
        r'\bSTREET\b': 'ST',
        r'\bAVENUE\b': 'AVE',
        r'\bBOULEVARD\b': 'BLVD',
        r'\bPLACE\b': 'PL',
        r'\bROAD\b': 'RD',
        r'\bSQUARE\b': 'SQ',
        r'\bDRIVE\b': 'DR',
        r'\bCOURT\b': 'CT',
        r'\bLANE\b': 'LN',
        r'\bEAST\b': 'E',
        r'\bWEST\b': 'W',
        r'\bNORTH\b': 'N',
        r'\bSOUTH\b': 'S',
        r'\bPKWY\b': 'PARKWAY', 
    }
    
    for pattern, replacement in replacements.items():
        address = re.sub(pattern, replacement, address)
        
    # Remove excessive whitespace
    address = re.sub(r'\s+', ' ', address)
    
    return address

def format_bbl(bbl: str | int) -> str:
    """Ensures BBL is a 10-digit string."""
    try:
        if not bbl: return None
        return str(int(float(str(bbl)))).zfill(10) # Handle float strings like '100.0'
    except (ValueError, TypeError):
        return None

def resolve_address_to_bbl(address: str, app_id: str = None, app_key: str = None, subscription_key: str = None) -> Optional[str]:
    """
    Resolves an address to a BBL using the NYC Geoclient API.
    Supports both V1 (App ID/Key) and V2 (Subscription Key).
    """
    params = {'input': address}
    headers = {}
    
    if subscription_key:
        url = "https://api.nyc.gov/geo/geoclient/v2/search.json"
        headers['Ocp-Apim-Subscription-Key'] = subscription_key
    elif app_id and app_key:
        url = "https://api.nyc.gov/geo/geoclient/v1/search.json"
        params['app_id'] = app_id
        params['app_key'] = app_key
    else:
        print("Warning: Missing NYC Geoclient credentials (subscription_key or app_id+app_key).")
        return None

    try:
        response = requests.get(url, params=params, headers=headers)
        response.raise_for_status()
        data = response.json()
        
        results = data.get('results', [])
        if not results:
            return None
            
        first_match = results[0]
        
        # Check for direct BBL field or composed one
        if 'bbl' in first_match.get('response', {}):
            return first_match['response']['bbl']
        elif 'bbl' in first_match:
             return first_match['bbl']
             
        resp = first_match.get('response', {})
        if 'taxBlock' in resp and 'taxLot' in resp and 'boroughCode1In' in resp:
            # Reconstruct BBL
            boro = resp['boroughCode1In']
            block = resp['taxBlock'].zfill(5)
            lot = resp['taxLot'].zfill(4)
            return f"{boro}{block}{lot}"
            
        return None
        
    except Exception as e:
        print(f"Geoclient API Error: {e}")
        return None
