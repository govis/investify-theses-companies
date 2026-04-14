import os
import httpx
from src.tools.profile_tools import search_and_download_logo
from dotenv import load_dotenv

load_dotenv()

def test_fallback():
    # These companies are smaller and might not be on companieslogo.com
    test_companies = [
        {"name": "Aclara Resources", "ticker": "ARA", "exchange": "TSX"},
        {"name": "Oreterra Metals", "ticker": "OTMC", "exchange": "TSXV"}
    ]
    
    for co in test_companies:
        folder = f"test_logos/{co['ticker']}"
        os.makedirs(folder, exist_ok=True)
        print(f"\n--- Testing logo for {co['name']} ---")
        result = search_and_download_logo.func(
            company_name=co['name'],
            ticker=co['ticker'],
            exchange=co['exchange'],
            folder_path=folder
        )
        print(f"Result: {result}")
        
        # Check if a file was actually saved
        files = os.listdir(folder)
        if files:
            print(f"Files saved in {folder}: {files}")
        else:
            print(f"No files saved in {folder}")

if __name__ == "__main__":
    test_fallback()
