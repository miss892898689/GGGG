import http.server
import socketserver
import json
import urllib.parse
import urllib.request
import re
from datetime import datetime
import random
import os
import time

PORT = 8000
DATA_FILE = "data.json"

# Cache for fund holdings (code -> {holdings: [], timestamp: float})
FUND_HOLDINGS_CACHE = {}

# ETF Feeder Fund Mapping (Feeder Code -> Target ETF Code)
# Manual mapping for common ETF feeders where dynamic parsing fails
ETF_FEEDER_MAP = {
    "008701": "518880", # HuaXia Gold ETF Feeder A -> HuaXia Gold ETF
    "008702": "518880", # HuaXia Gold ETF Feeder C -> HuaXia Gold ETF
    "000216": "518880", # HuaXia Gold ETF Feeder A
    "000217": "518880", # HuaXia Gold ETF Feeder C
    "160225": "518880", # GuoTai Gold ETF Feeder
    "020274": "516120", # FuGuo Chemical ETF Feeder C -> Chemical ETF
    "021075": "159562", # HuaXia Gold Industry ETF Feeder C -> Gold Industry ETF
    "000218": "518800", # GuoTai Gold ETF Feeder A -> Gold ETF
    "017193": "159652", # TianHong Non-ferrous ETF Feeder C -> Non-ferrous ETF
}

# In-memory database for holdings
holdings = []
holding_id_counter = 1

# In-memory database for funds
funds_holdings = [
    {"id": 1, "code": "000001", "name": "华夏成长混合", "cost": 1.523, "amount": 5000},
    {"id": 2, "code": "001632", "name": "天弘中证食品", "cost": 0.892, "amount": 10000},
    {"id": 3, "code": "110011", "name": "易方达中小盘", "cost": 2.341, "amount": 3000},
    {"id": 4, "code": "005827", "name": "易方达蓝筹精选", "cost": 1.880, "amount": 4000},
    {"id": 5, "code": "320007", "name": "诺安成长混合", "cost": 1.250, "amount": 8000}
]
fund_id_counter = 6

# In-memory watchlist (list of stock codes)
watchlist = ['600000', '000001', '600519']

def load_data():
    global holdings, holding_id_counter, funds_holdings, fund_id_counter, watchlist
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                holdings = data.get('holdings', [])
                holding_id_counter = data.get('holding_id_counter', 1)
                funds_holdings = data.get('funds_holdings', [])
                fund_id_counter = data.get('fund_id_counter', 1)
                watchlist = data.get('watchlist', ['600000', '000001', '600519'])
                print(f"Loaded {len(holdings)} holdings, {len(funds_holdings)} funds, {len(watchlist)} watchlist items from {DATA_FILE}")
        except Exception as e:
            print(f"Error loading data: {e}")

def save_data():
    data = {
        'holdings': holdings,
        'holding_id_counter': holding_id_counter,
        'funds_holdings': funds_holdings,
        'fund_id_counter': fund_id_counter,
        'watchlist': watchlist
    }
    try:
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Error saving data: {e}")

# Load data on startup
load_data()

def get_stock_prefix(code):
    if code.startswith(('600', '601', '603', '688')):
        return f"sh{code}"
    elif code.startswith(('000', '002', '300')):
        return f"sz{code}"
    elif code.startswith(('4', '8')):
        return f"bj{code}"
    elif code.startswith('5'): # Shanghai ETF
        return f"sh{code}"
    elif code.startswith('1'): # Shenzhen ETF/LOF (159, 16)
        return f"sz{code}"
    else:
        return f"sh{code}" # Default fallback

def fetch_fund_info(fund_code):
    """Fetch fund name from Sina"""
    try:
        url = f"http://hq.sinajs.cn/list=f_{fund_code}"
        headers = {'Referer': 'https://finance.sina.com.cn'}
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req) as response:
            content = response.read().decode('gbk')
            
        # format: var hq_str_f_000001="华夏成长混合,..."
        if '="' in content:
            data_str = content.split('="')[1].strip('";')
            if data_str:
                data = data_str.split(',')
                if len(data) > 0:
                    return {"code": fund_code, "name": data[0]}
        return None
    except Exception as e:
        print(f"Error fetching fund info: {e}")
        return None

