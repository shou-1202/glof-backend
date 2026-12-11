from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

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
    model_config = ConfigDict(from_attributes=True)

    run_id: str = Field(validation_alias="id")
    lake_id: int
    parent_run_id: str | None = None
    status: str
    created_at: datetime | None = None
    uploads: dict[str, int] = {}

class LakeCreate(BaseModel):
    name: str

class Job(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    job_id: int = Field(validation_alias="id") #database column is called id but frontend expects job_id. validation_alias = id tells pydantic fill job_id from object id attribute.
    run_id: str
    step: str
    status: str
    progress: int
    done_steps: int
    total_steps: int
    step_label: str | None = None
    error: str | None = None
    created_at: datetime
    finished_at: datetime | None = None

class LulcParams(BaseModel):
    ndsi_threshold: float = Field(0.4, ge=-1, le=1)
    ndwi_threshold: float = Field(0.4, ge=-1, le=1)

class DemParams(BaseModel):
    stream_area_km2: float = Field(0.5, gt=0, le=100)

class PointsParams(BaseModel):
    compute_step_px: int = Field(2, ge=1, le=50)