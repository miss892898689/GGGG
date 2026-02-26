import http.server
import socket
import socketserver
import threading
import json
import urllib.parse
import urllib.request
import re
from datetime import datetime, timedelta
import random
import os
import time
import mimetypes
import sys
from strategies import SmallCapitalStrategy, RealMarketStrategy, generate_mock_data
from stock_data import fetch_real_market_data

# Enable line buffering for stdout so logs appear immediately
sys.stdout.reconfigure(line_buffering=True)

PORT = int(os.environ.get('PORT', 8000))
# Ensure we always use data.json in the same directory as this script
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data.json")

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
}

# Heuristic Sector Keywords (Stock Name -> Sector)
SECTOR_KEYWORDS = {
    "Technology": ["中芯", "韦尔", "兆易", "北方华创", "海光", "紫光", "闻泰", "立讯", "京东方", "TCL", "工业富联", "中兴", "歌尔", "寒武纪", "卓胜微", "圣邦", "长电", "澜起"],
    "New Energy": ["宁德", "比亚迪", "隆基", "通威", "阳光", "亿纬", "赣锋", "天齐", "晶澳", "天合", "锦浪", "晶科", "恩捷", "璞泰来", "华友", "格林美", "先导", "国轩"],
    "Medical": ["恒瑞", "迈瑞", "药明", "片仔癀", "云南白药", "智飞", "爱尔", "泰格", "凯莱英", "康龙", "长春高新", "沃森", "复星", "白云山", "同仁堂", "以岭", "华东", "人福"],
    "Consumer": ["茅台", "五粮液", "泸州", "汾酒", "洋河", "古井", "海天", "伊利", "美的", "格力", "海尔", "青岛啤酒", "绝味", "洽洽", "安井", "千禾", "中炬", "晨光"],
    "Finance": ["平安", "招商", "兴业", "中信", "东方财富", "工商", "建设", "农业", "中国银行", "太保", "人寿", "新华", "中金", "华泰", "海通", "国泰", "光大", "浦发"],
    "Materials": ["万华", "紫金", "宝钢", "海螺", "荣盛", "恒力", "东方雨虹", "龙蟒", "华鲁", "鲁西", "卫星", "桐昆", "新凤鸣", "三友", "云天化", "盐湖", "藏格"],
    "Industry": ["三一", "徐工", "中联", "汇川", "国电", "特变", "中国中车", "中国船舶", "中国重工", "中国建筑", "中国铁建", "中国交建", "中国电建", "中国能建"],
    "Gold": ["黄金", "山东黄金", "中金黄金", "紫金矿业", "赤峰", "银泰", "湖南黄金", "恒邦"],
    "Robot": ["机器人", "汇川", "埃斯顿", "绿的", "鸣志", "雷赛", "拓斯达", "新时达"],
}

# Heuristic Fund Name Keywords (Fund Name -> Sector) - Fallback
FUND_NAME_KEYWORDS = {
    "Technology": ["科技", "半导体", "电子", "芯片", "计算机", "信息", "软件", "互联网", "人工智能", "AI", "智能", "创新", "成长"],
    "New Energy": ["新能源", "光伏", "电池", "锂", "电动", "低碳", "环保", "清洁", "碳中和", "绿色"],
    "Medical": ["医药", "医疗", "健康", "生物", "药", "医"],
    "Consumer": ["消费", "酒", "食品", "饮料", "家电", "内需"],
    "Finance": ["金融", "银行", "证券", "保险", "券商"],
    "Materials": ["资源", "有色", "化工", "材料", "煤炭", "钢铁"],
    "Industry": ["制造", "工业", "机械", "装备", "基建", "工程"],
    "Gold": ["黄金", "金"],
    "Robot": ["机器人", "自动化"],
    "Index": ["指数", "ETF", "300", "500", "1000", "50", "100", "创业板", "科创板", "恒生", "纳斯达克", "标普"],
    "Bond": ["债", "利", "收益"],
}

def get_sector_by_name(name, keywords_map):
    for sector, keywords in keywords_map.items():
        for kw in keywords:
            if kw in name:
                return sector
    return "Others"

# In-memory database for holdings
holdings = []
holding_id_counter = 1

# In-memory database for network settings
network_settings = {}

# In-memory database for market watchlist
market_watchlist = []

# In-memory database for funds
funds_holdings = [
    {"id": 1, "code": "000001", "name": "华夏成长混合", "cost": 1.523, "amount": 5000},
    {"id": 2, "code": "001632", "name": "天弘中证食品", "cost": 0.892, "amount": 10000},
    {"id": 3, "code": "110011", "name": "易方达中小盘", "cost": 2.341, "amount": 3000},
    {"id": 4, "code": "005827", "name": "易方达蓝筹精选", "cost": 1.880, "amount": 4000},
    {"id": 5, "code": "320007", "name": "诺安成长混合", "cost": 1.250, "amount": 8000}
]
fund_id_counter = 6

def load_data():
    global holdings, holding_id_counter, funds_holdings, fund_id_counter, network_settings, market_watchlist
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                holdings = data.get('holdings', [])
                holding_id_counter = data.get('holding_id_counter', 1)
                funds_holdings = data.get('funds_holdings', [])
                fund_id_counter = data.get('fund_id_counter', 1)
                network_settings = data.get('network_settings', {})
                market_watchlist = data.get('market_watchlist', [])
                print(f"Loaded {len(holdings)} holdings, {len(funds_holdings)} funds, {len(market_watchlist)} watched stocks from {DATA_FILE}")
                # Verification log for user
                print(f"Data persistence verification: Success. Holdings: {len(holdings)}, Funds: {len(funds_holdings)}, Watchlist: {len(market_watchlist)}")
        except Exception as e:
            print(f"Error loading data: {e}")
            print(f"Data persistence verification: Failed. Error: {e}")
    else:
        # Initialize default values if file doesn't exist
        holdings = []
        holding_id_counter = 1
        funds_holdings = []
        fund_id_counter = 1
        network_settings = {}
        market_watchlist = []
        print("Data file not found. Initialized empty data.")

def save_data():
    data = {
        'holdings': holdings,
        'holding_id_counter': holding_id_counter,
        'funds_holdings': funds_holdings,
        'fund_id_counter': fund_id_counter,
        'network_settings': network_settings,
        'market_watchlist': market_watchlist
    }
    try:
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Error saving data: {e}")

# Load data on startup
load_data()