def fetch_fund_realtime_valuation(fund_code):
    """Fetch real-time estimated valuation from TianTian Fund"""
    try:
        # TianTian Fund API: jsonpgz({...})
        url = f"http://fundgz.1234567.com.cn/js/{fund_code}.js"
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=2) as response:
            content = response.read().decode('utf-8')
            
        # Parse JSONP: jsonpgz({...});
        if content.startswith("jsonpgz(") and content.endswith(");"):
            json_str = content[8:-2]
            data = json.loads(json_str)
            return {
                "gsz": float(data['gsz']),      # Real-time estimate
                "gszzl": float(data['gszzl']),  # Estimate growth rate %
                "dwjz": float(data['dwjz']),    # Last official NAV
                "gztime": data['gztime']        # Estimate time
            }
        return None
    except Exception as e:
        print(f"Error fetching fund valuation for {fund_code}: {e}")
        return None

def fetch_fund_holdings(fund_code):
    """Fetch fund top 10 holdings and their weights from EastMoney"""
    # 0. Check ETF Feeder Map first
    if fund_code in ETF_FEEDER_MAP:
        target_etf = ETF_FEEDER_MAP[fund_code]
        print(f"Using Mapped ETF Target {target_etf} for Feeder {fund_code}")
        # Return as 95% holding (Feeders usually hold ~90-95% ETF)
        return [{"code": target_etf, "weight": 95.0}]

    # Check cache first (expire after 24 hours)
    cached = FUND_HOLDINGS_CACHE.get(fund_code)
    if cached and (time.time() - cached['timestamp'] < 86400):
        return cached['holdings']
        
    try:
        # Use EastMoney Fund Archives (Jijin Chicang) page which contains the holdings table
        url = f"http://fundf10.eastmoney.com/FundArchivesDatas.aspx?type=jjcc&code={fund_code}&topline=10"
        print(f"Fetching Holdings for {fund_code} from {url}")
        
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=3) as response:
            content = response.read().decode('utf-8')
            
        # Regex to find stock codes and weights
        # Matches: >Code</a> ... >Weight%</td>
        matches = re.findall(r'>(\d{6})</a>.*?<td[^>]*>([\d\.]+)%</td>', content, re.DOTALL)
        
        holdings_data = []
        for m in matches:
            code = m[0]
            try:
                weight = float(m[1])
            except:
                weight = 0
                
            # Filter valid stock/ETF codes
            # Added '5' (SH ETF), '1' (SZ ETF/Fund)
            if code.startswith(('6', '0', '3', '4', '8', '5', '1')):
                holdings_data.append({"code": code, "weight": weight})
        
        # Take top 10 just in case
        result = holdings_data[:10]
        
        # Update cache
        FUND_HOLDINGS_CACHE[fund_code] = {
            'holdings': result,
            'timestamp': time.time()
        }
        print(f"Cached {len(result)} holdings for {fund_code}")
            
        return result
    except Exception as e:
        print(f"Error fetching holdings for {fund_code}: {e}")
        # Cache empty result for 1 hour to prevent retry storm
        FUND_HOLDINGS_CACHE[fund_code] = {
            'holdings': [],
            'timestamp': time.time() - 82800 # Expire in 1 hour (86400 - 3600)
        }
        return []

