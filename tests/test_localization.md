# Internationalization & Localization Test Cases

## 1. Environment Setup
- **Pre-condition**: Backend server running on port 8006 (`python server.py`), Frontend server running on port 5173 (`npm run dev`).
- **Configuration**: `vite.config.js` proxy pointing to `http://localhost:8006`.

## 2. Test Cases

### TC01: API Response Localization
- **Objective**: Verify backend returns Chinese data for new stock recommendations.
- **Action**: Run `curl http://localhost:8006/api/market/recommend_new_stocks`.
- **Expected Result**:
  - JSON response contains fields `recommendation_reason`, `summary`, `trend`, `auction_strategy_925`.
  - Content of these fields is in Simplified Chinese (e.g., "看涨", "震荡", "严重低估").
  - No un-translated English strings (e.g., "Strong Buy", "Bullish") in visible user fields.

### TC02: Frontend Display - Headers & Labels
- **Objective**: Verify static UI text is localized.
- **Action**: Open `http://localhost:5173/new-stocks` in browser.
- **Expected Result**:
  - Page Title is "市场雷达" (Market Radar).
  - Section headers are "基金预测 (48h)" and "新股申购 / 推荐".
  - Card labels are "最新价", "涨跌幅", "核心看点", "趋势预测".

### TC03: Frontend Display - Dynamic Data
- **Objective**: Verify dynamic API data is rendered correctly in Chinese.
- **Action**: Observe the stock cards on `http://localhost:5173/new-stocks`.
- **Expected Result**:
  - Stock names are Chinese (e.g., "海天瑞声", "三态股份").
  - Recommendation reasons are displayed in Chinese.
  - Trend tags show "看涨" (Red) or "震荡" (Green/Other).

### TC04: Empty State Handling
- **Objective**: Verify empty state prompt when no data is available.
- **Action**: 
  1. Temporarily modify `server.py` to return `[]` for `recommend_new_stocks`.
  2. Refresh frontend page.
- **Expected Result**:
  - "新股申购 / 推荐" section displays an Empty component.
  - Text shows "暂无新股推荐数据".

### TC05: Network Error Handling
- **Objective**: Verify error prompt when backend is unreachable.
- **Action**:
  1. Stop backend server (Ctrl+C).
  2. Refresh frontend page.
- **Expected Result**:
  - UI shows error message (Toast/Notification): "获取推荐数据失败，请检查网络或稍后重试".
  - Loading skeleton disappears after timeout.
