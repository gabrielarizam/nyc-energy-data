import os
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional

# Import our existing agent
from nyc_energy_agent.agent import EnergyAgent
from nyc_energy_agent.utils import format_bbl

app = FastAPI(title="NYC Energy Agent API")

# Allow CORS for development convenience
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Agent (loads data once at startup)
# Note: In production, paths should be env vars or args. 
# We default to the known relative paths for this workspace.
LL84_FILE = "data/NYC_Building_Energy_and_Water_Data_Disclosure_for_Local_Law_84_2023_to_Present_(Data_for_Calendar_Year_2022-Present)_20251222.xlsx"
LL87_FILE = "data/LL87_2019-2024.xlsx"

# Check if files exist before loading to avoid crash on startup if strict paths fail
if not os.path.exists(LL84_FILE) or not os.path.exists(LL87_FILE):
    print("Warning: Data files not found at default paths. Agent may be empty.")

agent = EnergyAgent(
    ll84_file=LL84_FILE, 
    ll87_file=LL87_FILE,
    app_id=os.getenv("NYC_GEO_APP_ID"), 
    app_key=os.getenv("NYC_GEO_APP_KEY"),
    subscription_key=os.getenv("NYC_GEO_SUBSCRIPTION_KEY")
)

class AnalyzeRequest(BaseModel):
    bbl: Optional[str] = None
    address: Optional[str] = None

@app.get("/api/analyze")
async def analyze(query: Optional[str] = None, research: Optional[str] = "true"):
    if not query:
        raise HTTPException(status_code=400, detail="Must provide a query")
    
    do_research = research.lower() == 'true'

    try:
        # Smart Detection logic
        # If query is 10 digits and numeric -> BBL
        # Else -> Address
        is_bbl = query.strip().isdigit() and len(query.strip()) == 10
        
        profile = {}
        if is_bbl:
            clean_bbl = format_bbl(query)
            if not clean_bbl:
                 raise HTTPException(status_code=400, detail="Invalid BBL format")
            print(f"DEBUG: Detected BBL {clean_bbl}")
            profile = agent.get_building_profile(clean_bbl, 'bbl', research=do_research)
        else:
            print(f"DEBUG: Detected Address '{query}'")
            profile = agent.get_building_profile(query, 'address', research=do_research)
        
        if not profile or not profile.get('unified'):
             return {"error": "No data found for this location", "profile": {}, "report": ""}


        # Generate Report
        report_md = agent.generate_roadmap(profile)
        
        # Return structured data for charts + raw markdown for report
        return {
            "profile": profile.get("unified", {}),
            "report": report_md
        }
            
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"Error processing request: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Mount static files (Frontend)
# We assume a 'web' directory exists with index.html
if os.path.exists("web"):
    app.mount("/", StaticFiles(directory="web", html=True), name="static")
else:
    print("Warning: 'web' directory not found. Static files will not be served.")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