def fetch_sina_data(stock_codes):
    if not stock_codes:
        return []
    
    query_list = ",".join([get_stock_prefix(code) for code in stock_codes])
    url = f"http://hq.sinajs.cn/list={query_list}"
    
    try:
        headers = {'Referer': 'https://finance.sina.com.cn'}
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=3) as response:
            content = response.read().decode('gbk')
            
        results = []
        lines = content.strip().split('\n')
        
        code_map = {get_stock_prefix(c): c for c in stock_codes}
        
        for line in lines:
            if not line:
                continue
            # format: var hq_str_sh600519="Moutai,..."
            parts = line.split('=')
            if len(parts) < 2:
                continue
                
            key = parts[0].split('_')[-1] # sh600519
            original_code = code_map.get(key, key[2:])
            
            data_str = parts[1].strip('";')
            if not data_str:
                continue
                
            data = data_str.split(',')
            if len(data) < 30:
                continue
                
            # Parse fields
            name = data[0]
            open_price = float(data[1])
            prev_close = float(data[2])
            current_price = float(data[3])
            high = float(data[4])
            low = float(data[5])
            volume = float(data[8]) # Shares
            amount = float(data[9]) # Yuan
            
            # Calculate change
            change = current_price - prev_close
            change_percent = (change / prev_close * 100) if prev_close > 0 else 0
            
            # Turnover rate is not directly in Sina API, mock or calculate if outstanding shares known
            # For now, keep it random or 0
            
            results.append({
                "code": original_code,
                "name": name,
                "price": round(current_price, 2),
                "change_percent": round(change_percent, 2),
                "volume": int(volume),
                "amount": round(amount, 2),
                "high": round(high, 2),
                "low": round(low, 2),
                "open": round(open_price, 2),
                "prev_close": round(prev_close, 2),
                "turnover_rate": round(random.uniform(0.5, 2.0), 2), # Mocked as not in simple API
                "pe": round(random.uniform(10, 50), 2), # Mocked
                "pb": round(random.uniform(1, 5), 2)     # Mocked
            })
            
        return results
    except Exception as e:
        print(f"Error fetching data: {e}")
        return []

def generate_analysis(stock_info):
    """Generate simulated deep analysis based on stock info"""
    code = stock_info['code']
    name = stock_info['name']
    price = stock_info['price']
    change_percent = stock_info['change_percent']
    
    # Logic: Trend Follower
    signal = "HOLD"
    confidence = 0.5
    reason = "市场震荡整理中。"
    
    if change_percent > 3.0:
        signal = "BUY"
        confidence = 0.85
        reason = "检测到强劲上涨动能。"
    elif change_percent < -3.0:
        signal = "SELL"
        confidence = 0.75
        reason = "面临显著下行压力。"
    elif change_percent > 0.5:
        signal = "BUY"
        confidence = 0.60
        reason = "看涨情绪温和。"
    elif change_percent < -0.5:
        signal = "SELL"
        confidence = 0.60
        reason = "支撑位走弱。"
        
    # Generate Analysis Detail
    analysis = {
        "summary": f"{name} ({code}) 当前交易价格为 {price}，涨跌幅为 {change_percent}%。",
        "news_sentiment": {
            "score": round(confidence * (1 if signal == "BUY" else -1), 2),
            "good_news": [
                "行业板块显示出韧性。",
                "观察到积极的成交量背离。",
                "分析师共识保持“增持”。"
            ] if change_percent >= 0 else [
                "板块面临短期阻力。",
                "技术指标显示疲软。"
            ],
            "bad_news": [
                "全球市场波动影响情绪。",
                "阻力位面临获利回吐压力。"
            ] if change_percent >= 0 else [
                "跌破关键支撑位。",
                "动量指标出现负背离。",
                "检测到机构资金流出。"
            ]
        },
        "next_day_forecast": {
            "trend": "看涨" if change_percent > 0 else "看跌",
            "target_price": round(price * (1.02 if change_percent > 0 else 0.98), 2),
            "probability": "高" if abs(change_percent) > 2 else "中"
        },
        "auction_strategy_925": f"如果开盘价 > {round(price * 1.01, 2)}，考虑加仓。如果开盘价 < {round(price * 0.99, 2)}，减少风险敞口。" if change_percent > 0 else f"等待企稳于 {round(price * 0.98, 2)} 上方。除非确认反转，否则避免接飞刀。"
    }
    
    return {
        "signal": signal,
        "confidence": confidence,
        "reason": reason,
        "analysis": analysis
    }

