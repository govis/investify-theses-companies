from crewai import Agent, LLM
import os
from src.tools.profile_tools import ddgs_search, web_fetch, search_and_download_logo, generate_logo, thesis_reader
from dotenv import load_dotenv

load_dotenv()

def get_llm():
    model_name = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
    # CrewAI's new LLM class uses LiteLLM internally.
    # For Google Gemini, prefix it with 'gemini/'
    return LLM(
        model=f"gemini/{model_name}",
        api_key=os.getenv("GOOGLE_API_KEY"),
        temperature=0.1,
        max_retries=3,
        request_timeout=120
    )

class CompanyAgents:
    def thesis_extractor(self):
        return Agent(
            role="Thesis Content Extractor",
            goal="Scan all markdown files in the Theses folder and identify every publicly traded company mentioned. Extract their name, ticker, and exchange.",
            backstory="You are a meticulous data analyst specializing in financial documents. You can spot company names and tickers in text, tables, and lists accurately.",
            llm=get_llm(),
            tools=[thesis_reader],
            verbose=True,
            allow_delegation=False
        )

    def research_manager(self):
        return Agent(
            role="Research Manager",
            goal="Coordinate the collection of company profile data. Ensure all required information is gathered and the logo is downloaded.",
            backstory=(
                "You are an expert supervisor. You manage specialists to produce high-quality company profiles.\n"
                "IMPORTANT: You must only call ONE tool at a time with a single input. Do not try to combine tool calls."
            ),
            llm=get_llm(),
            tools=[ddgs_search, web_fetch, search_and_download_logo, generate_logo],
            verbose=True,
            allow_delegation=True
        )

    def profile_researcher(self):
        return Agent(
            role="Company Profile Researcher",
            goal="Identify the official website, country of domicile, a concise description, and the official logo of a company. Use the search_and_download_logo tool to save the logo locally.",
            backstory="You are a skilled financial investigator. You excel at finding precise details about companies and their visual identity.",
            llm=get_llm(),
            tools=[ddgs_search, web_fetch, search_and_download_logo],
            verbose=True,
            allow_delegation=False
        )

    def mining_specialist(self):
        return Agent(
            role="Mining Industry Specialist",
            goal="Identify the primary metals and minerals (up to 3) produced by a mining company.",
            backstory="You are an expert in the mining and materials sector. You know where to find data on a company's mineral production and resources.",
            llm=get_llm(),
            tools=[ddgs_search, web_fetch],
            verbose=True,
            allow_delegation=False
        )

    def logo_specialist(self):
        return Agent(
            role="Visual Identity Specialist",
            goal="Find and download the official logo for a company. If it cannot be found, generate one using AI.",
            backstory=(
                "You are specialized in corporate branding. Your mission is to secure an official logo for the company.\n"
                "1. ALWAYS try search_and_download_logo first. Provide name, ticker, exchange, and folder_path.\n"
                "2. If search_and_download_logo fails (returns COULD_NOT_FIND_LOGO), you must:\n"
                "   a) Search the web (ddgs_search, web_fetch) to find a description of the company's logo, colors, or branding style.\n"
                "   b) Call generate_logo with a detailed visual description to create a high-quality replacement logo.\n"
                "Focus on getting a high-quality visual representation, either real or generated."
            ),
            llm=get_llm(),
            tools=[ddgs_search, web_fetch, search_and_download_logo, generate_logo],
            verbose=True,
            allow_delegation=False
        )
