import os
import httpx
from typing import List, Optional
from crewai.tools import tool
from ddgs import DDGS
from bs4 import BeautifulSoup

@tool("ddgs_search")
def ddgs_search(query: str) -> str:
    """Useful to search the web for information. Provide a single search query string."""
    print(f"    [Tool:Search] Query: {query}")
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=5))
            if not results:
                return "No results found for this query."
            
            summary = "Search Results:\n"
            for r in results:
                summary += f"- Title: {r['title']}\n  Snippet: {r['body']}\n  URL: {r['href']}\n"
            return summary
    except Exception as e:
        return f"Error performing search: {e}"

@tool("web_fetch")
def web_fetch(url: str) -> str:
    """Useful to fetch the content of a specific URL. Provide a single URL string."""
    print(f"    [Tool:Fetch] URL: {url}")
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
        with httpx.Client(timeout=30.0, headers=headers, follow_redirects=True) as client:
            response = client.get(url)
            if response.status_code != 200:
                return f"Failed to fetch. Status: {response.status_code}"
            
            soup = BeautifulSoup(response.text, 'html.parser')
            for script in soup(["script", "style"]):
                script.decompose()
            text = soup.get_text()
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            content = '\n'.join(chunk for chunk in chunks if chunk)
            return content[:10000]
    except Exception as e:
        return f"Error fetching URL: {e}"

from playwright.sync_api import sync_playwright
import base64
from google import genai
from google.genai import types

# Global variable to be set by main loop for folder context
current_folder = ""

def set_current_folder(folder: str):
    global current_folder
    current_folder = folder
    os.makedirs(folder, exist_ok=True)

import json
from datetime import datetime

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
    # Update if file exists, or create new
    if os.path.exists(metadata_path):
        try:
            with open(metadata_path, "r", encoding="utf-8") as f:
                existing_data = json.load(f)
                existing_data.update(metadata)
                metadata = existing_data
        except:
            pass
            
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

