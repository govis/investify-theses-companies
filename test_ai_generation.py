import os
from src.tools.profile_tools import ddgs_search, generate_logo
from dotenv import load_dotenv

load_dotenv()

def test_ai_logo_generation():
    test_companies = [
        {"name": "Oklo Inc.", "ticker": "OKLO", "website": "https://oklo.com"},
        {"name": "Sigma Lithium", "ticker": "SGML", "website": "https://sigmalithiumresources.com"},
        {"name": "Rocket Lab", "ticker": "RKLB", "website": "https://rocketlabusa.com"}
    ]
    
    for co in test_companies:
        print(f"\n=== Researching Branding for {co['name']} ===")
        # Research branding and colors
        query = f"{co['name']} official logo colors branding description"
        search_results = ddgs_search.func(query)
        
        # In a real agent run, the LLM would summarize this. 
        # For this test, I'll provide a prompt that "infers" from the search (simulating the agent).
        print(f"Search Results Summary (first 500 chars):\n{search_results[:500]}...")
        
        folder = f"test_generated_logos/{co['ticker']}"
        os.makedirs(folder, exist_ok=True)
        
        # Simulating the Agent's reasoning/description based on common knowledge + search
        descriptions = {
            "Oklo Inc.": "Modern, minimalist logo for a nuclear fission company. Colors: Deep navy blue and clean white. Symbolizes energy, precision, and sustainability. Circular or atomic elements but abstract and high-tech.",
            "Sigma Lithium": "Eco-friendly corporate logo for a lithium mining company. Colors: Vibrant green and grey. Represents 'green' energy and high-purity minerals. Clean, professional, industrial yet sustainable feel.",
            "Rocket Lab": "Aero-space technology logo. Colors: Red, black and white. Features stylized wings or rocket elements. Bold, fast, and futuristic typography style."
        }
        
        desc = descriptions.get(co['name'], f"Corporate logo for {co['name']}. Professional and modern.")
        
        print(f"Generating logo with description: {desc}")
        result = generate_logo.func(description=desc, folder_path=folder)
        print(f"Result: {result}")
        
        # Check if file exists
        files = os.listdir(folder)
        if files:
            print(f"Files in {folder}: {files}")

if __name__ == "__main__":
    test_ai_logo_generation()
