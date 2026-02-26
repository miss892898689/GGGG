import random
import json
import os
from datetime import datetime, timedelta
from stock_data import get_5day_amplitude

HISTORY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "recommendation_history.json")

class SmallCapitalStrategy:
    """
    Optimized for small capital users (<100k RMB).
    Focus: 
    1. IPO Subscription (Original logic)
    2. Hot Stocks (Short cycle, small transaction amount) - NEW
    """
    def __init__(self, total_funds=50000):
        self.total_funds = total_funds
        self.max_loss_percent = 0.02
        self.single_stock_limit_percent = 0.30

    def evaluate_ipo(self, stock):
        """
        Original IPO strategy logic.
        """
        # 1. Basic Filtering
        if stock['issue_price'] > 20:
            return {'passed': False, 'reason': '发行价 > 20元 (不符合小资金低成本原则)'}
        
        if stock['circulating_market_cap'] > 1.5e9: # 1.5 Billion
            return {'passed': False, 'reason': '流通市值 > 15亿 (盘子太大，难拉升)'}
        
        if stock['online_limit'] > 20000:
            return {'passed': False, 'reason': '网上申购上限 > 2万股 (中签率过高，抛压大)'}

        if stock['latest_price'] < stock['issue_price']:
            return {'passed': False, 'reason': '已破发 (高风险)'}

        if stock.get('subscription_multiple', 0) > 5000:
             return {'passed': False, 'reason': '申购倍数 > 5000倍 (过热，风险高)'}
        
        pe_deviation = abs(stock['pe_ratio'] - stock['industry_pe']) / stock['industry_pe']
        if pe_deviation > 0.5:
             return {'passed': False, 'reason': f'行业PE偏离度 {pe_deviation:.1%} > 50% (估值异常)'}

        # 2. Ranking / Scoring
        score = 0
        reasons = []
        
        # Winning Rate (Historical)
        if stock['winning_rate'] >= 0.05:
            score += 40
            reasons.append('历史中签率高')
        elif stock['winning_rate'] >= 0.03:
            score += 20
        else:
            score -= 10
        
        # Industry First Day Increase
        if stock['industry_first_day_increase'] >= 44:
            score += 40
            reasons.append('所属行业近期首日涨幅强劲')
        elif stock['industry_first_day_increase'] >= 20:
            score += 10
        else:
            score -= 20
        
        # Limit Up Open Probability
        if stock['limit_up_open_days'] <= 3:
            score += 20
            reasons.append('预计3板内开板 (适合短线快进快出)')
        
        if stock['pe_ratio'] > 50:
            score -= 10

        if score < 75:
             return {'passed': False, 'reason': f'综合评分不足 ({score}分), 风险较高'}

        # 3. Risk Assessment & Advice
        price = stock['issue_price']
        max_loss_allowed = self.total_funds * self.max_loss_percent
        max_cost_allowed = self.total_funds * self.single_stock_limit_percent
        loss_per_share = price * 0.05
        max_shares_cost = int(max_cost_allowed / price)
        max_shares_risk = int(max_loss_allowed / loss_per_share)
        raw_limit = min(max_shares_cost, max_shares_risk, stock['online_limit'])
        optimal_qty = (raw_limit // 1000) * 1000
        
        if optimal_qty < 1000:
             return {'passed': False, 'reason': '资金或风控限制，无法申购最低1000股'}

        expected_return = optimal_qty * price * (stock['industry_first_day_increase'] / 100)

        risk_level = 1
        if score < 60: risk_level = 4
        elif score < 75: risk_level = 3
        elif score < 90: risk_level = 2
        else: risk_level = 1
        
        risk_map = {1: "低风险", 2: "中低风险", 3: "中风险", 4: "中高风险", 5: "高风险"}

        return {
            'passed': True,
            'score': score,
            'risk_level': risk_map[risk_level],
            'recommendation_reason': ' | '.join(reasons),
            'advice': {
                'optimal_quantity': optimal_qty,
                'fund_allocation': f"{optimal_qty * price:.2f}元 ({(optimal_qty * price / self.total_funds)*100:.1f}%)",
                'max_loss_estimate': f"{optimal_qty * loss_per_share:.2f}元",
                'expected_return': f"{expected_return:.2f}元",
                'subscription_schedule': f"T日申购: {stock['listing_date']}",
            }
        }

    def evaluate_hot_stock(self, stock):
        """
        New logic for Hot Stocks (Short cycle, small transaction).
        Criteria:
        1. Price <= 60 RMB (低成本优先，但放宽以覆盖更多热门股)
        2. Turnover >= 6% (Active)
        3. Amplitude >= 5% (Volatile enough for short term)
        4. Not limit up (Change < 9.8%) to ensure buyable
        """
        price = stock.get('price', 0)
        if price > 60 or price <= 0: return {'passed': False}
        
        turnover = stock.get('turnover_rate', 0)
        if turnover < 6: return {'passed': False}
        
        change = stock.get('change_percent', 0)
        if change > 9.8: return {'passed': False} # Already limit up, can't buy
        if change < 0: return {'passed': False} # Only bullish
        
        amp = stock.get('amplitude', 0)
        if amp < 5: return {'passed': False}
        
        # Calculate Score
        score = 60
        reasons = ["小盘活跃", "换手率高"]
        
        if turnover > 15: 
            score += 15
            reasons.append("极度活跃")
            
        if 3 < change < 7:
            score += 15
            reasons.append("温和放量上涨")
            
        if stock.get('net_inflow', 0) > 5000000: # > 5 Million
            score += 10
            reasons.append("主力资金介入")
            
        return {
            'passed': True,
            'score': score,
            'risk_level': '中高风险', # Hot stocks are always risky
            'recommendation_reason': ' | '.join(reasons),
            'advice': {
                'target_price_range': f"{price*0.98:.2f} - {price*1.05:.2f}",
                'position_suggest': "10% (短线)",
                'holding_period': "超短线 (1-2天)"
            }
        }

    def recommend_hot_stocks(self, stocks_list):
        """
        Filters and ranks hot stocks from a list.
        Returns top 3.
        Includes 5-day amplitude check with fallback.
        """
        strict_candidates = []
        fallback_pool = []
        seen_codes = set()
        
        for stock in stocks_list:
            res = self.evaluate_hot_stock(stock)
            if not res['passed']:
                continue
            
            amp5 = get_5day_amplitude(stock['code'])
            daily_amp = stock.get('amplitude', 0)
            turnover = stock.get('turnover_rate', 0)
            inflow = stock.get('net_inflow', 0)
            
            if amp5 > 8:
                res['recommendation_reason'] += f" | 5日振幅{amp5:.1f}%"
                stock['analysis_summary_suffix'] = f"，5日振幅 {amp5:.1f}%"
                s = stock.copy()
                s.update(res)
                s['industry'] = s.get('industry', '其他')
                s['concept'] = s.get('industry', '其他')
                s['industry_pe'] = s.get('pe_ttm', 0)
                s['latest_price'] = s.get('price', 0)
                strict_candidates.append(s)
                seen_codes.add(s['code'])
            elif amp5 == 0:
                # API failure: allow if daily_amp >= 5 (already ensured by evaluate_hot_stock)
                res['recommendation_reason'] += f" | 日振幅{daily_amp:.1f}% (API降级)"
                stock['analysis_summary_suffix'] = f"，日振幅 {daily_amp:.1f}%"
                s = stock.copy()
                s.update(res)
                s['industry'] = s.get('industry', '其他')
                s['concept'] = s.get('industry', '其他')
                s['industry_pe'] = s.get('pe_ttm', 0)
                s['latest_price'] = s.get('price', 0)
                fallback_pool.append(s)
            else:
                # amp5 fetched but < 8: consider as downgrade candidate when liquidity is high
                if amp5 >= 6 and (turnover >= 12 or inflow >= 8_000_000 or daily_amp >= 7):
                    res['recommendation_reason'] += f" | 5日振幅{amp5:.1f}% (略低) | 流动性强 (降级推荐)"
                    stock['analysis_summary_suffix'] = f"，5日振幅 {amp5:.1f}% (略低)"
                    s = stock.copy()
                    s.update(res)
                    s['industry'] = s.get('industry', '其他')
                    s['concept'] = s.get('industry', '其他')
                    s['industry_pe'] = s.get('pe_ttm', 0)
                    s['latest_price'] = s.get('price', 0)
                    fallback_pool.append(s)
        
        # Sort strict first
        strict_candidates.sort(key=lambda x: (x['score'], x.get('turnover_rate', 0)), reverse=True)
        
        # If not enough, fill from fallback_pool
        if len(strict_candidates) < 3:
            # De-duplicate by code and sort fallback by score + turnover
            dedup_fallback = [s for s in fallback_pool if s['code'] not in seen_codes]
            dedup_fallback.sort(key=lambda x: (x['score'], x.get('turnover_rate', 0)), reverse=True)
            needed = 3 - len(strict_candidates)
            strict_candidates.extend(dedup_fallback[:needed])
        
        # Ultimate fallback: if still less than 3, use high daily amplitude + turnover picks
        if len(strict_candidates) < 3:
            extra = []
            for stock in stocks_list:
                if stock.get('code') in seen_codes:
                    continue
                price = stock.get('price', 0)
                change = stock.get('change_percent', 0)
                turnover = stock.get('turnover_rate', 0)
                daily_amp = stock.get('amplitude', 0)
                if price <= 80 and change > 0 and turnover >= 10 and daily_amp >= 6:
                    res = {
                        'passed': True,
                        'score': 55 + (10 if turnover >= 15 else 0) + (5 if 3 < change < 7 else 0),
                        'risk_level': '高风险',
                        'recommendation_reason': f'日振幅{daily_amp:.1f}% | 成交活跃 (无5日数据，降级补全)',
                        'advice': {
                            'target_price_range': f"{price*0.97:.2f} - {price*1.04:.2f}",
                            'position_suggest': "5-10% (试错)",
                            'holding_period': "超短线 (1-2天)"
                        }
                    }
                    s = stock.copy()
                    s.update(res)
                    s['industry'] = s.get('industry', '其他')
                    s['concept'] = s.get('industry', '其他')
                    s['industry_pe'] = s.get('pe_ttm', 0)
                    s['latest_price'] = s.get('price', 0)
                    extra.append(s)
            extra.sort(key=lambda x: (x['score'], x.get('turnover_rate', 0)), reverse=True)
            need2 = 3 - len(strict_candidates)
            strict_candidates.extend(extra[:need2])
        
        return strict_candidates[:3]

def generate_mock_data(count=50):
    """Generates a list of mock stocks for testing."""
    sectors = [
        {"name": "IT服务", "avg_pe": 50, "recent_increase": 60},
        {"name": "专用设备", "avg_pe": 35, "recent_increase": 30},
        {"name": "化学制药", "avg_pe": 25, "recent_increase": 10},
        {"name": "汽车零部件", "avg_pe": 30, "recent_increase": 45},
    ]
    
    stocks = []
    for i in range(count):
        sector = random.choice(sectors)
        pe_ratio = sector['avg_pe'] * random.uniform(0.8, 1.3)
        issue_price = random.uniform(5, 35) # Some will be > 20 to test filter
        
        stock = {
            "code": f"{random.choice(['603', '001', '301'])}{random.randint(100,999)}",
            "name": f"模拟股票{i}",
            "issue_price": round(issue_price, 2),
            "latest_price": round(issue_price * random.uniform(0.9, 1.5), 2),
            "pe_ratio": round(pe_ratio, 2),
            "industry_pe": sector['avg_pe'],
            "circulating_market_cap": random.uniform(0.5e9, 3.0e9), # 5亿 - 30亿
            "online_limit": random.choice([10000, 15000, 25000, 5000]),
            "winning_rate": random.uniform(0.02, 0.08), # %
            "industry_first_day_increase": sector['recent_increase'] + random.uniform(-10, 10),
            "limit_up_open_days": random.randint(1, 5),
            "subscription_multiple": random.randint(1000, 6000),
            "listing_date": "2026-02-25"
        }
        stocks.append(stock)
    return stocks

class RealMarketStrategy:
    """
    Strategy for real A-share secondary market trading.
    Factors: Valuation, Growth, Capital Flow, Technical.
    Updated: Sector Grouping (Top 2), Capital Filter, Volatility Check.
    """
    def __init__(self, total_funds=500000):
        self.total_funds = total_funds
        self.history = self.load_history()
        # Collect recent recommendations (last 5 days) to avoid repetition
        self.recent_codes = set()
        self._parse_recent_history()

    def load_history(self):
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return {}
        return {}

    def save_history(self, new_recommendations):
        """
        new_recommendations: list of stock dicts
        """
        today = datetime.now().strftime("%Y-%m-%d")
        if today not in self.history:
            self.history[today] = []
        
        # Add new codes
        current_codes = {s['code'] for s in self.history[today]}
        for stock in new_recommendations:
            if stock['code'] not in current_codes:
                self.history[today].append({
                    "code": stock['code'],
                    "name": stock['name'],
                    "reason": stock.get('recommendation_reason', '')
                })
        
        try:
            with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.history, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Error saving history: {e}")

    def _parse_recent_history(self):
        # Load codes from last 5 days
        today = datetime.now()
        for i in range(5):
            d = (today - timedelta(days=i+1)).strftime("%Y-%m-%d") # Exclude today (allow refreshing today's list)
            if d in self.history:
                for item in self.history[d]:
                    self.recent_codes.add(item['code'])

    def evaluate_batch(self, stocks_list):
        """
        Evaluates a batch of stocks and returns Top 2 per sector.
        """
        grouped = {}
        
        # 1. Filter and Score
        for stock in stocks_list:
            # Deduplication: Check if recommended in last 5 days
            if stock['code'] in self.recent_codes:
                continue
                
            # Capital Threshold Filter (Single transaction <= 500,000)
            # Assuming min transaction is 100 shares (1 lot)
            if stock['price'] * 100 > 500000:
                continue
                
            # Volatility Check (Preliminary Daily Amplitude > 3%)
            if stock['amplitude'] < 3: 
                 continue
                 
            res = self.evaluate(stock)
            if res['passed']:
                # Update stock with eval result
                stock.update(res)
                
                # Group by Industry
                industry = stock.get('industry', '其他')
                if industry not in grouped:
                    grouped[industry] = []
                grouped[industry].append(stock)
        
        # 2. Select Top 2 per Sector
        final_results = []
        for industry, candidates in grouped.items():
            # Sort by score desc
            candidates.sort(key=lambda x: x['score'], reverse=True)
            
            # Find up to 2 valid candidates
            verified_count = 0
            for s in candidates:
                if verified_count >= 2:
                    break
                
                # Check 5-day Amplitude for candidates (Strict Check)
                # This requires an API call, so we only do it for top candidates
                amp5 = get_5day_amplitude(s['code'])
                if amp5 > 8:
                    s['recommendation_reason'] += f" | 5日振幅{amp5:.1f}% (>8%)"
                    final_results.append(s)
                    verified_count += 1
                elif amp5 == 0:
                    # Fallback: API failed, use Daily Amplitude > 3% as proxy
                    daily_amp = s.get('amplitude', 0)
                    if daily_amp > 3:
                        s['recommendation_reason'] += f" | 日振幅{daily_amp:.1f}% (活跃)"
                        final_results.append(s)
                        verified_count += 1
                else:
                    # Failed strict check, try next candidate
                    continue
            
        # Global Sort by Score
        final_results.sort(key=lambda x: x['score'], reverse=True)
        
        # Save to history
        self.save_history(final_results)
        
        return final_results

    def evaluate(self, stock):
        """
        Evaluates a real stock.
        """
        score = 0
        reasons = []
        
        # 1. Valuation (PE TTM)
        pe = stock.get('pe_ttm', 0)
        if 0 < pe < 30:
            score += 25
            reasons.append('估值合理')
        elif 30 <= pe < 60:
            score += 15
        elif pe <= 0:
            score -= 20
            
        # 2. Capital Flow (Net Inflow)
        inflow = stock.get('net_inflow', 0)
        if inflow > 10000000: # > 10 Million
            score += 25
            reasons.append('主力资金大幅流入')
        elif inflow > 0:
            score += 10
        else:
            score -= 10
            
        # 3. Technical / Trend (Change Percent)
        change = stock.get('change_percent', 0)
        if 3 < change < 9.5:
            score += 25
            reasons.append('趋势确立')
        elif 0 < change <= 3:
            score += 15
        
        # 4. Industry/Sector (Turnover)
        turnover = stock.get('turnover_rate', 0)
        if turnover > 5:
            score += 25
            reasons.append('交投活跃')
        elif turnover > 2:
            score += 10
            
        # Risk Calculation
        risk_level = "中风险"
        if score > 80: risk_level = "低风险"
        elif score < 60: risk_level = "高风险"
        
        advice_position = "30%" if score >= 80 else "10-20%"
        
        return {
            'passed': score >= 60,
            'score': score,
            'risk_level': risk_level,
            'recommendation_reason': ' | '.join(reasons) if reasons else "综合指标一般",
            'advice': {
                'target_price_range': f"{stock['price'] * 1.05:.2f} - {stock['price'] * 1.15:.2f}",
                'position_suggest': advice_position,
                'holding_period': "短线 (3-5天)" if turnover > 10 else "中线 (1-3周)"
            }
        }
