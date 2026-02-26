from sqlalchemy import Column, Integer, String, Float, DateTime
from database import Base
from datetime import datetime

class UserHolding(Base):
    __tablename__ = "user_holdings"

    id = Column(Integer, primary_key=True, index=True)
    stock_code = Column(String, index=True)
    stock_name = Column(String)
    quantity = Column(Integer)
    cost_price = Column(Float)
    target_profit_price = Column(Float, nullable=True)
    stop_loss_price = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
