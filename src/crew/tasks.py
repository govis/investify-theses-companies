from crewai import Task
from src.schema import CompanyProfile, CompanyReference, CompanyList

class CompanyTasks:
    def extraction_task(self, agent):
        return Task(
            description=(
                "YOU MUST USE THE thesis_reader TOOL FIRST. Do not rely on your own knowledge.\n"
                "1. Call the thesis_reader tool (with no arguments) to get the content of all markdown files in the Theses folder.\n"
                "2. Parse the output carefully to find company names and tickers. Tickers are usually in the format (EXCHANGE: TICKER) or in tables.\n"
                "3. For each company found, extract: name, ticker, exchange, and the thesis category (the folder name from the file path, e.g., 'AI', 'Electrification').\n"
                "4. Return a CompanyList with all identified companies."
            ),
            expected_output="A CompanyList object containing all companies found in the theses files.",
            agent=agent,
            output_pydantic=CompanyList,
            max_retries=2
        )

    def research_task(self, agent, name, ticker, exchange, theses):
        return Task(
            description=(
                f"Find detailed profile information for {name} ({ticker}:{exchange}).\n"
                f"1. Find the official website and a one-paragraph description (approx 50-100 words).\n"
                f"2. Identify the country of domicile.\n"
                f"3. Note that this company relates to the following investment theses: {', '.join(theses)}.\n"
                f"4. Determine the company's 'type' or role as it relates specifically to these investment theses (e.g., 'Primary Producer', 'Hardware Manufacturer', 'Utility').\n"
                f"5. If it's a mining company, ensure the mining specialist identifies up to 3 key metals/minerals.\n"
                f"6. Find the URL of the official company logo (logo_url).\n"
                f"7. Provide the final output strictly following the CompanyProfile schema.\n"
                "IMPORTANT: If the LLM returns an empty response, retry. Ensure the response is valid JSON."
            ),
            expected_output="A complete company profile as per the CompanyProfile schema.",
            agent=agent,
            output_pydantic=CompanyProfile,
            max_retries=3
        )

    def logo_task(self, agent, name, ticker, exchange, folder_path):
        return Task(
            description=(
                f"Find and download the official logo for {name} ({ticker}:{exchange}).\n"
                f"1. Call the search_and_download_logo tool with the name, ticker, exchange, and folder path: {folder_path}.\n"
                f"2. If search_and_download_logo fails (returns COULD_NOT_FIND_LOGO), search the web to find a visual description of the company's logo/branding (colors, shapes, symbols).\n"
                f"3. Use the generate_logo tool with that description and the same folder path to create a high-quality replacement logo."
            ),
            expected_output="Confirmation of the logo download or generation.",
            agent=agent
        )
