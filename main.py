import json
import asyncio
import os
from dotenv import load_dotenv
from src.crew.crew import ExtractCrew, ProfileCrew
from src.schema import CompanyList

load_dotenv()

# Load configurations
CONCURRENCY_LIMIT = int(os.getenv("CONCURRENCY_LIMIT", "1"))
MAX_CONSECUTIVE_ERRORS = int(os.getenv("MAX_CONSECUTIVE_ERRORS", "3"))
SKIP_EXISTING_PROFILES = os.getenv("SKIP_EXISTING_PROFILES", "True").lower() == "true"

# Global state
consecutive_errors = 0
error_lock = asyncio.Lock()
stop_event = asyncio.Event()

async def worker(queue, profile_crew_orchestrator):
    """Worker that processes companies from the queue."""
    global consecutive_errors
    
    while not queue.empty() and not stop_event.is_set():
        company_ref = await queue.get()
        ticker = company_ref['ticker']
        exchange = company_ref['exchange']
        folder = os.path.join("Companies", f"{ticker}.{exchange}")
        
        print(f"Main: [START] {ticker}.{exchange}")
        try:
            # Run the profile crew
            await profile_crew_orchestrator.run(company_ref, folder)
            
            async with error_lock:
                consecutive_errors = 0
                
            print(f"Main: [DONE] {ticker}.{exchange}")
            
        except Exception as e:
            async with error_lock:
                consecutive_errors += 1
                current_errs = consecutive_errors
            
            print(f"Main: [ERROR] {ticker}.{exchange}: {e}")
            print(f"Main: Consecutive errors: {current_errs}/{MAX_CONSECUTIVE_ERRORS}")
            
            # Skip current company and move to next (as per requirement)
            # We don't signal stop unless consecutive errors hit limit
            if current_errs >= MAX_CONSECUTIVE_ERRORS:
                print("Main: [FATAL] Max consecutive errors reached. Signaling stop.")
                stop_event.set()
            else:
                print(f"Main: Skipping {ticker}.{exchange} due to error.")
                # We could log this to a "skipped_companies.txt" if needed.
                with open("skipped_companies.log", "a") as f:
                    f.write(f"{ticker}.{exchange}: {str(e)}\n")
        
        queue.task_done()

def logo_exists(folder_path):
    """Check if any logo file exists in the folder."""
    if not os.path.exists(folder_path):
        return False
    logo_names = ["logo.png", "logo.svg", "logo.jpg", "logo.jpeg", "logo.webp", "logo_generated.png"]
    return any(os.path.exists(os.path.join(folder_path, name)) for name in logo_names)

async def main():
    # Step 1: Extract companies from Theses
    company_list_file = "CompanyList.json"
    regenerate = False
    
    if os.path.exists(company_list_file):
        choice = input(f"Main: {company_list_file} exists. Regenerate from Theses? (y/N): ").strip().lower()
        if choice == 'y':
            regenerate = True
    else:
        regenerate = True

    if regenerate:
        print("Main: Running Extraction Crew...")
        extract_crew = ExtractCrew()
        result = await extract_crew.run()
        
        if isinstance(result, CompanyList):
            companies_data = result.model_dump()['companies']
        else:
            # Result might be raw JSON
            try:
                companies_data = json.loads(result)['companies']
            except:
                print(f"Main: Failed to parse extraction result: {result}")
                return
        
        # Consolidation: some companies might appear in multiple theses
        consolidated = {}
        for c in companies_data:
            key = f"{c['ticker']}.{c['exchange']}"
            if key not in consolidated:
                consolidated[key] = {
                    "name": c['name'],
                    "ticker": c['ticker'],
                    "exchange": c['exchange'],
                    "theses": [c['thesis']]
                }
            else:
                if c['thesis'] not in consolidated[key]['theses']:
                    consolidated[key]['theses'].append(c['thesis'])
        
        final_list = list(consolidated.values())
        with open(company_list_file, "w", encoding="utf-8") as f:
            json.dump(final_list, f, indent=2)
        print(f"Main: Identified {len(final_list)} unique companies.")
    else:
        with open(company_list_file, "r", encoding="utf-8") as f:
            final_list = json.load(f)
        print(f"Main: Loaded {len(final_list)} companies from {company_list_file}.")

    # Step 2: Skip logic
    companies_to_process = []
    skipped_count = 0
    missing_logo_count = 0
    
    for company in final_list:
        ticker = company['ticker']
        exchange = company['exchange']
        folder = os.path.join("Companies", f"{ticker}.{exchange}")
        profile_path = os.path.join(folder, "Profile.json")
        
        profile_exists = os.path.exists(profile_path)
        has_logo = logo_exists(folder)
        
        if SKIP_EXISTING_PROFILES and profile_exists:
            if has_logo:
                skipped_count += 1
            else:
                missing_logo_count += 1
                companies_to_process.append(company)
        else:
            companies_to_process.append(company)

    if SKIP_EXISTING_PROFILES:
        if skipped_count > 0:
            print(f"Main: Skipping {skipped_count} companies with complete profiles (Profile.json + Logo).")
        if missing_logo_count > 0:
            print(f"Main: Found {missing_logo_count} companies with Profile.json but MISSING LOGO. These will be re-processed.")
    elif not SKIP_EXISTING_PROFILES:
        print(f"Main: Re-processing all {len(final_list)} companies (SKIP_EXISTING_PROFILES=False).")

    if not companies_to_process:
        print("Main: No new companies to process.")
        return

    # Step 3: Initialize queue and process
    queue = asyncio.Queue()
    for company in companies_to_process:
        queue.put_nowait(company)

    profile_crew_orchestrator = ProfileCrew()

    print(f"Main: Starting processing {len(companies_to_process)} companies with {CONCURRENCY_LIMIT} workers.")
    
    # Start workers
    workers = [asyncio.create_task(worker(queue, profile_crew_orchestrator)) for _ in range(CONCURRENCY_LIMIT)]
    
    # Wait for completion or fatal error
    done, pending = await asyncio.wait(workers, return_when=asyncio.FIRST_COMPLETED)
    
    if stop_event.is_set():
        print("\nMain: FATAL ERROR detected. Cancelling remaining workers.")
        for w in workers:
            if not w.done():
                w.cancel()
    
    # Wait for all workers to finish
    await asyncio.gather(*workers, return_exceptions=True)
    print("Main: Processing finished.")

if __name__ == "__main__":
    asyncio.run(main())
