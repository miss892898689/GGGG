import axios from 'axios';

// Use relative URL for production, or fallback to localhost for development if needed
// However, it's better to use proxy in vite.config.js for development
const API_BASE_URL = ''; // Empty string means relative to current origin

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const getHoldings = () => api.get('/api/holdings');
export const addHolding = (holding) => api.post('/api/holdings', holding);
export const updateHolding = (id, holding) => api.put(`/api/holdings/${id}`, holding);
export const deleteHolding = (id) => api.delete(`/api/holdings/${id}`);
export const getRealtimeData = (stockCodes) => api.get('/api/market/realtime', { params: { stock_codes: stockCodes } });
export const getSignals = (stockCodes) => api.get('/api/signals/generate_signals', { params: { stock_codes: stockCodes } });
export const getNewStockRecommendations = (strategy = 'default') => api.get('/api/market/recommend_new_stocks', { params: { strategy } });
export const getFundHoldings = () => api.get('/api/funds/holdings');
export const addFundHolding = (fund) => api.post('/api/funds/holdings', fund);
export const deleteFundHolding = (id) => api.delete(`/api/funds/holdings/${id}`);
export const getFundInfo = (code) => api.get(`/api/funds/info?code=${code}`);
export const getSectorAnalysis = () => api.get('/api/analysis/sectors');
export const getFundDeepAnalysis = (code, period = '1Y') => api.get(`/api/analysis/fund/${code}?period=${period}`);
export const getFundRecommendations = () => api.get('/api/market/recommend_funds');
export const getWatchlist = () => api.get('/api/market/watchlist');
export const addWatchlist = (code) => api.post('/api/market/watchlist', { code });
export const deleteWatchlist = (code) => api.delete(`/api/market/watchlist/${code}`);

export default api;
