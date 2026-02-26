import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
import models, schemas
from database import get_db

router = APIRouter()

@router.post("/", response_model=schemas.UserHolding)
def create_holding(holding: schemas.UserHoldingCreate, db: Session = Depends(get_db)):
    db_holding = models.UserHolding(**holding.dict())
    db.add(db_holding)
    db.commit()
    db.refresh(db_holding)
    return db_holding

@router.get("/", response_model=List[schemas.UserHolding])
def read_holdings(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    holdings = db.query(models.UserHolding).offset(skip).limit(limit).all()
    return holdings

@router.get("/{holding_id}", response_model=schemas.UserHolding)
def read_holding(holding_id: int, db: Session = Depends(get_db)):
    db_holding = db.query(models.UserHolding).filter(models.UserHolding.id == holding_id).first()
    if db_holding is None:
        raise HTTPException(status_code=404, detail="Holding not found")
    return db_holding

@router.delete("/{holding_id}")
def delete_holding(holding_id: int, db: Session = Depends(get_db)):
    db_holding = db.query(models.UserHolding).filter(models.UserHolding.id == holding_id).first()
    if db_holding is None:
        raise HTTPException(status_code=404, detail="Holding not found")
    db.delete(db_holding)
    db.commit()
    return {"message": "Holding deleted successfully"}
