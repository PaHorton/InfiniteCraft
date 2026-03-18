from pydantic import BaseModel, Field


class CombineResult(BaseModel):
    name: str = Field(..., description="The result of combining the two elements")
    emoji: str = Field(..., description="An emoji representing the result")


class CombineBodyRequest(BaseModel):
    first: str
    second: str
