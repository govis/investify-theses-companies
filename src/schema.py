from typing import List, Optional
from pydantic import BaseModel, Field

class CompanyReference(BaseModel):
    name: str = Field(description="Company name")
    ticker: str = Field(description="Stock ticker symbol")
    exchange: str = Field(description="Stock exchange")
    thesis: str = Field(description="The thesis folder/category where it was found")

class CompanyList(BaseModel):
    companies: List[CompanyReference] = Field(description="List of companies identified in the theses")

class CompanyProfile(BaseModel):
    name: str = Field(description="Full legal name of the company")
    ticker: str = Field(description="Stock ticker symbol")
    exchange: str = Field(description="Stock exchange")
    website: Optional[str] = Field(None, description="Official company website")
    logo_url: Optional[str] = Field(None, description="URL to the company logo")
    investment_theses: List[str] = Field(description="Investment theses it relates to")
    thesis_type: str = Field(description="Type as it relates to the investment thesis")
    country_of_domicile: str = Field(description="Country of domicile")
    description: str = Field(description="One paragraph description")
    metals_and_minerals: Optional[List[str]] = Field(None, description="Up to 3 key metals/minerals for mining companies")
