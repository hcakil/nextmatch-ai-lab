from pydantic import BaseModel, Field, model_validator


class Candidate(BaseModel):
    name: str = Field(min_length=1)
    medical_school: str = Field(min_length=1)
    graduation_year: int
    target_specialty: str = Field(min_length=1)
    summary: str


class Faculty(BaseModel):
    name: str = Field(min_length=1)
    title: str
    institution: str = Field(min_length=1)
    department: str


class Publication(BaseModel):
    id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    authors: list[str] = Field(min_length=1)
    year: int
    abstract: str


class Expected(BaseModel):
    min_words: int = Field(ge=1)
    max_words: int = Field(ge=1)
    greeting: str = Field(min_length=1)
    banned_phrases: list[str] = []

    @model_validator(mode="after")
    def check_word_range(self) -> "Expected":
        if self.min_words > self.max_words:
            raise ValueError("min_words must not be greater than max_words")
        return self


class Record(BaseModel):
    id: str = Field(min_length=1)
    candidate: Candidate
    faculty: Faculty
    publications: list[Publication] = Field(min_length=1)
    draft: str = Field(min_length=1)
    expected: Expected
