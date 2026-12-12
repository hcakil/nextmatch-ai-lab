from pydantic import BaseModel, Field


class Program(BaseModel):
    id: str = Field(min_length=1)
    institution: str = Field(min_length=1)
    specialty: str = Field(min_length=1)
    visa_types: list[str]  # may be empty: the program sponsors no visa
    tier: int = Field(ge=1, le=3)  # 1 = most competitive
    city: str = Field(min_length=1)
    state: str = Field(min_length=1)
    research_areas: str = Field(min_length=1)


class Publication(BaseModel):
    id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    authors: list[str] = Field(min_length=1)
    year: int
    abstract: str = Field(min_length=1)
    program_id: str = Field(min_length=1)
