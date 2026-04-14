import os
import httpx
from bs4 import BeautifulSoup
from ddgs import DDGS
from dotenv import load_dotenv

load_dotenv()

def debug_logo_download_v2(company_name, ticker, exchange):
    print(f"DEBUG V2: Searching logo for {company_name} ({ticker}:{exchange})...")
    folder_path = "debug_logo_v2"
    os.makedirs(folder_path, exist_ok=True)
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
    
    # 1. Search for the companieslogo.com page
    logo_page_url = None
    with DDGS() as ddgs:
        search_query = f"site:companieslogo.com {company_name} {ticker} logo"
        print(f"DEBUG V2: Searching for company page: {search_query}")
        search_results = list(ddgs.text(search_query, max_results=3))
        for res in search_results:
            print(f"DEBUG V2: Found result: {res['href']}")
            if "companieslogo.com" in res['href'] and "/logo" in res['href']:
                url = res['href']
                if "/logo/" in url:
                    logo_page_url = url[:url.find("/logo/")+6]
                else:
                    logo_page_url = url
                print(f"DEBUG V2: Selected logo page: {logo_page_url}")
                break
    
    if logo_page_url:
        try:
            with httpx.Client(timeout=15.0, headers=headers, follow_redirects=True, verify=False) as client:
                response = client.get(logo_page_url)
                print(f"DEBUG V2: Page Status: {response.status_code}")
                if response.status_code == 200:
                    soup = BeautifulSoup(response.text, 'html.parser')
                    img_tags = soup.find_all('img')
                    orig_images = []
                    for img in img_tags:
                        src = img.get('src', '')
                        if 'img/orig' in src:
                            if src.startswith('/'):
                                src = "https://www.companieslogo.com" + src
                            orig_images.append(src)
                    
                    print(f"DEBUG V2: Found {len(orig_images)} original images")
                    if orig_images:
                        orig_images.sort(key=lambda x: (0 if x.endswith(('.png', '.svg')) else 1))
                        for img_url in orig_images:
                            print(f"DEBUG V2: Trying to download: {img_url}")
                            img_response = client.get(img_url)
                            if img_response.status_code == 200:
                                ext = ".png"
                                if ".svg" in img_url.lower(): ext = ".svg"
                                elif ".jpg" in img_url.lower() or ".jpeg" in img_url.lower(): ext = ".jpg"
                                filepath = os.path.join(folder_path, f"logo{ext}")
                                with open(filepath, "wb") as f:
                                    f.write(img_response.content)
                                print(f"DEBUG V2: Success! Saved to {filepath}")
                                return True
        except Exception as e:
            print(f"DEBUG V2: Error: {e}")
            
    return False

if __name__ == "__main__":
    debug_logo_download_v2("NVIDIA", "NVDA", "NASDAQ")