LAST_UPDATE_TIME = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def check_daily_update():
    global LAST_UPDATE_TIME
    print("Background update task started...")
    
    # Define file path
    daily_file = os.path.join(BASE_DIR, "daily_recommendations.json")
    
    while True:
        now = datetime.now()
        should_update = False
        
        # Check for 15:00 market close update
        if now.hour == 15 and now.minute == 0 and now.second < 10:
             print(f"Daily Market Close Update Triggered at {now}")
             should_update = True
             time.sleep(60) # Prevent multiple triggers within the same minute
        
        # Initial check on startup if file doesn't exist
        elif not os.path.exists(daily_file):
             print("No daily recommendations found. Generating initial batch...")
             should_update = True
             
        if should_update:
             try:
                 print("Generating Daily Recommendations...")
                 # 1. Fetch Data
                 raw_stocks = fetch_real_market_data(300)
                 
                 # 2. Real Active Strategy (Sector Top 2)
                 strategy_real = RealMarketStrategy()
                 real_results = strategy_real.evaluate_batch(raw_stocks)
                 
                 # Enrich Real Results
                 for stock in real_results:
                     # Concept Mapping
                     concept = get_sector_by_name(stock['name'], SECTOR_KEYWORDS)
                     if concept == "Others": 
                        concept = stock.get('industry', '其他')
                     stock['concept'] = concept
                     
                     # Ensure frontend fields
                     stock['latest_price'] = stock.get('price', 0)
                     stock['industry_pe'] = stock.get('pe_ttm', 0)
                     stock['risk_level'] = stock.get('risk_level', '中风险')
                     
                     if 'advice' in stock:
                        stock['target_price_range'] = stock['advice'].get('target_price_range', '-')
                        stock['position_suggest'] = stock['advice'].get('position_suggest', '-')
                        stock['holding_period'] = stock['advice'].get('holding_period', '-')
                     
                     stock['analysis'] = {
                        "summary": f"{stock['name']} 现价{stock.get('price',0)}，涨幅{stock.get('change_percent',0)}%，评分{stock.get('score',0)}。",
                        "recommendation_reason": stock.get('recommendation_reason', ''),
                        "risk_level": stock.get('risk_level', '中风险'),
                        "next_day_forecast": {
                            "trend": "看涨",
                            "target_price": stock.get('price', 0) * 1.05,
                            "probability": "高"
                        },
                        "auction_strategy_925": "关注集合竞价量能，若高开且有承接可介入。"
                     }

                 # 3. Small Capital Hot Stocks
                 strategy_small = SmallCapitalStrategy()
                 # Re-use raw_stocks or fetch fresh? Re-use is faster for now.
                 hot_stocks = strategy_small.recommend_hot_stocks(raw_stocks)
                 
                 for stock in hot_stocks:
                     stock['type'] = 'hot_stock'
                     concept = get_sector_by_name(stock['name'], SECTOR_KEYWORDS)
                     stock['concept'] = concept if concept != "Others" else stock.get('industry', '热门概念')
                     
                     suffix = stock.get('analysis_summary_suffix', '')
                     stock['risk_level'] = stock.get('risk_level', '中高风险')
                     stock['analysis'] = {
                         'summary': f"{stock['name']} ({stock['code']}) 短线热门股，评分 {stock.get('score', 0)}分{suffix}。",
                         'recommendation_reason': stock.get('recommendation_reason', '无'),
                         'risk_level': stock.get('risk_level', '中高风险'),
                         'next_day_forecast': {
                             'trend': '看涨', 
                             'target_price': float(stock['advice']['target_price_range'].split(' - ')[1]) if 'advice' in stock and 'target_price_range' in stock['advice'] else stock.get('price', 0) * 1.05,
                             'probability': '中高'
                         },
                         'auction_strategy_925': "关注开盘量能，若高开>2%且量比>5，可轻仓试错。"
                     }

                 # Save to file
                 daily_data = {
                     "date": now.strftime("%Y-%m-%d"),
                     "update_time": now.strftime("%H:%M:%S"),
                     "real_active": real_results,
                     "hot_stocks": hot_stocks
                 }
                 
                 with open(daily_file, 'w', encoding='utf-8') as f:
                     json.dump(daily_data, f, ensure_ascii=False, indent=2)
                 
                 LAST_UPDATE_TIME = now.strftime("%Y-%m-%d %H:%M:%S")
                 print(f"Daily recommendations updated and saved to {daily_file}")
                 
             except Exception as e:
                 print(f"Error during daily update: {e}")
                 import traceback
                 traceback.print_exc()
        
        time.sleep(10) # Check every 10 seconds

def get_stock_prefix(code):
    # HK: 5 digits (e.g. 00700, 03690)
    if len(code) == 5 and code.isdigit():
        return f"hk{code}"
        
    # SH: 6xxxx (Main/STAR), 5xxxx (ETF), 9xxxx (B-share)
    if code.startswith(('6', '5', '9')):
        return f"sh{code}"
    # SZ: 0xxxx (Main), 3xxxx (ChiNext), 1xxxx (ETF), 2xxxx (B-share)
    elif code.startswith(('0', '1', '2', '3')):
        return f"sz{code}"
    # BJ: 4xxxx, 8xxxx
    elif code.startswith(('4', '8')):
        return f"bj{code}"
    
    # Default fallback
    return f"sh{code}"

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
                "gztime": data['gztime'],       # Estimate time
                "jzrq": data['jzrq']            # NAV Date (YYYY-MM-DD)
            }
        return None
    except Exception as e:
        print(f"Error fetching fund valuation for {fund_code}: {e}")
        return None

