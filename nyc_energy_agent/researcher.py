import os
import json
from typing import Dict, Any, List
from duckduckgo_search import DDGS
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

class BuildingResearcher:
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.client = None
        if self.api_key:
            self.client = OpenAI(api_key=self.api_key)
        else:
            print("Warning: OPENAI_API_KEY not found. AI features disabled.")

    def search_web(self, query: str, max_results: int = 5) -> str:
        """
        Performs a web search using DuckDuckGo and returns concatenated results.
        """
        print(f"DEBUG: Searching web for: '{query}'")
        try:
            # multiple attempts
            results = list(DDGS().text(query, max_results=max_results))
            if not results:
                 print("DEBUG: First search empty. Trying broader query...")
                 # simplified query
                 simple_query = " ".join(query.split()[:4]) 
                 results = list(DDGS().text(simple_query, max_results=max_results))

            context = ""
            if results:
                for res in results:
                    context += f"\n---\nTitle: {res.get('title')}\nURL: {res.get('href')}\nSnippet: {res.get('body')}\n"
            
            if not context:
                print("DEBUG: Search context is empty.")
                
            return context
        except Exception as e:
            print(f"Error during web search: {e}")
            return ""

    def synthesize_answer(self, address: str, field: str, context: str) -> str:
        """
        Uses LLM to extract the specific field value from the search context.
        """
        if not self.client or not context:
            return None

        prompt = f"""
        You are a building data researcher. 
        I need to find the specific '{field}' for the building at '{address}'.
        
        Here are some search results:
        {context}

        Task:
        - Identify the {field} (e.g., number of stories, heating system type, cooling system, archive year).
        - If found, return ONLY the value (concise).
        - If NOT found based *strictly* on the text provided, return 'Unknown'.
        - Do not guess.
        """

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a helpful and precise research assistant."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.0
            )
            val = response.choices[0].message.content.strip()
            if "unknown" in val.lower():
                return None
            return val
        except Exception as e:
            print(f"Error during LLM synthesis: {e}")
            return None

    def fill_gaps(self, profile: Dict[str, Any]) -> Dict[str, Any]:
        """
        Identifies missing fields in the profile and attempts to fill them via research.
        """
        unified = profile.get('unified', {})
        address = unified.get('address')
        if not address:
            return profile

        # Fields to check. 
        # We focus on the big ones often missing in LL84:
        # - Heating System Type
        # - Cooling System Type
        # - Number of Stories (if 0 or unknown)
        # - Year Built (if unknown)
        
        fields_to_research = []
        
        # Check Stories
        stories = str(unified.get('story_count', ''))
        if not stories or stories == '0' or stories.lower() == 'unknown':
            fields_to_research.append(('story_count', 'number of stories'))

        # Check Year Built
        year = str(unified.get('year_built', ''))
        if not year or year == '0' or year.lower() == 'unknown':
            fields_to_research.append(('year_built', 'year built'))

        # Strategy: If vague heating/cooling data, try to clarify
        # (This is harder to auto-detect "vagueness", but we can look for Empty)
        
        # NOTE: For now, let's just stick to Story/Year/Architect/History for "Discovery"
        # The prompt asked for "filling up the holes".
        
        # Let's add specific ones users care about:
        fields_to_research.append(('architect', 'architect'))
        
        updated_unified = unified.copy()
        
        for key, query_topic in fields_to_research:
            print(f"DEBUG: Auto-filling gap for {key}...")
            context = self.search_web(f"{address} NYC {query_topic}")
            if context:
                val = self.synthesize_answer(address, query_topic, context)
                if val:
                    print(f"DEBUG: Found {key} = {val}")
                    updated_unified[key] = val
                else:
                    print(f"DEBUG: Could not find {key}")
        
        profile['unified'] = updated_unified
        return profile
