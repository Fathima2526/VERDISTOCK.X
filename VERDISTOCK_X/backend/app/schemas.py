from pydantic import BaseModel, ConfigDict
from datetime import datetime

class ProductOut(BaseModel):
    id: int
    sku: str
    name: str
    category: str
    stock: int
    reorder_point: int
    unit_cost: float
    daily_demand: float
    model_config = ConfigDict(from_attributes=True)

class SupplierOut(BaseModel):
    id: int
    name: str
    reliability: float
    lead_time_days: int
    unit_price_factor: float
    status: str
    model_config = ConfigDict(from_attributes=True)

class MissionOut(BaseModel):
    id: int
    title: str
    status: str
    summary: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class ApprovalOut(BaseModel):
    id: int
    mission_id: int
    title: str
    details: str
    status: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)
