import os
import asyncio
from crewai import Crew, Process
from src.crew.agents import CompanyAgents, get_llm
from src.crew.tasks import CompanyTasks
from src.schema import CompanyList, CompanyProfile, CompanyReference

class ExtractCrew:
    def __init__(self):
        self.agents = CompanyAgents()
        self.tasks = CompanyTasks()

    async def run(self):
        from src.tools.profile_tools import thesis_reader
        theses_content = thesis_reader.func()
        
        extractor = self.agents.thesis_extractor()
        task = self.tasks.extraction_task(extractor)
        task.description += f"\n\nTHESES CONTENT:\n{theses_content[:500000]}" # Limit to 500k chars
        
        # We wrap the expected output in a way that we get a list of references.
        # CrewAI's output_pydantic for CompanyList should work.
        task.output_pydantic = CompanyList
        
        crew = Crew(
            agents=[extractor],
            tasks=[task],
            process=Process.sequential,
            verbose=True
        )
        
        result = await asyncio.to_thread(crew.kickoff)
        return result.pydantic if result.pydantic else result.raw

class ProfileCrew:
    def __init__(self):
        self.agents = CompanyAgents()
        self.tasks = CompanyTasks()

    async def run(self, company_ref: dict, folder_path: str):
        from src.tools.profile_tools import set_current_folder
        set_current_folder(folder_path)
        
        # company_ref has {name, ticker, exchange, theses}
        name = company_ref['name']
        ticker = company_ref['ticker']
        exchange = company_ref['exchange']
        theses = company_ref['theses']
        
        # Agents
        manager = self.agents.research_manager()
        researcher = self.agents.profile_researcher()
        mining_spec = self.agents.mining_specialist()
        logo_spec = self.agents.logo_specialist()
        
        # Tasks
        research_task = self.tasks.research_task(manager, name, ticker, exchange, theses)
        logo_task = self.tasks.logo_task(logo_spec, name, ticker, exchange, folder_path)
        
        # Create crew
        # Sequential process: logo first, then research.
        # This way the final result is from research_task (the profile).
        crew = Crew(
            agents=[manager, researcher, mining_spec, logo_spec],
            tasks=[logo_task, research_task],
            process=Process.sequential,
            verbose=True
        )
        
        result = await asyncio.to_thread(crew.kickoff)
        
        # Save profile
        profile_data = None
        if hasattr(result, 'pydantic') and result.pydantic:
            profile_data = result.pydantic
        else:
            # Fallback parsing
            try:
                import json
                import re
                raw = result.raw
                if "```json" in raw:
                    match = re.search(r'```json\s*(.*?)\s*```', raw, re.DOTALL)
                    if match: raw = match.group(1)
                profile_data = CompanyProfile.model_validate_json(raw)
            except Exception as e:
                print(f"Error parsing profile data: {e}")
                return None
        
        if profile_data:
            os.makedirs(folder_path, exist_ok=True)
            with open(os.path.join(folder_path, "Profile.json"), "w", encoding="utf-8") as f:
                f.write(profile_data.model_dump_json(indent=2))
        
        return profile_data
