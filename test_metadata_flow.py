import os
import json
from datetime import datetime
import httpx
from bs4 import BeautifulSoup
from ddgs import DDGS
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

def save_logo_metadata(folder_path: str, method: str, source: str):
    """Helper to save logo source metadata to a JSON file."""
    metadata_path = os.path.join(folder_path, "Metadata.json")
    metadata = {
        "logo_info": {
            "method": method,
            "source": source,
            "date_retrieved": datetime.now().isoformat()
        }
    }
    if os.path.exists(metadata_path):
        try:
            with open(metadata_path, "r", encoding="utf-8") as f:
                existing_data = json.load(f)
                existing_data.update(metadata)
                metadata = existing_data
        except: pass
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

def debug_metadata_flow(company_name, ticker, exchange, folder_path):
    print(f"--- Testing Metadata for {company_name} ---")
    os.makedirs(folder_path, exist_ok=True)
    headers = {'User-Agent': 'Mozilla/5.0'}
    
    # Simulate a successful download from companieslogo.com
    url = f"https://www.companieslogo.com/nvidia/logo/"
    save_logo_metadata(folder_path, "companieslogo.com", url)
    
    # Verify file
    meta_file = os.path.join(folder_path, "Metadata.json")
    if os.path.exists(meta_file):
        with open(meta_file, "r") as f:
            data = json.load(f)
            print(f"Metadata saved: {json.dumps(data, indent=2)}")
    else:
        print("Metadata file NOT found!")

if __name__ == "__main__":
    debug_metadata_flow("NVIDIA", "NVDA", "NASDAQ", "test_metadata/NVDA")
