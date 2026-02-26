import React, { useState, useEffect } from 'react';
import { List, Statistic, Button, Row, Col, Typography, Spin, Alert, Card, Tag, Tooltip } from 'antd';
import { UpOutlined, DownOutlined, FundOutlined, ReloadOutlined } from '@ant-design/icons';
import { getFundHoldings } from '../services/api';

const { Text } = Typography;

const FundFloatingWindow = () => {
  const [isOpen, setIsOpen] = useState(false); // Default minimized
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [summary, setSummary] = useState({ totalValue: 0, totalDailyGain: 0 });

  const fetchData = async () => {
    setLoading(true);
    try {
      const response = await getFundHoldings();
      const result = response.data;
      
      setData(result);
      
      // Calculate summary
      const totalValue = result.reduce((acc, curr) => acc + curr.market_value, 0);
      const totalDailyGain = result.reduce((acc, curr) => acc + curr.daily_gain, 0);
      setSummary({ totalValue, totalDailyGain });
      setError(null);
    } catch (err) {
      console.error("Failed to fetch fund data", err);
      setError("获取数据失败");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 30000); // 30s
    return () => clearInterval(interval);
  }, []);

  const toggleOpen = () => setIsOpen(!isOpen);

  // Modern Glass Styles
  const glassStyles = `
    .glass-scroll::-webkit-scrollbar {
      width: 6px;
    }
    .glass-scroll::-webkit-scrollbar-track {
      background: rgba(0,0,0,0.02);
    }
    .glass-scroll::-webkit-scrollbar-thumb {
      background: rgba(0,0,0,0.1);
      border-radius: 3px;
    }
    .glass-list-item {
      transition: all 0.2s ease;
      cursor: pointer;
      position: relative;
      background: rgba(255,255,255,0.4);
      border: 1px solid rgba(255,255,255,0.3);
      backdrop-filter: blur(4px);
    }
    .glass-list-item:hover {
      background: rgba(255,255,255,0.7);
      transform: translateY(-2px);
      box-shadow: 0 4px 12px rgba(0,0,0,0.05);
    }
    .glass-btn {
      transition: all 0.2s ease;
    }
    .glass-btn:hover {
      transform: translateY(-2px);
      box-shadow: 0 4px 12px rgba(108, 93, 211, 0.3);
    }
  `;

  // Container
  const containerStyle = {
    position: 'fixed',
    bottom: 24,
    right: 24,
    zIndex: 1000,
    width: isOpen ? 380 : 260,
    transition: 'all 0.4s cubic-bezier(0.19, 1, 0.22, 1)',
    borderRadius: 20,
    overflow: 'hidden',
    display: 'flex',
    flexDirection: 'column',
    fontFamily: '"Inter", sans-serif'
  };

  // Header
  const headerStyle = {
    padding: '12px 20px',
    background: 'rgba(255,255,255,0.1)', // Subtle separator
    borderBottom: '1px solid rgba(255,255,255,0.2)',
    cursor: 'pointer',
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    fontWeight: 600,
    userSelect: 'none',
    fontSize: '15px',
    color: 'var(--text-primary)'
  };

  const bodyStyle = {
    maxHeight: isOpen ? 600 : 0,
    overflowY: 'hidden',
    transition: 'max-height 0.4s cubic-bezier(0.19, 1, 0.22, 1)',
    opacity: isOpen ? 1 : 0,
    display: 'flex',
    flexDirection: 'column'
  };

  return (
    <>
    <style>{glassStyles}</style>
    <div className="glass-widget" style={containerStyle}>
        {/* Header / Minimized View */}
        <div style={headerStyle} onClick={toggleOpen}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                <div style={{ 
                    background: 'linear-gradient(135deg, var(--primary-color) 0%, #8F85E3 100%)', 
                    color: '#FFF', 
                    width: 28, 
                    height: 28, 
                    borderRadius: '50%', 
                    display: 'flex', 
                    alignItems: 'center', 
                    justifyContent: 'center',
                    fontSize: '14px',
                    boxShadow: '0 2px 6px rgba(108, 93, 211, 0.3)'
                }}>
                    <FundOutlined />
                </div>
                <span style={{ fontSize: '15px', fontWeight: 600 }}>基金实盘</span>
                {!isOpen && (
                    <span style={{ marginLeft: 'auto' }}>
                        {loading ? <Spin size="small" /> : (
                            <Tag style={{ 
                                background: summary.totalDailyGain >= 0 ? 'rgba(255, 95, 95, 0.1)' : 'rgba(69, 178, 107, 0.1)',
                                border: 'none',
                                borderRadius: 12,
                                color: summary.totalDailyGain >= 0 ? 'var(--up-color)' : 'var(--down-color)',
                                fontWeight: 700,
                                margin: 0,
                                padding: '2px 8px'
                            }}>
                                {summary.totalDailyGain >= 0 ? '+' : ''} {Math.abs(summary.totalDailyGain).toFixed(0)}
                            </Tag>
                        )}
                    </span>
                )}
            </div>
            <div>
                {isOpen ? <DownOutlined style={{ fontSize: 12, opacity: 0.5 }} /> : null}
            </div>
        </div>

        {/* Content / Expanded View */}
        <div style={bodyStyle}>
            {error ? (
                <Alert message={error} type="error" showIcon style={{ margin: 12, borderRadius: 12 }} />
            ) : (
                <>
                    {/* Dashboard Summary Cards */}
                    <div style={{ padding: '16px 16px 8px 16px' }}>
                        <Row gutter={12}>
                            <Col span={12}>
                                <div style={{ 
                                    background: 'rgba(255,255,255,0.5)', 
                                    border: '1px solid rgba(255,255,255,0.4)', 
                                    borderRadius: '16px', 
                                    padding: '16px',
                                    height: '100%',
                                    position: 'relative',
                                    overflow: 'hidden'
                                }}>
                                    <div style={{ color: 'var(--text-secondary)', fontSize: '11px', fontWeight: 500, marginBottom: 4 }}>总持有</div>
                                    <div style={{ fontSize: '20px', fontWeight: 700, color: 'var(--text-primary)', lineHeight: 1, fontFamily: 'Chakra Petch' }}>
                                        <span style={{ fontSize: '12px', verticalAlign: 'top', marginRight: 2 }}>¥</span>
                                        {(summary.totalValue / 10000).toFixed(2)}
                                        <span style={{ fontSize: '11px', color: 'var(--text-secondary)', marginLeft: 2 }}>W</span>
                                    </div>
                                </div>
                            </Col>
                            <Col span={12}>
                                <div style={{ 
                                    background: summary.totalDailyGain >= 0 ? 'rgba(255, 95, 95, 0.08)' : 'rgba(69, 178, 107, 0.08)', 
                                    border: '1px solid rgba(255,255,255,0.4)', 
                                    borderRadius: '16px', 
                                    padding: '16px',
                                    height: '100%'
                                }}>
                                    <div style={{ color: 'var(--text-secondary)', fontSize: '11px', fontWeight: 500, marginBottom: 4 }}>当日盈亏</div>
                                    <div style={{ 
                                        fontSize: '20px', 
                                        fontWeight: 700, 
                                        color: summary.totalDailyGain >= 0 ? 'var(--up-color)' : 'var(--down-color)', 
                                        lineHeight: 1, 
                                        fontFamily: 'Chakra Petch' 
                                    }}>
                                        {summary.totalDailyGain >= 0 ? '+' : ''}{summary.totalDailyGain.toFixed(2)}
                                    </div>
                                </div>
                            </Col>
                        </Row>
                    </div>
                    
                    {/* List Header */}
                    <div style={{ padding: '0 20px', display: 'flex', justifyContent: 'space-between', fontSize: '11px', fontWeight: 600, color: 'var(--text-tertiary)', marginTop: 8 }}>
                        <span>资产</span>
                        <span>涨跌幅</span>
                    </div>

                    {/* Scrollable List */}
                    <div className="glass-scroll" style={{ flex: 1, overflowY: 'auto', padding: '8px 16px', maxHeight: 320 }}>
                        <List
                            loading={loading}
                            dataSource={data}
                            split={false}
                            renderItem={item => (
                                <List.Item className="glass-list-item" style={{ 
                                    padding: '12px', 
                                    marginBottom: '10px', 
                                    borderRadius: '12px',
                                    display: 'block'
                                }}>
                                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
                                        <div>
                                            <div style={{ fontSize: 13, fontWeight: 600, color: 'var(--text-primary)' }}>{item.name}</div>
                                            <div style={{ fontSize: 10, color: 'var(--text-tertiary)', marginTop: 2 }}>{item.code}</div>
                                        </div>
                                        <div style={{ textAlign: 'right' }}>
                                             <Tag style={{ 
                                                 margin: 0, 
                                                 background: item.estimate_change >= 0 ? 'rgba(255, 117, 76, 0.1)' : 'rgba(69, 178, 107, 0.1)',
                                                 border: 'none',
                                                 color: item.estimate_change >= 0 ? 'var(--secondary-color)' : 'var(--success-color)',
                                                 fontWeight: 700,
                                                 fontSize: '11px',
                                                 borderRadius: '6px',
                                                 padding: '1px 6px'
                                             }}>
                                                {item.estimate_change >= 0 ? '+' : ''}{item.estimate_change}%
                                            </Tag>
                                        </div>
                                    </div>
                                    <Row justify="space-between" align="middle" style={{ borderTop: '1px dashed rgba(0,0,0,0.05)', paddingTop: 8, marginTop: 4 }}>
                                        <Col span={12}>
                                            <div style={{ fontSize: 10, color: 'var(--text-tertiary)' }}>市值</div>
                                            <div style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-primary)' }}>¥{item.market_value}</div>
                                        </Col>
                                        <Col span={12} style={{ textAlign: 'right' }}>
                                            <div style={{ fontSize: 10, color: 'var(--text-tertiary)' }}>当日收益</div>
                                            <div style={{ fontSize: 12, fontWeight: 600, color: item.daily_gain >= 0 ? 'var(--secondary-color)' : 'var(--success-color)' }}>
                                                {item.daily_gain >= 0 ? '+' : ''}{item.daily_gain}
                                            </div>
                                        </Col>
                                    </Row>
                                </List.Item>
                            )}
                        />
                    </div>
                    
                    {/* Footer Actions */}
                    <div style={{ padding: '12px 16px', background: 'rgba(255,255,255,0.1)', borderTop: '1px solid rgba(255,255,255,0.2)' }}>
                        <Button block className="glass-btn" onClick={(e) => { e.stopPropagation(); fetchData(); }} loading={loading} 
                            style={{ 
                                background: 'linear-gradient(135deg, var(--warning-color) 0%, #FFE099 100%)', 
                                border: 'none', 
                                color: '#5A3A00', 
                                fontWeight: 700,
                                height: 36,
                                borderRadius: 10,
                                fontSize: '13px',
                                boxShadow: '0 4px 10px rgba(255, 209, 102, 0.3)'
                            }}>
                            {loading ? '同步中...' : '刷新数据'}
                        </Button>
                    </div>
                </>
            )}
        </div>
    </div>
    </>
  );
};

export default FundFloatingWindow;