import os
import httpx
from bs4 import BeautifulSoup
from ddgs import DDGS
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

def research_and_generate_logo(company_name, ticker, folder_path):
    print(f"\n--- {company_name} ({ticker}) ---")
    os.makedirs(folder_path, exist_ok=True)
    
    # 1. Research Branding
    branding_info = ""
    with DDGS() as ddgs:
        query = f"{company_name} official logo colors branding description"
        print(f"    [Research] Searching: {query}")
        results = list(ddgs.text(query, max_results=3))
        for r in results:
            branding_info += f"{r['title']}: {r['body']}\n"
    
    print(f"    [Research] Found info: {branding_info[:200]}...")

    # 2. Generate Logo
    api_key = os.getenv("GOOGLE_API_KEY")
    client = genai.Client(api_key=api_key)
    
    # Use the research info to build a prompt
    prompt = f"Professional corporate logo for {company_name}, minimalist, clean, high quality. Branding info: {branding_info[:500]}. Center aligned, high contrast, vector style, white background or transparent."
    
    print(f"    [AI Gen] Generating with prompt: {prompt[:100]}...")
    try:
        response = client.models.generate_images(
            model='imagen-4.0-generate-001',
            prompt=prompt,
            config=types.GenerateImagesConfig(
                number_of_images=1,
                aspect_ratio='1:1',
                output_mime_type='image/png'
            )
        )
        
        if response.generated_images:
            filepath = os.path.join(folder_path, "logo_generated.png")
            response.generated_images[0].image.save(filepath)
            print(f"    [AI Gen] Success! Saved to {filepath}")
            return True
        else:
            print("    [AI Gen] Failed: No images returned.")
    except Exception as e:
        print(f"    [AI Gen] Error: {e}")
    
    return False

if __name__ == "__main__":
    test_cos = [
        {"name": "Oklo Inc.", "ticker": "OKLO"},
        {"name": "Sigma Lithium", "ticker": "SGML"},
        {"name": "Rocket Lab", "ticker": "RKLB"}
    ]
    for co in test_cos:
        research_and_generate_logo(co['name'], co['ticker'], f"test_generated_standalone/{co['ticker']}")