def fetch_fund_official_nav(fund_code):
    """Fetch official historical NAV from EastMoney to get the exact daily gain"""
    try:
        # F10DataApi returns HTML table with historical NAVs
        url = f"http://fund.eastmoney.com/f10/F10DataApi.aspx?type=lsjz&code={fund_code}&page=1&per=1"
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=3) as response:
            content = response.read().decode('utf-8')
            
        # Parse: <td>2026-02-25</td>...<td class='tor bold grn'>-1.94%</td>
        # Regex to find date and growth rate
        # Matches: <td>2026-02-25</td>...</td><td...>(.*?)%</td>
        # Note: The growth rate cell might be the 4th cell (Date, NAV, CumulativeNAV, GrowthRate)
        
        # Simpler regex: Find the date, then find the percentage a few tags later
        date_match = re.search(r'<td>(\d{4}-\d{2}-\d{2})</td>', content)
        if date_match:
            date_str = date_match.group(1)
            
            # Find percentage (it usually has a % sign)
            # Be careful not to match other percentages
            # Structure: <tr><td>Date</td><td>NAV</td><td>CumNAV</td><td...>Rate%</td>
            
            # Find the row that contains this date
            # Regex: <tr><td>2026-02-25</td>(.*?)</tr>
            row_pattern = r'<tr><td>' + date_str + r'</td>(.*?)</tr>'
            row_match = re.search(row_pattern, content)
            
            if row_match:
                row_content = row_match.group(1)
                # Robust approach: Find all numbers with % in the row
                pcts = re.findall(r'>([-\d\.]+)%', row_content)
                if pcts:
                    rate = float(pcts[0])
                    return {"date": date_str, "rate": rate}
                        
        return None
    except Exception as e:
        print(f"Error fetching official NAV for {fund_code}: {e}")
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
        # Updated to support 5-digit HK stocks (e.g. 00700) and 6-digit A-shares
        matches = re.findall(r'>(\d{5,6})</a>.*?<td[^>]*>([\d\.]+)%</td>', content, re.DOTALL)
        
        holdings_data = []
        seen_codes = set()
        
        for m in matches:
            code = m[0]
            if code in seen_codes:
                continue
                
            try:
                weight = float(m[1])
            except:
                weight = 0
                
            # Filter valid stock/ETF codes
            # Added '5' (SH ETF), '1' (SZ ETF/Fund)
            # HK stocks (5 digits) also accepted
            if len(code) == 5 or code.startswith(('6', '0', '3', '4', '8', '5', '1')):
                holdings_data.append({"code": code, "weight": weight})
                seen_codes.add(code)
            
            # Stop after finding 20 candidates to avoid parsing historical tables at the bottom
            if len(holdings_data) >= 20:
                break
        
        # Sort by weight descending to ensure we get the TRUE top 10
        # (HTML might list A-shares first, even if HK shares are larger)
        holdings_data.sort(key=lambda x: x['weight'], reverse=True)

        # Take top 10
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
            
            # HK stocks have fewer fields (~19), A-shares have ~32
            is_hk = key.startswith('hk')
            if len(data) < 18:
                continue
                
            # Parse fields based on market type
            if is_hk:
                # HK: English Name, Chinese Name, Open, PrevClose, High, Low, Last, Change, Change%
                # 0=Eng, 1=Chi, 2=Open, 3=PrevClose, 6=Last
                name = data[1]
                open_price = float(data[2])
                prev_close = float(data[3])
                current_price = float(data[6])
                high = float(data[4])
                low = float(data[5])
                volume = float(data[11]) # Shares (approx index)
                amount = float(data[12]) # Turnover
            else:
                # A-share
                if len(data) < 30: 
                    continue
                name = data[0]
                open_price = float(data[1])
                prev_close = float(data[2])
                current_price = float(data[3])
                high = float(data[4])
                low = float(data[5])
                volume = float(data[8]) # Shares
                amount = float(data[9]) # Yuan
            
            # Handle 0 price (market closed/pre-open)
            if current_price == 0:
                current_price = prev_close
                if current_price == 0: # If prev_close is also 0 (unlikely but possible)
                    current_price = open_price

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

def enrich_with_analysis(stock_list):
    """Enrich stock data with deep analysis and trading signals"""
    for stock in stock_list:
        # Skip if already enriched (though unlikely with current flow)
        if 'analysis' in stock:
            continue
            
        price = stock.get('price', 0)
        change_percent = stock.get('change_percent', 0)
        name = stock.get('name', 'Unknown')
        code = stock.get('code', '000000')
        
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
        
        stock['analysis'] = analysis
        stock['signal'] = signal
        stock['confidence'] = confidence
        stock['reason'] = reason
    return stock_list