class StockHandler(http.server.SimpleHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_GET(self):
        parsed_path = urllib.parse.urlparse(self.path)
        path = parsed_path.path.rstrip('/')
        query = urllib.parse.parse_qs(parsed_path.query)

        if path == "":
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({"message": "Stock Trading Tool Mock API Running"}).encode())
            return

        if path == "/api/holdings":
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
            self.end_headers()
            self.wfile.write(json.dumps(holdings).encode())
            return
        
        if path.startswith("/api/holdings/"):
             # Handle single holding fetch if needed
             pass

        if path == "/api/market/realtime":
            stock_codes = query.get('stock_codes', []) or query.get('stock_codes[]', [])
            if not isinstance(stock_codes, list):
                stock_codes = [stock_codes]
            
            # If no codes provided, use watchlist
            if not stock_codes:
                stock_codes = watchlist
                
            # Use real data from Sina
            try:
                sina_results = fetch_sina_data(stock_codes)
            except Exception as e:
                print(f"Error in realtime handler: {e}")
                sina_results = []
            
            # Add Deep Analysis for each stock
            results = []
            for item in sina_results:
                analysis_data = generate_analysis(item)
                # Merge analysis data into item
                item.update(analysis_data)
                results.append(item)
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(results).encode())
            return

        if path == "/api/watchlist":
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(watchlist).encode())
            return

    def do_POST(self):
        parsed_path = urllib.parse.urlparse(self.path)
        path = parsed_path.path.rstrip('/')
        
        if path == "/api/watchlist/add":
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            code = data.get('code')
            if code and code not in watchlist:
                watchlist.append(code)
                save_data()
                
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({"success": True, "watchlist": watchlist}).encode())
            return
            
        if path == "/api/watchlist/remove":
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            code = data.get('code')
            if code and code in watchlist:
                watchlist.remove(code)
                save_data()
                
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({"success": True, "watchlist": watchlist}).encode())
            return

        if path == "/api/signals/generate_signals":
            stock_codes = query.get('stock_codes', []) or query.get('stock_codes[]', [])
            if not isinstance(stock_codes, list):
                stock_codes = [stock_codes]
                
            results = []
            
            # Fetch real data for analysis
            real_data = fetch_sina_data(stock_codes)
            data_map = {item['code']: item for item in real_data}
            
            # Simulated "Smart Analysis" based on real price movement
            for code in stock_codes:
                stock_info = data_map.get(code)
                if not stock_info:
                    continue
                    
                price = stock_info['price']
                change_percent = stock_info['change_percent']
                name = stock_info['name']
                
                # Logic: Trend Follower
                signal = "HOLD"
                confidence = 0.5
                reason = "市场震荡整理中。"
                
                if change_percent > 3.0:
                    signal = "BUY"
                    confidence = 0.85
                    reason = "检测到强劲上涨动能。"
                elif change_percent < -3.0:
                    signal = "SELL"
                    confidence = 0.75
                    reason = "面临显著下行压力。"
                elif change_percent > 0.5:
                    signal = "BUY"
                    confidence = 0.60
                    reason = "看涨情绪温和。"
                elif change_percent < -0.5:
                    signal = "SELL"
                    confidence = 0.60
                    reason = "支撑位走弱。"
                    
                # Generate Analysis Detail
                analysis = {
                    "summary": f"{name} ({code}) 当前交易价格为 {price}，涨跌幅为 {change_percent}%。",
                    "news_sentiment": {
                        "score": round(confidence * (1 if signal == "BUY" else -1), 2),
                        "good_news": [
                            "行业板块显示出韧性。",
                            "观察到积极的成交量背离。",
                            "分析师共识保持“增持”。"
                        ] if change_percent >= 0 else [
                            "板块面临短期阻力。",
                            "技术指标显示疲软。"
                        ],
                        "bad_news": [
                            "全球市场波动影响情绪。",
                            "阻力位面临获利回吐压力。"
                        ] if change_percent >= 0 else [
                            "跌破关键支撑位。",
                            "动量指标出现负背离。",
                            "检测到机构资金流出。"
                        ]
                    },
                    "next_day_forecast": {
                        "trend": "看涨" if change_percent > 0 else "看跌",
                        "target_price": round(price * (1.02 if change_percent > 0 else 0.98), 2),
                        "probability": "高" if abs(change_percent) > 2 else "中"
                    },
                    "auction_strategy_925": f"如果开盘价 > {round(price * 1.01, 2)}，考虑加仓。如果开盘价 < {round(price * 0.99, 2)}，减少风险敞口。" if change_percent > 0 else f"等待企稳于 {round(price * 0.98, 2)} 上方。除非确认反转，否则避免接飞刀。"
                }

                results.append({
                    "code": code,
                    "name": name,
                    "signal": signal,
                    "confidence": confidence,
                    "reason": reason,
                    "analysis": analysis
                })
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(results).encode())
            return
            
        if path == "/api/funds/holdings":
            results = []
            
            # 1. Fetch real-time stock data for all funds first (in case they are stocks/ETFs)
            # Only for codes that look like stocks/ETFs (start with 6, 3, 5, 1, 4, 8)
            fund_codes = [f["code"] for f in funds_holdings if f["code"].startswith(('6', '3', '5', '1', '4', '8'))]
            stock_data_list = []
            try:
                if fund_codes:
                    stock_data_list = fetch_sina_data(fund_codes)
            except Exception as e:
                print(f"Error fetching stock data for funds: {e}")
            
            stock_map = {item['code']: item for item in stock_data_list}

            # 2. Identify funds that need holding-based valuation (not in stock_map)
            # This includes all funds that were NOT fetched as stocks
            funds_needing_holdings = [f for f in funds_holdings if f["code"] not in stock_map]
            
            # 3. Fetch holdings for these funds and collect all underlying stock codes
            all_holding_codes = set()
            fund_holdings_map = {} # fund_code -> list of {code, weight}
            
            for f in funds_needing_holdings:
                h_data = fetch_fund_holdings(f["code"])
                if h_data:
                    fund_holdings_map[f["code"]] = h_data
                    for h in h_data:
                        all_holding_codes.add(h["code"])
            
            # 4. Fetch prices for all underlying holdings
            holdings_price_map = {}
            try:
                if all_holding_codes:
                    h_prices = fetch_sina_data(list(all_holding_codes))
                    holdings_price_map = {item['code']: item for item in h_prices}
            except Exception as e:
                print(f"Error fetching holdings prices: {e}")

            # 5. Calculate Valuation
            for fund in funds_holdings:
                # Default to simulation
                fluctuation = random.uniform(-2.5, 2.5)
                current_nav = fund["cost"] * (1 + random.uniform(-0.1, 0.2))
                daily_gain = 0
                
                # A. Try as Stock/ETF (Sina API)
                if fund["code"] in stock_map:
                    stock_info = stock_map[fund["code"]]
                    current_nav = stock_info["price"]
                    fluctuation = stock_info["change_percent"]
                    prev_close = stock_info["prev_close"]
                    
                    # Calculate Daily Gain
                    daily_gain = round((current_nav - prev_close) * fund["amount"], 2)
                    
                # B. Try as Fund (TianTian API + Smart Holdings)
                else: 
                     valuation = fetch_fund_realtime_valuation(fund["code"])
                     if valuation:
                        current_nav = valuation["gsz"]
                        fluctuation = valuation["gszzl"]
                        prev_nav = valuation["dwjz"] # Official Previous NAV
                        
                        # Smart Valuation Adjustment
                        # If we have holdings data, calculate weighted average change
                        if fund["code"] in fund_holdings_map:
                            current_fund_holdings = fund_holdings_map[fund["code"]]
                            total_weighted_change = 0
                            total_weight = 0
                            
                            for h in current_fund_holdings:
                                h_code = h["code"]
                                h_weight = h["weight"]
                                if h_code in holdings_price_map:
                                    h_info = holdings_price_map[h_code]
                                    change = h_info["change_percent"]
                                    print(f"  Holding {h_code}: weight={h_weight}, change={change}%")
                                    total_weighted_change += change * h_weight
                                    total_weight += h_weight
                            
                            if total_weight > 0:
                                # Calculate estimated change of the top 10 part
                                # top10_avg_change = total_weighted_change / total_weight
                                
                                # Estimate Total Fund Change
                                # Heuristic: Assume the rest of the portfolio moves at 50% correlation to Top 10
                                # Smart Change = (Top 10 Contribution) + (Rest Weight * 0.5 * Top 10 Average Change)
                                
                                top10_contribution = total_weighted_change # sum(change * weight)
                                avg_change = total_weighted_change / total_weight
                                print(f"  Total Weight: {total_weight}, Weighted Avg Change: {avg_change}%")
                                rest_weight = 100 - total_weight
                                rest_contribution = rest_weight * (avg_change * 0.5)
                                
                                smart_fluctuation = (top10_contribution + rest_contribution) / 100 # Normalize to %
                                
                                # Decide how much to trust Smart Estimate vs TianTian Estimate
                                if total_weight >= 80:
                                    # High coverage (e.g. ETF Feeders): Trust Smart Estimate 100%
                                    print(f"  High Coverage ({total_weight}%): Using Smart Estimate {smart_fluctuation:.2f}%")
                                    fluctuation = round(smart_fluctuation, 2)
                                else:
                                    # Partial coverage: Blend with TianTian (50/50)
                                    # This smoothes out data delays and volatility
                                    blended_fluctuation = (fluctuation + smart_fluctuation) / 2
                                    print(f"  Partial Coverage ({total_weight}%): Blending {fluctuation:.2f}% with {smart_fluctuation:.2f}% -> {blended_fluctuation:.2f}%")
                                    fluctuation = round(blended_fluctuation, 2)
                                
                                # Update current_nav based on blended fluctuation
                                # current_nav = prev_nav * (1 + fluctuation/100)
                                current_nav = round(prev_nav * (1 + fluctuation/100), 4)

                        # Calculate Daily Gain using prev_nav (dwjz)
                        # This is the most accurate base
                        daily_gain = round((current_nav - prev_nav) * fund["amount"], 2)

                     else:
                        # Fallback to simulation
                        current_nav = round(current_nav, 4)
                        fluctuation = round(fluctuation, 2)
                        daily_gain = round((current_nav * fund["amount"]) * (fluctuation/100), 2)

                # Calculations
                market_value = round(current_nav * fund["amount"], 2)
                holding_gain = round((current_nav - fund["cost"]) * fund["amount"], 2)
                holding_yield = round((current_nav - fund["cost"]) / fund["cost"] * 100, 2)
                
                results.append({
                    "id": fund["id"],
                    "code": fund["code"],
                    "name": fund["name"],
                    "cost": fund["cost"],
                    "current_nav": current_nav,
                    "estimate_change": fluctuation,
                    "holding_amount": fund["amount"],
                    "market_value": market_value,
                    "holding_gain": holding_gain,
                    "holding_yield": holding_yield,
                    "daily_gain": daily_gain
                })
                
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
            self.end_headers()
            self.wfile.write(json.dumps(results).encode())
            return
            
        if path == "/api/funds/info":
            fund_code = query.get('code', [None])[0]
            if not fund_code:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(json.dumps({"error": "Missing code"}).encode())
                return
                
            info = fetch_fund_info(fund_code)
            if info:
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps(info).encode())
            else:
                self.send_response(404)
                self.end_headers()
                self.wfile.write(json.dumps({"error": "Fund not found"}).encode())
            return

        if path == "/api/market/recommend_new_stocks":
            results = []
            # Realistic A-share new stocks
            new_stocks_data = [
                {"code": "603288", "name": "海天瑞声", "issue_price": 12.94},
                {"code": "301558", "name": "三态股份", "issue_price": 7.33},
                {"code": "001380", "name": "华曙高科", "issue_price": 10.66},
                {"code": "688536", "name": "思瑞浦", "issue_price": 11.71},
                {"code": "301258", "name": "中一科技", "issue_price": 13.56}
            ]
            
            for stock in new_stocks_data:
                price = stock["issue_price"] * random.uniform(1.2, 3.0)
                change_percent = random.uniform(20, 200)
                
                # Generate Analysis Detail (Reused logic for consistency)
                analysis = {
                    "summary": f"{stock['name']} ({stock['code']}) 上市表现强劲，当前涨幅 {round(change_percent, 2)}%。",
                    "news_sentiment": {
                        "score": round(random.uniform(0.5, 0.9), 2),
                        "good_news": [
                            "行业赛道处于高景气周期。",
                            "核心技术具有较高壁垒。",
                            "机构超额认购倍数较高。"
                        ],
                        "bad_news": [
                            "发行估值相对行业平均略高。",
                            "短期换手率过高，需注意波动。"
                        ]
                    },
                    "next_day_forecast": {
                        "trend": "看涨",
                        "target_price": round(price * 1.1, 2),
                        "probability": "高"
                    },
                    "auction_strategy_925": f"若开盘涨幅小于 {round(change_percent * 0.9, 2)}%，可考虑低吸。若高开过多，注意获利盘抛压。"
                }

                results.append({
                    "code": stock["code"],
                    "name": stock["name"],
                    "listing_date": datetime.now().strftime("%Y-%m-%d"),
                    "issue_price": stock["issue_price"],
                    "latest_price": round(price, 2),
                    "change_percent": round(change_percent, 2),
                    "turnover_rate": round(random.uniform(30, 80), 2),
                    "recommendation_reason": random.choice(["强力买入！资金疯狂涌入，即将暴涨！", "严重低估！主力大举扫货，翻倍潜力！", "极度看好！突破在即，不买后悔！"]),
                    "risk_level": "中高",
                    "analysis": analysis
                })
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
            self.end_headers()
            self.wfile.write(json.dumps(results).encode())
            return

        self.send_response(404)
        self.end_headers()

    def do_POST(self):
        parsed_path = urllib.parse.urlparse(self.path)
        path = parsed_path.path.rstrip('/')

        if path == "/api/holdings":
            try:
                content_length = int(self.headers.get('Content-Length', 0))
                if content_length == 0:
                    print("Error: Zero content length")
                    self.send_error(400, "Body required")
                    return

                post_data = self.rfile.read(content_length)
                try:
                    data = json.loads(post_data.decode('utf-8'))
                except json.JSONDecodeError as e:
                    print(f"JSON Decode Error: {e}")
                    self.send_error(400, "Invalid JSON")
                    return

                print(f"Received holding data: {data}")
                
                global holding_id_counter
                data['id'] = holding_id_counter
                data['created_at'] = datetime.utcnow().isoformat()
                holding_id_counter += 1
                holdings.append(data)
                save_data()
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps(data).encode())
            except Exception as e:
                print(f"Error in do_POST: {e}")
                import traceback
                traceback.print_exc()
                self.send_response(500)
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode())
            return
            
        if path == "/api/funds/holdings":
            try:
                content_length = int(self.headers.get('Content-Length', 0))
                if content_length == 0:
                    self.send_error(400, "Body required")
                    return

                post_data = self.rfile.read(content_length)
                try:
                    data = json.loads(post_data.decode('utf-8'))
                except json.JSONDecodeError as e:
                    self.send_error(400, "Invalid JSON")
                    return

                global fund_id_counter
                data['id'] = fund_id_counter
                fund_id_counter += 1
                funds_holdings.append(data)
                save_data()
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps(data).encode())
            except Exception as e:
                print(f"Error in fund POST: {e}")
                self.send_response(500)
                self.end_headers()
            return

        self.send_response(404)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
    
    def do_DELETE(self):
        parsed_path = urllib.parse.urlparse(self.path)
        path = parsed_path.path.rstrip('/')
        
        if path.startswith("/api/holdings/"):
            try:
                holding_id = int(path.split("/")[-1])
                global holdings
                holdings = [h for h in holdings if h['id'] != holding_id]
                save_data()
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps({"message": "Deleted"}).encode())
            except:
                self.send_response(400)
                self.end_headers()
            return
            
        if path.startswith("/api/funds/holdings/"):
            try:
                fund_id = int(path.split("/")[-1])
                global funds_holdings
                funds_holdings = [f for f in funds_holdings if f['id'] != fund_id]
                save_data()
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps({"message": "Deleted"}).encode())
            except:
                self.send_response(400)
                self.end_headers()
            return

        self.send_response(404)
        self.end_headers()

class ThreadingTCPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    daemon_threads = True

if __name__ == "__main__":
    with ThreadingTCPServer(("", PORT), StockHandler) as httpd:
        print(f"Serving at port {PORT}")
        httpd.serve_forever()
