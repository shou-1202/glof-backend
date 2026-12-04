from datetime import datetime

from pydantic import BaseModel, ConfigDict

class Lake(BaseModel):
    model_config = ConfigDict(from_attributes = True)#from_attributes lets pydantic build a lake from lakeRow object reading row.name and all
    
    id: int
    name: str
    latitude: float | None = None
    longitude: float | None = None
    min_lon: float | None = None
    max_lon: float | None = None
    min_lat: float | None = None
    max_lat: float | None = None

class Run(BaseModel):
    model_config = ConfigDict(from_attributes = True)

    id: str
    lake_id: int
    parent_run_id: str | None = None
    status: str
    created_at: datetime

class LakeCreate(BaseModel):
    name: str