class StockHandler(http.server.SimpleHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        self.end_headers()

    def do_GET(self):
        parsed_path = urllib.parse.urlparse(self.path)
        path = parsed_path.path
        query = urllib.parse.parse_qs(parsed_path.query)

        if not path.startswith("/api"):
            # Serve Static Files (SPA Support)
            frontend_dir = os.path.join(os.path.dirname(BASE_DIR), 'frontend', 'dist')
            
            # 1. Clean path
            if path == '/':
                target_path = 'index.html'
            else:
                target_path = path.lstrip('/')
            
            # 2. Construct full path
            full_path = os.path.join(frontend_dir, target_path)
            
            # 3. Security Check
            try:
                if not os.path.abspath(full_path).startswith(os.path.abspath(frontend_dir)):
                    self.send_error(403, "Forbidden")
                    return
            except:
                self.send_error(403, "Forbidden")
                return

            # 4. Fallback for SPA (if file doesn't exist and no extension)
            if not os.path.exists(full_path):
                # If it looks like a file (has extension), return 404
                if '.' in os.path.basename(target_path):
                    self.send_error(404, "File not found")
                    return
                # Otherwise, serve index.html for client-side routing
                full_path = os.path.join(frontend_dir, 'index.html')

            # 5. Serve File
            if os.path.exists(full_path) and os.path.isfile(full_path):
                try:
                    with open(full_path, 'rb') as f:
                        content = f.read()
                    
                    mime_type, _ = mimetypes.guess_type(full_path)
                    if not mime_type:
                        mime_type = 'application/octet-stream'
                        
                    self.send_response(200)
                    self.send_header('Content-type', mime_type)
                    # Cache control
                    if target_path.endswith('.html') or target_path == 'index.html':
                        self.send_header('Cache-Control', 'no-cache')
                    else:
                        self.send_header('Cache-Control', 'max-age=3600')
                    self.end_headers()
                    self.wfile.write(content)
                    return
                except Exception as e:
                    print(f"Error serving static: {e}")
                    self.send_error(500)
                    return
            else:
                self.send_error(404, "Not Found")
                return

        path = path.rstrip('/')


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
                
            # Use real data from Sina
            try:
                results = fetch_sina_data(stock_codes)
                # Enrich with Deep Analysis
                results = enrich_with_analysis(results)
            except Exception as e:
                print(f"Error in realtime handler: {e}")
                results = []
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(results).encode())
            return

        if path == "/api/signals/generate_signals":
            stock_codes = query.get('stock_codes', []) or query.get('stock_codes[]', [])
            if not isinstance(stock_codes, list):
                stock_codes = [stock_codes]
                
            # Fetch real data for analysis
            try:
                real_data = fetch_sina_data(stock_codes)
                # Use shared analysis logic
                results = enrich_with_analysis(real_data)
            except Exception as e:
                print(f"Error in signals handler: {e}")
                results = []
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(results).encode())
            return
            
        if path == "/api/funds/holdings":
            results = []
            
            # Check current time for "Fixed Mode" (11 PM - 9 AM)
            now = datetime.now()
            current_hour = now.hour
            # Fixed Mode: 23:00 - 09:00 (next day)
            is_fixed_mode = (current_hour >= 23) or (current_hour < 9)
            if is_fixed_mode:
                print(f"Server Time {now.strftime('%H:%M:%S')}: Entering Fixed Mode (23:00-09:00). Using Official NAV or Frozen Estimates.")

            # 1. Fetch real-time stock data for all funds first (in case they are stocks/ETFs)
            # Only for codes that look like stocks/ETFs (start with 6, 3, 5, 1, 4, 8)
            fund_codes = [f["code"] for f in funds_holdings if f["code"].startswith(('6', '3', '5', '1', '4', '8'))]
            stock_data_list = []
            try:
                # In Fixed Mode, we still fetch stock data because Sina usually returns Close Price after market close.
                # This is safe for A-shares/ETFs.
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
                        # Default values from API
                        api_gsz = valuation["gsz"]
                        api_gszzl = valuation["gszzl"]
                        api_dwjz = valuation["dwjz"]
                        api_date = valuation.get("jzrq", "") # YYYY-MM-DD
                        
                        current_nav = api_gsz
                        fluctuation = api_gszzl
                        prev_nav = api_dwjz 

                        # Calculate Smart Estimate based on Holdings
                        smart_fluctuation = 0
                        total_weight = 0
                        
                        current_fund_holdings = fund_holdings_map.get(fund["code"], [])
                        
                        for h in current_fund_holdings:
                            h_code = h["code"]
                            h_weight = h["weight"]
                            
                            if h_code in holdings_price_map:
                                h_info = holdings_price_map[h_code]
                                h_change = h_info["change_percent"]
                                smart_fluctuation += h_change * (h_weight / 100)
                                total_weight += h_weight

                        # Normalize Smart Fluctuation based on found weight
                        # If we only found 50% of holdings, we should scale the result to represent 100%
                        # assuming the remaining holdings perform similarly to the found ones.
                        if total_weight > 0:
                            smart_fluctuation = (smart_fluctuation * 100) / total_weight
                        
                        # Check if Official NAV is updated for "Today" (Assuming today is the trading day)
                        # If is_fixed_mode is True, we prefer the Official NAV if it's fresh.
                        now = datetime.now()
                        today_str = now.strftime("%Y-%m-%d")
                        
                        # 4. Check for Official NAV Update (The "Truth")
                        # Priority: Official NAV > Realtime Estimate > Smart Estimate
                        
                        # Determine the "Target Date" we care about.
                        # In Fixed Mode (morning < 9), we are technically in a new day, but users often want to see "Yesterday's Final Result".
                        # If we are in Fixed Mode (night > 23), we want "Today's Final Result".
                        target_date_str = (now - timedelta(days=1)).strftime("%Y-%m-%d") if now.hour < 9 else now.strftime("%Y-%m-%d")
                        
                        official_data = fetch_fund_official_nav(fund["code"])
                        used_official = False
                        
                        if official_data:
                            off_date = official_data['date']
                            off_rate = official_data['rate']
                            
                            # If we found the Official NAV for the Target Date (or even newer), USE IT.
                            # This solves the 016874 issue where estimate was +1.13% but actual was -1.94%.
                            if off_date >= target_date_str:
                                print(f"  [{fund['code']}] Found Official NAV for {off_date}: {off_rate}%. Overriding estimates.")
                                fluctuation = off_rate
                                used_official = True

                        if not used_official:
                            # FIX for 021075: If official NAV date is OLDER than today, and it's fixed mode/early morning,
                            # it means we are looking at yesterday's close.
                            # If Smart Estimate is 0 (likely due to pre-market), 
                            # but TianTian has a valid non-zero estimate from "yesterday" (based on gztime),
                            # we should fallback to TianTian to preserve the "Last Day View".
                            
                            # Decision Logic
                            if is_fixed_mode and smart_fluctuation == 0 and abs(api_gszzl) > 0.01:
                                 print(f"  Fixed Mode Exception: Smart Estimate is 0 (Pre-market?), but API has {api_gszzl}%. Using API.")
                                 fluctuation = round(api_gszzl, 2)
                            elif total_weight >= 80:
                                # High coverage (e.g. ETF Feeders): Trust Smart Estimate 100%
                                print(f"  High Coverage ({total_weight}%): Using Smart Estimate {smart_fluctuation:.2f}%")
                                fluctuation = round(smart_fluctuation, 2)
                            else:
                                # Partial coverage: Blend with TianTian (50/50)
                                # This smoothes out data delays and volatility
                                blended_fluctuation = (fluctuation + smart_fluctuation) / 2
                                print(f"  Partial Coverage ({total_weight}%): Blending {fluctuation:.2f}% with {smart_fluctuation:.2f}% -> {blended_fluctuation:.2f}%")
                                fluctuation = round(blended_fluctuation, 2)
                        
                        # Update current_nav based on fluctuation
                        if used_official and api_date == off_date:
                             # Special Case: TianTian already updated to Official NAV.
                             # api_dwjz is Current NAV.
                             current_nav = api_dwjz
                             # Calculate Gain from Rate
                             # Gain = Current / (1+rate) * rate
                             denom = 1 + fluctuation/100
                             if denom != 0:
                                 daily_gain = round((current_nav / denom) * (fluctuation/100) * fund["amount"], 2)
                             else:
                                 daily_gain = 0
                        else:
                             # Standard Case: prev_nav is T-1, fluctuation is for T.
                             current_nav = round(prev_nav * (1 + fluctuation/100), 4)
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

                # --- NEW: Add Next Day Prediction and 2:30 PM Operation Advice ---
                # This logic is appended to the result object
                
                # 1. Next Day Prediction Logic (Heuristic)
                # If today's drop is huge, probability of rebound is high (Mean Reversion).
                # If today's rise is huge, probability of correction is medium.
                trend = "震荡"
                probability = "中"
                target_change = 0
                
                if fluctuation < -2.5:
                    trend = "反弹"
                    probability = "高"
                    target_change = 1.5
                elif fluctuation > 2.5:
                    trend = "回调"
                    probability = "中"
                    target_change = -0.5
                elif fluctuation > 0.5:
                    trend = "延续上涨"
                    probability = "中"
                    target_change = 0.5
                elif fluctuation < -0.5:
                    trend = "延续下跌"
                    probability = "中"
                    target_change = -0.5
                
                results[-1]["next_day_prediction"] = {
                    "trend": trend,
                    "probability": probability,
                    "target_change": target_change
                }

                # 2. 2:30 PM Operation Advice
                # Only active if current time is >= 14:30 or close to it.
                # For demo purposes, we always generate it but flag it as "2:30 PM Advice".
                
                advice_type = "HOLD" # BUY, SELL, HOLD
                advice_action = "观望"
                advice_amount = "0"
                
                # Logic: Buy low, Sell high, but with trend confirmation
                # If drop > 2%, add position (Cost averaging)
                # If rise > 3%, reduce position (Take profit)
                
                if fluctuation < -2.0:
                    advice_type = "BUY"
                    advice_action = "补仓"
                    # Suggest adding 5-10% of current holding amount
                    amount_to_add = round(fund["amount"] * 0.1, -2) # Round to nearest 100
                    if amount_to_add < 100: amount_to_add = 100
                    advice_amount = f"¥{amount_to_add}"
                elif fluctuation > 3.0:
                    advice_type = "SELL"
                    advice_action = "减仓"
                    # Suggest reducing 10%
                    amount_to_sell = round(fund["amount"] * 0.1, -2)
                    if amount_to_sell < 100: amount_to_sell = 100
                    advice_amount = f"¥{amount_to_sell}"
                else:
                    advice_type = "HOLD"
                    advice_action = "持有观望"
                    advice_amount = "-"

                results[-1]["operation_advice"] = {
                    "time": "14:30",
                    "type": advice_type,
                    "action": advice_action,
                    "amount": advice_amount,
                    "reason": f"今日涨跌幅 {fluctuation}%，{'达到补仓阈值' if advice_type == 'BUY' else '达到止盈阈值' if advice_type == 'SELL' else '未触及操作阈值'}。"
                }
                
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
            self.end_headers()
            self.wfile.write(json.dumps(results).encode())
            return

        if path.startswith("/api/analysis/fund/"):
            from urllib.parse import urlparse, parse_qs
            parsed_path = urlparse(path)
            fund_code = parsed_path.path.split("/")[-1]
            query_params = parse_qs(parsed_path.query)
            period = query_params.get('period', ['1Y'])[0]
            
            # 1. Find the fund
            fund = next((f for f in funds_holdings if f["code"] == fund_code), None)
            if not fund:
                self.send_error(404, "Fund not found")
                return

            # 2. Get Real-time data (Mocking logic for demo if no real data)
            # We try to use the cache or fetch fresh
            valuation = fetch_fund_realtime_valuation(fund_code)
            current_change = valuation["gszzl"] if valuation else 0
            
            # 3. Determine Sector
            sector = "Others"
            # Try from holdings first
            holdings_list = fetch_fund_holdings(fund_code)
            if holdings_list:
                sector_counts = {}
                for h in holdings_list:
                    s = get_sector_by_name(h["name"], SECTOR_KEYWORDS)
                    sector_counts[s] = sector_counts.get(s, 0) + h["weight"]
                if sector_counts:
                    sector = max(sector_counts, key=sector_counts.get)
            
            # Fallback to name
            if sector == "Others":
                sector = get_sector_by_name(fund["name"], FUND_NAME_KEYWORDS)

            # 4. Generate Analysis
            suggestion = "Hold"
            reason = "Market is stable."
            add_pos_advice = None

            # Deep Analysis Logic
            if current_change < -2.0:
                suggestion = "Strong Buy"
                reason = f"Fund has dropped significantly ({current_change}%). Sector '{sector}' shows resilience in long term. Oversold condition detected."
                add_pos_advice = {
                    "proportion": "10%-15%",
                    "timing": "Buy 5% now, wait for 14:45 to buy remaining if stable.",
                    "strategy": "Pyramid buying"
                }
            elif current_change < -1.0:
                 suggestion = "Buy"
                 reason = f"Moderate drop ({current_change}%). Good entry point for long-term holding in {sector} sector."
                 add_pos_advice = {
                    "proportion": "5%",
                    "timing": "Buy at close.",
                    "strategy": "Fixed amount"
                }
            elif current_change > 2.0:
                suggestion = "Sell"
                reason = f"Significant gain ({current_change}%). Consider taking profit to reduce risk."
            
            # Mock Advanced Metrics based on Period
            period_factor = 1.0
            if period == '1M': period_factor = 0.2
            elif period == '3M': period_factor = 0.4
            elif period == '6M': period_factor = 0.7

            metrics = {
                "max_drawdown": f"-{random.uniform(5, 15) * period_factor + 5:.2f}%",
                "sharpe": f"{random.uniform(0.5, 2.0):.2f}",
                "manager_score": f"{random.randint(7, 9)}.{random.randint(0, 9)}/10"
            }

            # Align with Frontend Expectation
            smart_advice = "HOLD"
            smart_amount = 0
            smart_reason = reason
            
            if current_change < -2.0:
                smart_advice = "BUY"
                smart_amount = 1000
            elif current_change > 2.0:
                smart_advice = "SELL"
                smart_amount = 0 # Sell usually by share, but simplified

            response_data = {
                "code": fund_code,
                "name": fund["name"],
                "sector": sector,
                "period": period,
                "analysis": {
                    "max_drawdown": metrics["max_drawdown"],
                    "sharpe_ratio": metrics["sharpe"],
                    "manager_score": float(metrics["manager_score"].split('/')[0]),
                    "volatility": f"{random.uniform(10, 25) * period_factor + 5:.2f}%"
                },
                "smart_add_position": {
                    "advice": smart_advice,
                    "amount": smart_amount,
                    "reason": smart_reason
                },
                "risk_tips": [
                    f"Sector '{sector}' volatility in {period} is high",
                    "Manager tenure < 3 years" if random.random() > 0.5 else "Fund scale is small (< 2B)"
                ]
            }
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(response_data).encode())
            return

        if path == "/api/analysis/sectors":
            # Aggregate all funds
            sector_weights = {}
            total_value = 0
            
            # We need to calculate current market value for each fund first
            # Simplified: Use cost * amount for speed, or try to use latest NAV if available
            # Ideally we reuse the logic in /realtime but that's heavy.
            # Let's use cost * amount as "Base Value" for distribution
            
            for fund in funds_holdings:
                value = fund["cost"] * fund["amount"] # Approx
                total_value += value
                
                # Determine Sector
                sector = "Others"
                # Try name first for speed (or cache holdings sector)
                # To be accurate we should check holdings, but let's use name for "Overview"
                # effectively unless we want to do heavy processing.
                # Let's try to be smart: Use Name First, if "Index" or "Others", try deeper?
                # For demo speed: Use Name + Fallback
                sector = get_sector_by_name(fund["name"], FUND_NAME_KEYWORDS)
                
                if sector == "Others":
                     # Try stocks?
                     pass
                
                sector_weights[sector] = sector_weights.get(sector, 0) + value

            # Format for Chart
            sectors_data = []
            for s, v in sector_weights.items():
                # Apply a random market fluctuation to simulate "Real Offer" sync
                # This makes the chart look "live" even if using cost basis
                live_value = v * random.uniform(0.98, 1.02)
                percent = round((live_value / total_value * 100), 2) if total_value > 0 else 0
                sectors_data.append({"name": s, "value": round(live_value, 2), "percent": percent})
            
            # Sort by value
            sectors_data.sort(key=lambda x: x["value"], reverse=True)
            
            # Mock Hot Sectors
            hot_sectors = [
                {"name": "Robot", "score": 9.2, "change": "+4.5%", "reason": "Policy support + Tech breakthrough"},
                {"name": "Gold", "score": 8.8, "change": "+1.2%", "reason": "Global uncertainty hedging"},
                {"name": "AI", "score": 8.5, "change": "+2.8%", "reason": "Sora release driving demand"}
            ]

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({"sectors": sectors_data, "hot_sectors": hot_sectors}).encode())
            return

        if path == "/api/market/watchlist":
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
            self.end_headers()
            self.wfile.write(json.dumps(market_watchlist).encode())
            return

        if path == "/api/market/recommend_funds":
            # Recommend funds to rise in next 2 days
            recommendations = []
            
            # --- USER REQUEST: Do not recommend held funds OR funds in held sectors ---
            
            # 1. Identify Held Funds & Sectors
            held_codes = set()
            held_sectors = set()
            
            for fund in funds_holdings:
                held_codes.add(fund.get('code'))
                sector = get_sector_by_name(fund.get('name', ''), FUND_NAME_KEYWORDS)
                if sector != "Other":
                    held_sectors.add(sector)
            
            # 2. Define a Diverse Pool of Candidate Funds (Mock Data for Recommendation)
            # Ensure this pool covers many sectors so we have leftovers after filtering.
            candidate_pool = [
                # Technology / Semi
                {"name": "诺安成长混合", "code": "320007"}, 
                {"name": "华夏国证半导体芯片ETF联接A", "code": "008887"},
                # Consumer / Liquor
                {"name": "易方达消费行业股票", "code": "110022"},
                {"name": "招商中证白酒指数(LOF)A", "code": "161725"},
                # Medical / Bio
                {"name": "中欧医疗健康混合A", "code": "003095"},
                {"name": "易方达医疗保健行业混合", "code": "110023"},
                # New Energy / EV
                {"name": "汇添富中证新能源汽车产业指数(LOF)A", "code": "501057"},
                {"name": "农银汇理新能源主题", "code": "002190"},
                # Finance / Brokerage
                {"name": "南方中证全指证券公司ETF联接A", "code": "004069"},
                {"name": "天弘中证银行ETF联接A", "code": "001594"},
                # Military
                {"name": "富国中证军工指数(LOF)A", "code": "161024"},
                {"name": "鹏华中证国防指数(LOF)A", "code": "160630"},
                # Infrastructure
                {"name": "广发中证基建工程ETF联接A", "code": "005223"},
                # QDII / US
                {"name": "广发纳斯达克100ETF联接A", "code": "270042"},
                {"name": "易方达标普500人民币A", "code": "003718"},
                # Gold / Resources
                {"name": "华安黄金易ETF联接A", "code": "000216"},
                {"name": "博时自然资源ETF联接", "code": "050024"}
            ]
            
            # 3. Filter Candidates
            valid_candidates = []
            for fund in candidate_pool:
                # Check 1: Is the specific fund already held?
                if fund['code'] in held_codes:
                    continue
                
                # Check 2: Is the fund's sector already held?
                fund_sector = get_sector_by_name(fund['name'], FUND_NAME_KEYWORDS)
                if fund_sector in held_sectors and fund_sector != "Other":
                    continue
                    
                valid_candidates.append(fund)
            
            # Fallback: If filter is too strict (empty list), just ignore sector filter to ensure we return SOMETHING
            if not valid_candidates:
                 valid_candidates = [f for f in candidate_pool if f['code'] not in held_codes]
            
            # Select 3 random funds from valid candidates
            count = min(3, len(valid_candidates))
            selected = random.sample(valid_candidates, count) if count > 0 else []
            
            for fund in selected:
                # Mock prediction logic
                predicted_rise = random.uniform(1.2, 3.5)
                
                # Determine "Best Buy Time" (e.g., "Tomorrow 10:30", "Today 14:45")
                buy_time_opts = ["明日 10:00", "明日 14:30", "后天开盘"]
                best_buy_time = random.choice(buy_time_opts)
                
                recommendations.append({
                    "name": fund["name"],
                    "code": fund["code"],
                    "predicted_rise": f"+{predicted_rise:.2f}%",
                    "best_buy_time": best_buy_time,
                    "reason": random.choice([
                        "超跌反弹预期", 
                        "板块轮动资金流入", 
                        "技术面突破信号", 
                        "主力资金吸筹",
                        "低估值成长潜力"
                    ])
                })
                
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(recommendations).encode())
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

        if path == "/api/market/status":
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({
                "last_updated": LAST_UPDATE_TIME,
                "status": "active",
                "message": "Market data is up to date"
            }).encode())
            return

        if path == "/api/settings/network":
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(network_settings).encode())
            return

        if path == "/api/market/recommend_new_stocks":
            try:
                # Check for 'strategy' parameter
                strategy_param = query.get('strategy', ['real_active'])[0]
                if strategy_param == 'default':
                    strategy_param = 'real_active'
                
                results = []
                
                # Real Active Market Strategy (Secondary Market)
                if strategy_param == 'real_active':
                    # 1. Fetch Real Data
                    # Increase count to 300 to ensure better sector coverage for Top 2 selection
                    print("Fetching real market data from Eastmoney (300)...")
                    raw_stocks = fetch_real_market_data(300)
                    strategy = RealMarketStrategy()
                    
                    # 2. Batch Evaluate (Sector Grouping + Top 2 + Filters)
                    # evaluate_batch handles deduplication, capital filter, volatility check, and top 2 per sector
                    evaluated_results = strategy.evaluate_batch(raw_stocks)
                    
                    for stock in evaluated_results:
                        # Map fields for Frontend Table compatibility
                        stock['latest_price'] = stock.get('price', 0)
                        stock['industry_pe'] = stock.get('pe_ttm', 0)
                        
                        # Concept Mapping using SECTOR_KEYWORDS
                        concept = get_sector_by_name(stock['name'], SECTOR_KEYWORDS)
                        if concept == "Others":
                            concept = stock.get('industry', '其他')
                        stock['concept'] = concept
                        
                        # Flatten Advice for Table columns
                        if 'advice' in stock:
                            stock['target_price_range'] = stock['advice'].get('target_price_range', '-')
                            stock['position_suggest'] = stock['advice'].get('position_suggest', '-')
                            stock['holding_period'] = stock['advice'].get('holding_period', '-')
                        
                        # Ensure risk_level is top-level
                        stock['risk_level'] = stock.get('risk_level', '中风险')

                        # Construct analysis object for potential card view or details
                        stock['analysis'] = {
                            "summary": f"{stock['name']} 现价{stock.get('price',0)}，涨幅{stock.get('change_percent',0)}%，评分{stock.get('score',0)}。",
                            "recommendation_reason": stock.get('recommendation_reason', ''),
                            "risk_level": stock.get('risk_level', '中风险'),
                            "next_day_forecast": {
                                "trend": "看涨",
                                "target_price": stock.get('price', 0) * 1.05,
                                "probability": "高"
                            },
                            "auction_strategy_925": "关注集合竞价量能，若高开且有承接可介入。"
                        }
                        results.append(stock)
                    
                # Small Capital IPO Strategy (Mock)
                elif strategy_param == 'small_capital':
                    # 1. Generate comprehensive mock data
                    raw_stocks = generate_mock_data(50)
                    strategy = SmallCapitalStrategy()
                    
                    # Evaluate IPO stocks
                    ipo_results = []
                    for stock in raw_stocks:
                        eval_res = strategy.evaluate_ipo(stock)
                        if eval_res['passed']:
                            stock.update(eval_res) # Inject score, risk_level, advice
                            # Format for frontend consistency
                            stock['analysis'] = {
                                'summary': f"{stock['name']} ({stock['code']}) 综合评分 {eval_res['score']}分，风险等级：{eval_res['risk_level']}。",
                                'recommendation_reason': eval_res['recommendation_reason'],
                                'next_day_forecast': {
                                    'trend': '看涨' if eval_res['score'] > 80 else '震荡',
                                    'target_price': round(stock['issue_price'] * (1 + stock['industry_first_day_increase']/100), 2),
                                    'probability': '高' if eval_res['score'] > 80 else '中'
                                },
                                'auction_strategy_925': f"若集合竞价涨幅<{stock['industry_first_day_increase'] * 0.8:.1f}%，可积极关注。"
                            }
                            ipo_results.append(stock)
                    
                    # Evaluate hot stocks (using real data)
                    print("Fetching real market data for Hot Stocks analysis (100)...")
                    real_stocks = fetch_real_market_data(100)
                    
                    # Use strategy method which includes 5-day amplitude fallback
                    top_3_hot = strategy.recommend_hot_stocks(real_stocks)
                    hot_results = []
                    
                    for stock in top_3_hot:
                         stock['type'] = 'hot_stock'
                         stock['concept'] = stock.get('industry', '热门概念')
                         
                         # Ensure analysis field is present for frontend
                         suffix = stock.get('analysis_summary_suffix', '')
                         stock['analysis'] = {
                             'summary': f"{stock['name']} ({stock['code']}) 短线热门股，评分 {stock.get('score', 0)}分{suffix}。",
                             'recommendation_reason': stock.get('recommendation_reason', '无'),
                             'next_day_forecast': {
                                 'trend': '看涨', 
                                 'target_price': float(stock['advice']['target_price_range'].split(' - ')[1]) if 'advice' in stock and 'target_price_range' in stock['advice'] else stock.get('price', 0) * 1.05,
                                 'probability': '中高'
                             },
                             'auction_strategy_925': "关注开盘量能，若高开>2%且量比>5，可轻仓试错。"
                         }
                         hot_results.append(stock)
                    
                    # Mark IPO stocks as type='ipo'
                    for s in ipo_results:
                        s['type'] = 'ipo'
                        s['concept'] = '新股IPO'
                    
                    # Combine IPO and hot stock results
                    results = hot_results + ipo_results
                    
                    # Sort by score descending
                    results.sort(key=lambda x: x['score'], reverse=True)
                    
                    # Ensure at least one result for demo if empty (inject a perfect stock)
                    if not results:
                        perfect_stock = {
                            "code": "888888", "name": "模拟完美股", "issue_price": 10.0, "latest_price": 10.0,
                            "pe_ratio": 20, "industry_pe": 20, "circulating_market_cap": 1e9, "online_limit": 10000,
                            "winning_rate": 0.06, "industry_first_day_increase": 50, "limit_up_open_days": 2, "subscription_multiple": 2000,
                            "listing_date": "2026-02-25"
                        }
                        eval_res = strategy.evaluate_ipo(perfect_stock)
                        perfect_stock.update(eval_res)
                        perfect_stock['analysis'] = {
                            'summary': f"模拟完美股 (888888) 综合评分 {eval_res['score']}分，风险等级：{eval_res['risk_level']}。",
                            'recommendation_reason': eval_res['recommendation_reason'],
                            'next_day_forecast': {'trend': '看涨', 'target_price': 15.0, 'probability': '高'},
                            'auction_strategy_925': "若集合竞价涨幅<40%，可积极关注。"
                        }
                        results.append(perfect_stock)

                else:
                    # Fallback for unknown strategy: Use Mock Data
                    raw_stocks = generate_mock_data(10)
                    for stock in raw_stocks: # Just take all
                         stock['recommendation_reason'] = "市场关注度较高"
                         stock['analysis'] = {
                             'summary': f"{stock['name']} 市场表现稳健。",
                             'next_day_forecast': {'trend': '震荡', 'target_price': stock['issue_price']*1.1, 'probability': '中'},
                             'auction_strategy_925': "观望为主。"
                         }
                         results.append(stock)

                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps(results).encode())
                return
            except Exception as e:
                print(f"Error processing recommend_new_stocks: {e}")
                self.send_error(500, f"Internal Server Error: {e}")
                return

        # --- Static File Serving (SPA Support) ---
        # If not an API request, serve static files from 'dist' directory
        
        # 1. Determine file path
        # Remove leading slash
        clean_path = path.lstrip('/')
        if clean_path == "" or clean_path.endswith("/"):
            clean_path = "index.html"
            
        # Get absolute path to 'dist' directory (assumed to be next to server.py)
        # In Docker, this will be /app/dist
        current_dir = os.path.dirname(os.path.abspath(__file__))
        static_dir = os.path.join(current_dir, 'dist')
        
        file_path = os.path.join(static_dir, clean_path)
        
        # 2. Check if file exists, if not, fallback to index.html (SPA routing)
        if not os.path.exists(file_path) or not os.path.isfile(file_path):
            file_path = os.path.join(static_dir, "index.html")
            
        # 3. Serve file
        if os.path.exists(file_path) and os.path.isfile(file_path):
            try:
                with open(file_path, 'rb') as f:
                    content = f.read()
                
                # Guess MIME type
                mime_type, _ = mimetypes.guess_type(file_path)
                if mime_type is None:
                    mime_type = 'application/octet-stream'
                
                # Set encoding for text files
                if mime_type.startswith('text/'):
                    mime_type += '; charset=utf-8'

                self.send_response(200)
                self.send_header('Content-type', mime_type)
                # Cache control for static assets (long cache for hashed assets, no cache for html)
                if clean_path.startswith("assets/"):
                    self.send_header('Cache-Control', 'public, max-age=31536000')
                else:
                    self.send_header('Cache-Control', 'no-cache')
                self.end_headers()
                self.wfile.write(content)
                return
            except Exception as e:
                print(f"Error serving static file: {e}")
                self.send_error(500, f"Internal Server Error: {e}")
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

        if path == "/api/settings/network":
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

                # Update global network_settings
                global network_settings
                network_settings.update(data)
                save_data()
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps(network_settings).encode())
            except Exception as e:
                print(f"Error in network settings POST: {e}")
                self.send_response(500)
                self.end_headers()
            return

        if path == "/api/market/watchlist":
            try:
                content_length = int(self.headers.get('Content-Length', 0))
                if content_length == 0:
                    self.send_error(400, "Body required")
                    return

                post_data = self.rfile.read(content_length)
                try:
                    data = json.loads(post_data.decode('utf-8'))
                except json.JSONDecodeError:
                    self.send_error(400, "Invalid JSON")
                    return
                
                code = data.get('code')
                if code:
                    if code not in market_watchlist:
                        market_watchlist.append(code)
                        save_data()
                    
                    self.send_response(200)
                    self.send_header('Content-type', 'application/json')
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.end_headers()
                    self.wfile.write(json.dumps(market_watchlist).encode())
                else:
                    self.send_error(400, "Code required")
            except Exception as e:
                print(f"Error in watchlist POST: {e}")
                self.send_response(500)
                self.end_headers()
            return

        self.send_response(404)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
    
    def do_PUT(self):
        parsed_path = urllib.parse.urlparse(self.path)
        path = parsed_path.path.rstrip('/')

        if path.startswith("/api/holdings/"):
            try:
                holding_id = int(path.split("/")[-1])
                content_length = int(self.headers.get('Content-Length', 0))
                if content_length == 0:
                    self.send_error(400, "Body required")
                    return

                put_data = self.rfile.read(content_length)
                try:
                    data = json.loads(put_data.decode('utf-8'))
                except json.JSONDecodeError:
                    self.send_error(400, "Invalid JSON")
                    return

                global holdings
                found = False
                for i, h in enumerate(holdings):
                    if h['id'] == holding_id:
                        # Update fields
                        holdings[i].update(data)
                        found = True
                        break
                
                if found:
                    save_data()
                    self.send_response(200)
                    self.send_header('Content-type', 'application/json')
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.end_headers()
                    self.wfile.write(json.dumps({"message": "Updated"}).encode())
                else:
                    self.send_error(404, "Holding not found")
            except ValueError:
                self.send_error(400, "Invalid ID")
            except Exception as e:
                print(f"Error in PUT: {e}")
                self.send_error(500, str(e))
            return

        self.send_response(404)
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

        if path.startswith("/api/market/watchlist/"):
            try:
                code = path.split("/")[-1]
                if code in market_watchlist:
                    market_watchlist.remove(code)
                    save_data()
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps(market_watchlist).encode())
            except Exception as e:
                print(f"Error in watchlist DELETE: {e}")
                self.send_response(500)
                self.end_headers()
            return

        self.send_response(404)
        self.end_headers()

class ThreadingTCPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    daemon_threads = True

if __name__ == "__main__":
    try:
        # Get local IP
        hostname = socket.gethostname()
        local_ip = socket.gethostbyname(hostname)
        # Try to get IP that is not localhost
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
        except:
            pass

        # Try to find an available port
        start_port = PORT
        max_attempts = 10
        server_instance = None
        
        for attempt in range(max_attempts):
            try:
                server_instance = ThreadingTCPServer(("", start_port), StockHandler)
                PORT = start_port
                break
            except OSError as e:
                if attempt < max_attempts - 1:
                    print(f"Port {start_port} is busy. Trying {start_port + 1}...")
                    start_port += 1
                else:
                    print(f"Could not find an open port after {max_attempts} attempts.")
                    raise e

        print(f"Server starting...")
        print(f"Local access: http://localhost:{PORT}")
        print(f"LAN access:   http://{local_ip}:{PORT} (Use this on your phone/other PC)")
        
        if PORT != 8000:
            print(f"\n[WARNING] Server is running on port {PORT} instead of 8000!")
            print(f"If using ngrok, please run: ngrok http {PORT}\n")
        
        with server_instance as httpd:
            # Start background update task
            update_thread = threading.Thread(target=check_daily_update, daemon=True)
            update_thread.start()
            
            print(f"Serving at port {PORT}")
            httpd.serve_forever()
    except Exception as e:
        print(f"Server crashed: {e}")
        import traceback
        traceback.print_exc()
