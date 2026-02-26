import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import APIRouter, HTTPException, Query
from typing import List
import akshare as ak
import pandas as pd
from datetime import datetime

router = APIRouter()

@router.get("/realtime")
def get_realtime_data(stock_codes: List[str] = Query(...)):
    """
    Fetch real-time data for given stock codes.
    stock_codes format: "sh600000", "sz000001" etc. or just "600000", "000001"
    """
    try:
        # akshare.stock_zh_a_spot_em() returns all stocks real-time data
        # It's better to filter. But for performance, fetching all once might be better than individual calls if list is long.
        # However, for 50 stocks, maybe individual calls are too slow?
        # stock_zh_a_spot_em is fast.
        
        df = ak.stock_zh_a_spot_em()
        
        # Filter by stock code
        # The returned dataframe has '代码' column.
        # Need to handle prefixes if provided.
        
        results = []
        for code in stock_codes:
            # Clean code (remove sh/sz prefix if present for matching)
            clean_code = code.replace("sh", "").replace("sz", "")
            
            row = df[df['代码'] == clean_code]
            if not row.empty:
                data = row.iloc[0]
                results.append({
                    "code": code,
                    "name": data['名称'],
                    "price": data['最新价'],
                    "change_percent": data['涨跌幅'],
                    "volume": data['成交量'],
                    "amount": data['成交额'],
                    "high": data['最高'],
                    "low": data['最低'],
                    "open": data['今开'],
                    "prev_close": data['昨收'],
                    "turnover_rate": data['换手率'],
                    "pe": data['市盈率-动态'],
                    "pb": data['市净率']
                })
        
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/auction_analysis")
def get_auction_analysis(stock_codes: List[str] = Query(...)):
    """
    Analyze call auction data (9:15-9:25).
    """
    # This is complex because historical auction data is hard to get real-time via free APIs easily.
    # We can use current snapshot as proxy if called during that time.
    
    # For now, return placeholder logic or basic current data
    return get_realtime_data(stock_codes)
