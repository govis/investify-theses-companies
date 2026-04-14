import os
import httpx
from dotenv import load_dotenv

load_dotenv()

def debug_logo_download(company_name, ticker, exchange):
    print(f"DEBUG: Searching logo for {company_name} ({ticker}:{exchange})...")
    folder_path = "debug_logo"
    os.makedirs(folder_path, exist_ok=True)
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
    
    potential_ids = [ticker.upper(), f"{ticker.upper()}.{exchange.upper()}", company_name.lower().replace(" ", "-")]
    for p_id in potential_ids:
        for ext in [".png", ".svg"]:
            url = f"https://www.companieslogo.com/img/orig/{p_id}{ext}"
            print(f"DEBUG: Trying companieslogo.com: {url}")
            try:
                # Use a larger timeout and follow redirects
                with httpx.Client(timeout=10.0, headers=headers, follow_redirects=True, verify=False) as client:
                    response = client.get(url)
                    print(f"DEBUG: Response Status: {response.status_code}")
                    if response.status_code == 200:
                        content_type = response.headers.get('Content-Type', '').lower()
                        print(f"DEBUG: Content-Type: {content_type}")
                        if "image" in content_type or url.endswith((".png", ".svg", ".jpg", ".jpeg")):
                            filepath = os.path.join(folder_path, f"logo_{p_id}{ext}")
                            with open(filepath, "wb") as f:
                                f.write(response.content)
                            print(f"DEBUG: Success! Saved to {filepath}")
                            return True
            except Exception as e:
                print(f"DEBUG: Error: {e}")
                continue
    return False

if __name__ == "__main__":
    debug_logo_download("NVIDIA", "NVDA", "NASDAQ")