@tool("search_and_download_logo")
def search_and_download_logo(company_name: str, ticker: str, exchange: str, folder_path: str) -> str:
    """Attempts to find and download a company's logo.
    Tries to find the company's page on companieslogo.com first, then extracts the logo URL.
    Falls back to general DuckDuckGo image search if companieslogo.com fails.
    Provide the company name, ticker, exchange, and the folder_path."""
    print(f"    [Tool:LogoSearch] Searching logo for {company_name} ({ticker}:{exchange})...")
    try:
        os.makedirs(folder_path, exist_ok=True)
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
        
        # 1. Search for the companieslogo.com page for this company
        from ddgs import DDGS
        logo_page_url = None
        with DDGS() as ddgs:
            search_query = f"site:companieslogo.com {company_name} {ticker} logo"
            print(f"    [Tool:LogoSearch] Searching for company page: {search_query}")
            search_results = list(ddgs.text(search_query, max_results=5))
            for res in search_results:
                if "companieslogo.com" in res['href'] and "/logo" in res['href']:
                    # Validation: check if the ticker or part of the name is in the snippet or title
                    title = res.get('title', '').lower()
                    snippet = res.get('body', '').lower()
                    href = res.get('href', '').lower()
                    
                    # More strict matching:
                    matches_ticker = ticker.lower() in title or ticker.lower() in snippet or ticker.lower() in href
                    matches_name = any(word.lower() in title or word.lower() in snippet for word in company_name.split() if len(word) > 2)
                    
                    if matches_ticker or matches_name:
                        url = res['href']
                        if "/logo/" in url:
                            logo_page_url = url[:url.find("/logo/")+6]
                        else:
                            logo_page_url = url
                        print(f"    [Tool:LogoSearch] Found potential logo page: {logo_page_url}")
                        break
                    else:
                        print(f"    [Tool:LogoSearch] Skipping irrelevant result: {res['href']}")
        
        # 2. If we found a logo page, fetch it and extract high-res images
        if logo_page_url:
            try:
                with httpx.Client(timeout=15.0, headers=headers, follow_redirects=True, verify=False) as client:
                    response = client.get(logo_page_url)
                    if response.status_code == 200:
                        soup = BeautifulSoup(response.text, 'html.parser')
                        # Find all img tags with img/orig in src
                        img_tags = soup.find_all('img')
                        orig_images = []
                        for img in img_tags:
                            src = img.get('src', '')
                            if 'img/orig' in src:
                                # Make URL absolute if relative
                                if src.startswith('/'):
                                    src = "https://www.companieslogo.com" + src
                                orig_images.append(src)
                        
                        if orig_images:
                            # Prioritize PNG/SVG over JPG
                            orig_images.sort(key=lambda x: (0 if x.endswith(('.png', '.svg')) else 1))
                            
                            for img_url in orig_images:
                                print(f"    [Tool:LogoSearch] Attempting to download from companieslogo.com: {img_url}")
                                try:
                                    img_response = client.get(img_url)
                                    if img_response.status_code == 200:
                                        ext = ".png"
                                        if ".svg" in img_url.lower(): ext = ".svg"
                                        elif ".jpg" in img_url.lower() or ".jpeg" in img_url.lower(): ext = ".jpg"
                                        
                                        filepath = os.path.join(folder_path, f"logo{ext}")
                                        with open(filepath, "wb") as f:
                                            f.write(img_response.content)
                                        save_logo_metadata(folder_path, "companieslogo.com", img_url)
                                        return f"Logo successfully downloaded from companieslogo.com: {img_url}"
                                except Exception as e:
                                    print(f"    [Tool:LogoSearch] Download failed for {img_url}: {e}")
                                    continue
            except Exception as e:
                print(f"    [Tool:LogoSearch] Error processing company logo page: {e}")

        # 3. Fallback: Direct DuckDuckGo Image Search
        print(f"    [Tool:LogoSearch] Falling back to general image search...")
        with DDGS() as ddgs:
            keywords = f"{company_name} {ticker} official logo transparent png"
            results = list(ddgs.images(keywords, max_results=5))
            if not results:
                keywords = f"{company_name} logo"
                results = list(ddgs.images(keywords, max_results=5))
            
            if results:
                for r in results:
                    url = r['image']
                    print(f"    [Tool:LogoSearch] Trying DuckDuckGo URL: {url}")
                    try:
                        with httpx.Client(timeout=15.0, headers=headers, follow_redirects=True, verify=False) as client:
                            response = client.get(url)
                            if response.status_code == 200:
                                content_type = response.headers.get('Content-Type', '').lower()
                                ext = ".png"
                                if "jpeg" in content_type or "jpg" in content_type: ext = ".jpg"
                                elif "svg" in content_type: ext = ".svg"
                                elif "webp" in content_type: ext = ".webp"
                                
                                filepath = os.path.join(folder_path, f"logo{ext}")
                                with open(filepath, "wb") as f:
                                    f.write(response.content)
                                save_logo_metadata(folder_path, "DuckDuckGo Image Search", url)
                                return f"Logo successfully downloaded from search: {url}"
                    except Exception as e:
                        print(f"    [Tool:LogoSearch] Failed to download from {url}: {e}")
                        continue
            
        return "COULD_NOT_FIND_LOGO: Unable to find an official logo to download. Please search for the company's branding/logo description and call 'generate_logo' as a fallback."
    except Exception as e:
        return f"Error performing logo search: {e}"

@tool("generate_logo")
def generate_logo(description: str, folder_path: str) -> str:
    """Generates a company logo using AI based on a visual description (colors, symbols, style).
    Use this ONLY if search_and_download_logo fails.
    Provide a detailed description of the company's logo/branding and folder_path."""
    print(f"    [Tool:LogoGen] Generating logo for: {description[:50]}...")
    try:
        os.makedirs(folder_path, exist_ok=True)
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            return "Error: GOOGLE_API_KEY not found in environment."

        client = genai.Client(api_key=api_key)
        # Refine prompt for logo generation
        prompt = f"Professional corporate logo, minimalist, clean, high quality. Description: {description}. Transparent background if possible, centered, vector style."
        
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
            # The library has a .save() method on the generated_image.image object
            response.generated_images[0].image.save(filepath)
            save_logo_metadata(folder_path, "AI Generation (Imagen 4.0)", prompt)
            return f"Logo successfully generated and saved to {filepath}"
        else:
            return "Failed to generate image: No images returned from the model."
    except Exception as e:
        return f"Error generating logo: {e}"

@tool("thesis_reader")
def thesis_reader(thesis_name: Optional[str] = None) -> str:
    """Read all files in the Theses folder or a specific thesis subfolder and return their content."""
    base_path = "Theses"
    if thesis_name:
        base_path = os.path.join(base_path, thesis_name)
    
    if not os.path.exists(base_path):
        return f"Path {base_path} not found."
    
    content = ""
    for root, dirs, files in os.walk(base_path):
        for file in files:
            if file.endswith(".md"):
                file_path = os.path.join(root, file)
                with open(file_path, "r", encoding="utf-8") as f:
                    content += f"\n--- File: {file_path} ---\n"
                    content += f.read()
    return content
