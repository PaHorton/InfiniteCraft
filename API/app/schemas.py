from pydantic import BaseModel, Field


class CombineResult(BaseModel):
    item: str = Field(..., description="The result of combining the two elements")
    emoji: str = Field(..., description="An emoji representing the result")
