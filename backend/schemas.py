from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class UserHoldingBase(BaseModel):
    stock_code: str
    stock_name: str
    quantity: int
    cost_price: float
    target_profit_price: Optional[float] = None
    stop_loss_price: Optional[float] = None

class UserHoldingCreate(UserHoldingBase):
    pass

class UserHolding(UserHoldingBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

class MarketData(BaseModel):
    stock_code: str
    current_price: float
    change_percent: float
    turnover_rate: Optional[float]
    volume_ratio: Optional[float]
    timestamp: datetime
