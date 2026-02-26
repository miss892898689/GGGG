import React, { useState, useEffect } from 'react';
import { Tooltip } from 'antd';
import { EyeOutlined, EyeInvisibleOutlined, RiseOutlined, PieChartOutlined, DollarOutlined } from '@ant-design/icons';
import { getHoldings, getFundHoldings, getRealtimeData } from '../services/api';

const TotalAssetsWidget = () => {
    const [totalAssets, setTotalAssets] = useState(0);
    const [funds, setFunds] = useState([]);
    const [holdings, setHoldings] = useState([]);
    const [visible, setVisible] = useState(true);

    useEffect(() => {
        const fetchTotalAssets = async () => {
            try {
                // 1. Fetch Fund Holdings
                const fundRes = await getFundHoldings();
                const fundData = fundRes.data || [];
                setFunds(fundData);
                const fundTotal = fundData.reduce((acc, curr) => acc + (curr.market_value || 0), 0);

                // 2. Fetch Stock Holdings
                const stockRes = await getHoldings();
                const stockData = stockRes.data || [];
                setHoldings(stockData);
                
                let stockTotal = 0;
                if (stockData.length > 0) {
                    // Extract unique stock codes
                    const codes = [...new Set(stockData.map(h => h.stock_code))];
                    if (codes.length > 0) {
                        const marketRes = await getRealtimeData(codes);
                        const marketData = marketRes.data || [];
                        
                        // Map market data to holdings to calculate value
                        stockData.forEach(holding => {
                            const stockInfo = marketData.find(m => m.code === holding.stock_code);
                            // If we have market data, use current price. If not, fallback to cost price * quantity
                            const currentPrice = stockInfo ? stockInfo.price : holding.cost_price;
                            stockTotal += currentPrice * holding.quantity;
                        });
                    }
                }

                setTotalAssets(fundTotal + stockTotal);
            } catch (error) {
                console.error("Failed to fetch total assets", error);
            }
        };

        fetchTotalAssets();
        const interval = setInterval(fetchTotalAssets, 30000);
        return () => clearInterval(interval);
    }, []);

    // Calculate asset distribution
    const fundTotal = funds.reduce((acc, curr) => acc + (curr.market_value || 0), 0);
    const stockTotal = totalAssets - fundTotal; // Simple deduction
    const stockPercent = totalAssets > 0 ? (stockTotal / totalAssets) * 100 : 0;
    const fundPercent = 100 - stockPercent;

    // Modern Glass Colors
    const colors = {
        primary: 'var(--primary-color)',
        secondary: 'var(--secondary-color)',
        success: 'var(--success-color)',
        warning: 'var(--warning-color)',
        text: 'var(--text-primary)',
        textSecondary: 'var(--text-secondary)'
    };

    return (
        <>
        <style>
            {`
            .asset-widget-glass {
                padding: 20px;
                position: relative;
                overflow: hidden;
            }
            .asset-pill {
                padding: 4px 10px;
                border-radius: 20px;
                font-size: 11px;
                font-weight: 600;
                display: flex;
                align-items: center;
                gap: 6px;
                color: #fff;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }
            .asset-progress-container {
                height: 12px;
                width: 100%;
                background: rgba(0,0,0,0.05);
                border-radius: 6px;
                overflow: hidden;
                display: flex;
                margin-top: 8px;
            }
            .asset-value-text {
                font-family: 'Chakra Petch', sans-serif;
                font-weight: 700;
                font-size: 28px;
                line-height: 1.2;
                background: linear-gradient(135deg, var(--text-primary) 0%, var(--text-secondary) 100%);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
            }
            `}
        </style>
        <div className="glass-widget asset-widget-glass">
            <div style={{ position: 'relative', zIndex: 1 }}>
                {/* Header */}
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                        <div style={{ 
                            width: 32, height: 32, 
                            borderRadius: '50%', 
                            background: 'linear-gradient(135deg, var(--primary-color) 0%, #8F85E3 100%)',
                            display: 'flex', alignItems: 'center', justifyContent: 'center',
                            boxShadow: '0 4px 8px rgba(108, 93, 211, 0.3)'
                        }}>
                            <DollarOutlined style={{ color: '#fff', fontSize: 16 }} />
                        </div>
                        <span style={{ fontSize: 16, fontWeight: 700, color: 'var(--text-primary)' }}>净资产</span>
                    </div>
                    <div 
                        onClick={() => setVisible(!visible)}
                        style={{ 
                            cursor: 'pointer', 
                            padding: 6, 
                            borderRadius: '50%', 
                            background: 'rgba(0,0,0,0.03)',
                            display: 'flex', alignItems: 'center', justifyContent: 'center',
                            transition: 'all 0.2s'
                        }}
                    >
                        {visible ? <EyeOutlined style={{ color: 'var(--text-secondary)' }} /> : <EyeInvisibleOutlined style={{ color: 'var(--text-secondary)' }} />}
                    </div>
                </div>

                {/* Main Value */}
                <div style={{ marginBottom: 20, textAlign: 'center' }}>
                    <div style={{ fontSize: 12, color: 'var(--text-secondary)', marginBottom: 4, fontWeight: 500 }}>总净值</div>
                    <div className="asset-value-text">
                        {visible ? `¥ ${totalAssets.toLocaleString()}` : '****'}
                    </div>
                </div>

                {/* Progress Bar */}
                {visible && (
                    <div style={{ marginBottom: 16 }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8 }}>
                            <div className="asset-pill" style={{ background: 'var(--secondary-color)' }}>
                                <span>股票</span>
                                <span>{(stockPercent).toFixed(0)}%</span>
                            </div>
                            <div className="asset-pill" style={{ background: 'var(--primary-color)' }}>
                                <span>基金</span>
                                <span>{(fundPercent).toFixed(0)}%</span>
                            </div>
                        </div>
                        <div className="asset-progress-container">
                            <Tooltip title={`股票: ¥${stockTotal.toLocaleString()}`}>
                                <div style={{ 
                                    width: `${stockPercent}%`, 
                                    background: 'var(--secondary-color)', 
                                    height: '100%',
                                    position: 'relative'
                                }}>
                                    <div style={{ position: 'absolute', right: 0, top: 0, bottom: 0, width: 1, background: 'rgba(255,255,255,0.5)' }}></div>
                                </div>
                            </Tooltip>
                            <Tooltip title={`基金: ¥${fundTotal.toLocaleString()}`}>
                                <div style={{ width: `${fundPercent}%`, background: 'var(--primary-color)', height: '100%' }}></div>
                            </Tooltip>
                        </div>
                    </div>
                )}

                {/* Footer Info */}
                <div style={{ 
                    marginTop: 8, 
                    display: 'flex', 
                    alignItems: 'center', 
                    justifyContent: 'center',
                    gap: 6,
                    fontSize: '11px',
                    fontWeight: 600,
                    color: 'var(--success-color)',
                    opacity: 0.9
                }}>
                    <RiseOutlined />
                    <span>实时估值更新中</span>
                </div>
            </div>
        </div>
        </>
    );
};

export default TotalAssetsWidget;
