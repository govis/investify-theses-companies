import os
import httpx
from bs4 import BeautifulSoup
from ddgs import DDGS
from dotenv import load_dotenv

load_dotenv()

def standalone_search_and_download_logo(company_name, ticker, exchange, folder_path):
    print(f"    [Standalone] Searching logo for {company_name} ({ticker}:{exchange})...")
    try:
        os.makedirs(folder_path, exist_ok=True)
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
        
        # 1. Search for the companieslogo.com page
        logo_page_url = None
        with DDGS() as ddgs:
            search_query = f"site:companieslogo.com {company_name} {ticker} logo"
            print(f"    [Standalone] Searching for company page: {search_query}")
            search_results = list(ddgs.text(search_query, max_results=3))
            for res in search_results:
                if "companieslogo.com" in res['href'] and "/logo" in res['href']:
                    url = res['href']
                    logo_page_url = url[:url.find("/logo/")+6] if "/logo/" in url else url
                    print(f"    [Standalone] Found potential logo page: {logo_page_url}")
                    break
        
        # 2. Extract from companieslogo.com if found
        if logo_page_url:
            try:
                with httpx.Client(timeout=15.0, headers=headers, follow_redirects=True, verify=False) as client:
                    response = client.get(logo_page_url)
                    if response.status_code == 200:
                        soup = BeautifulSoup(response.text, 'html.parser')
                        orig_images = [
                            "https://www.companieslogo.com" + img.get('src') if img.get('src').startswith('/') else img.get('src')
                            for img in soup.find_all('img') if 'img/orig' in img.get('src', '')
                        ]
                        if orig_images:
                            orig_images.sort(key=lambda x: (0 if x.endswith(('.png', '.svg')) else 1))
                            for img_url in orig_images:
                                print(f"    [Standalone] Trying companieslogo.com: {img_url}")
                                img_res = client.get(img_url)
                                if img_res.status_code == 200:
                                    ext = ".png"
                                    if ".svg" in img_url.lower(): ext = ".svg"
                                    elif ".jpg" in img_url.lower() or ".jpeg" in img_url.lower(): ext = ".jpg"
                                    filepath = os.path.join(folder_path, f"logo{ext}")
                                    with open(filepath, "wb") as f: f.write(img_res.content)
                                    return f"Success (CompaniesLogo): {img_url}"
            except Exception as e: print(f"    [Standalone] CompaniesLogo error: {e}")

        # 3. Fallback: DDG Image Search
        print(f"    [Standalone] Falling back to DDG Image Search...")
        with DDGS() as ddgs:
            keywords = f"{company_name} {ticker} official logo transparent png"
            results = list(ddgs.images(keywords, max_results=5))
            if not results:
                results = list(ddgs.images(f"{company_name} logo", max_results=5))
            
            if results:
                for r in results:
                    url = r['image']
                    print(f"    [Standalone] Trying DDG Image: {url}")
                    try:
                        with httpx.Client(timeout=15.0, headers=headers, follow_redirects=True, verify=False) as client:
                            img_res = client.get(url)
                            if img_res.status_code == 200:
                                ctype = img_res.headers.get('Content-Type', '').lower()
                                ext = ".png"
                                if "jpeg" in ctype or "jpg" in ctype: ext = ".jpg"
                                elif "svg" in ctype: ext = ".svg"
                                elif "webp" in ctype: ext = ".webp"
                                filepath = os.path.join(folder_path, f"logo{ext}")
                                with open(filepath, "wb") as f: f.write(img_res.content)
                                return f"Success (DDG): {url}"
                    except: continue
            
        return "COULD_NOT_FIND_LOGO"
    except Exception as e: return f"Error: {e}"

if __name__ == "__main__":
    # Aclara Resources is on companieslogo.com, let's try something even more obscure
    # or just observe which one it uses.
    test_cos = [
        {"name": "Aclara Resources", "ticker": "ARA", "exchange": "TSX"},
        {"name": "Oreterra Metals", "ticker": "OTMC", "exchange": "TSXV"},
        {"name": "Atha Energy", "ticker": "SASK", "exchange": "TSXV"}
    ]
    for co in test_cos:
        print(f"\n--- {co['name']} ---")
        res = standalone_search_and_download_logo(co['name'], co['ticker'], co['exchange'], f"test_logos_standalone/{co['ticker']}")
        print(res)
