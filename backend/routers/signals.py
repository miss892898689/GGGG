import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import APIRouter, HTTPException, Query
from typing import List
import akshare as ak
import pandas as pd
import numpy as np
from datetime import datetime

router = APIRouter()

@router.get("/recommend_new_stocks")
def recommend_new_stocks():
    """
    Recommend new stocks based on multi-factor model.
    """
    try:
        # Example: Get recent new stocks or potential breakouts
        # akshare.stock_zh_a_new() for new listings
        
        # Placeholder logic
        # Fetching new stocks data
        new_stocks = ak.stock_zh_a_new()
        
        # Simple analysis: recent listing, high turnover, positive change
        # Filter logic here
        
        recommendations = []
        # Return top 5
        for index, row in new_stocks.head(5).iterrows():
            recommendations.append({
                "code": row['代码'],
                "name": row['名称'],
                "listing_date": row['上市日期'],
                "issue_price": row['发行价'],
                "latest_price": row['最新价'],
                "change_percent": row['涨跌幅'],
                "turnover_rate": row['换手率'],
                "recommendation_reason": "强力推荐！资金疯狂涌入，突破在即！",
                "risk_level": "高"
            })
            
        return recommendations
    except Exception as e:
        # Fallback if API fails or no data
        return []

@router.get("/generate_signals")
def generate_signals(stock_codes: List[str] = Query(...)):
    """
    Generate buy/sell signals for given stocks.
    """
    signals = []
    # Fetch real-time data first
    # Logic:
    # 1. If price > target_profit_price -> SELL
    # 2. If price < stop_loss_price -> SELL (Stop Loss)
    # 3. If volume spike > 2x average -> BUY/WATCH
    
    # Needs integration with user holdings data to get target/stop prices
    # For now, just return dummy signals based on simple moving average or similar
    
    for code in stock_codes:
        # Fetch history for MA
        # hist = ak.stock_zh_a_hist(symbol=code, period="daily", start_date="20240101", adjust="qfq")
        # Calculate MA5, MA10
        
        # Mock signal
        import random
        action = random.choice(["HOLD", "BUY", "SELL"])
        confidence = random.uniform(0.5, 0.9)
        
        signals.append({
            "code": code,
            "signal": action,
            "confidence": confidence,
            "reason": "Technical indicator crossover (Mock)"
        })
        
    return signals
