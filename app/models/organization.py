from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class OrganizationInDB(BaseModel):
    id: str = Field(alias="_id")
    name: str
    domain: str
    status: str = "ACTIVE"
    created_at: datetime

    class Config:
        populate_by_name = True


class OrganizationPublic(BaseModel):
    id: str
    name: str
    domain: str
    status: str
    created_at: datetime

