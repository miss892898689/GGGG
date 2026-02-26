import React, { useState, useEffect } from 'react';
import { Table, Input, Button, Card, Row, Col, Statistic, Tag, Tooltip, Descriptions, List, Typography, message } from 'antd';
import { SearchOutlined, ReloadOutlined, DeleteOutlined, LockOutlined, RiseOutlined, FallOutlined, InfoCircleOutlined } from '@ant-design/icons';
import { getRealtimeData, getWatchlist, addWatchlist, deleteWatchlist } from '../services/api';
import { storageUtils } from '../utils/storageUtils';

const MarketPage = () => {
  const [stockCodes, setStockCodes] = useState([]); // Manual list from backend
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(false);
  const [inputValue, setInputValue] = useState('');

  // Load watchlist on mount
  useEffect(() => {
    const loadWatchlist = async () => {
        try {
            const res = await getWatchlist();
            if (res.data && Array.isArray(res.data)) {
                setStockCodes(res.data);
                // Backup to local storage
                storageUtils.save('market_manual_codes', res.data);
            }
        } catch (error) {
            console.error('Failed to load watchlist from server', error);
            // Fallback to localStorage
            const localCodes = storageUtils.load('market_manual_codes', []);
            if (localCodes.length > 0) {
                setStockCodes(localCodes);
                message.warning('连接服务器失败，已加载本地缓存数据');
            }
        }
    };
    loadWatchlist();
  }, []);

  const fetchData = async () => {
    setLoading(true);
    try {
        if (stockCodes.length === 0) {
            setData([]);
            setLoading(false);
            return;
        }

        // Fetch market data for manual list only
        const marketRes = await getRealtimeData(stockCodes);
        setData(marketRes.data);
    } catch (error) {
        console.error('获取数据失败');
    } finally {
        setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 5000); // Refresh every 5s
    return () => clearInterval(interval);
  }, [stockCodes]); // Re-run if manual list changes

  const handleAddStock = async () => {
    if (!inputValue) return;
    
    // Validate stock code (6 digits)
    if (!/^\d{6}$/.test(inputValue)) {
        message.error('请输入有效的6位股票代码');
        return;
    }

    if (stockCodes.includes(inputValue)) {
      message.warning('该股票已在列表中');
      return;
    }

    try {
        const res = await addWatchlist(inputValue);
        if (res.data) {
             setStockCodes(res.data);
             // Update local backup
             storageUtils.save('market_manual_codes', res.data);
             setInputValue('');
             message.success('添加成功');
        }
    } catch (error) {
        console.error('添加失败', error);
        message.error('添加失败，请重试');
    }
  };

  const handleDeleteStock = async (codeToDelete) => {
    try {
        const res = await deleteWatchlist(codeToDelete);
        if (res.data) {
            setStockCodes(res.data);
            // Update local backup
            storageUtils.save('market_manual_codes', res.data);
            message.success('删除成功');
        }
    } catch (error) {
        console.error('删除失败', error);
        message.error('删除失败，请重试');
    }
  };

  const columns = [
    { title: '代码', dataIndex: 'code', key: 'code', render: text => <span style={{ fontFamily: 'Chakra Petch', fontWeight: 600 }}>{text}</span> },
    { 
        title: '名称', 
        dataIndex: 'name', 
        key: 'name',
        render: text => <span style={{ fontWeight: 600 }}>{text}</span>
    },
    { 
      title: '最新价', 
      dataIndex: 'price', 
      key: 'price',
      render: (text, record) => {
        let color = '#8A8A8A';
        if (record.change_percent > 0) color = 'var(--up-color)';
        if (record.change_percent < 0) color = 'var(--down-color)';
        
        return (
            <span style={{ 
                color: color, 
                fontWeight: 'bold',
                fontFamily: 'Chakra Petch'
            }}>
            {text}
            </span>
        );
      }
    },
    { 
      title: '涨跌幅', 
      dataIndex: 'change_percent', 
      key: 'change_percent',
      render: (text) => {
        const val = parseFloat(text);
        let background = '#8A8A8A';
        let boxShadow = 'none';
        
        if (val > 0) {
            background = 'var(--gradient-gain-positive)';
            boxShadow = 'var(--shadow-up)';
        } else if (val < 0) {
            background = 'var(--gradient-gain-negative)';
            boxShadow = 'var(--shadow-down)';
        }

        return (
            <div style={{ 
                background: background,
                color: '#fff',
                padding: '4px 12px',
                borderRadius: '6px',
                display: 'inline-block',
                fontWeight: 700,
                fontFamily: 'Chakra Petch',
                fontSize: '12px',
                boxShadow: boxShadow
            }}>
                {val > 0 ? '+' : ''}{text}%
            </div>
        );
      }
    },
    { title: '成交量', dataIndex: 'volume', key: 'volume', render: text => <span style={{ fontFamily: 'Chakra Petch' }}>{text}</span> },
    { title: '成交额', dataIndex: 'amount', key: 'amount', render: text => <span style={{ fontFamily: 'Chakra Petch' }}>{text}</span> },
    { title: '换手率', dataIndex: 'turnover_rate', key: 'turnover_rate', render: text => <span style={{ fontFamily: 'Chakra Petch' }}>{text}%</span> },
    { title: '市盈率(动)', dataIndex: 'pe', key: 'pe', render: text => <span style={{ fontFamily: 'Chakra Petch' }}>{text}</span> },
    {
      title: '信号',
      dataIndex: 'signal',
      key: 'signal',
      render: (text) => {
          let color = 'default';
          let label = text;
          if (text === 'BUY') { color = 'var(--up-color)'; label = '买入'; }
          if (text === 'SELL') { color = 'var(--down-color)'; label = '卖出'; }
          if (text === 'HOLD') { color = 'var(--warning-color)'; label = '持有'; }
          
          // Using solid tags for signals
          return (
            <Tag color={color} style={{ 
                fontWeight: 800, 
                border: 'none', 
                padding: '2px 10px',
                borderRadius: '6px'
            }}>
                {label}
            </Tag>
          );
      }
    },
    {
      title: '操作',
      key: 'action',
      render: (text, record) => (
        <Tooltip title="删除">
          <Button 
            type="text" 
            danger 
            icon={<DeleteOutlined />} 
            onClick={() => handleDeleteStock(record.code)} 
            style={{ color: 'var(--text-secondary)' }}
          />
        </Tooltip>
      ),
    },
  ];

  const expandedRowRender = (record) => {
    const { analysis } = record;
    if (!analysis) return null;

    return (
        <div style={{ padding: 16, background: 'rgba(255,255,255,0.05)', borderRadius: 8, marginTop: 8 }}>
            <Descriptions title={<span style={{color: 'var(--text-primary)'}}>深度分析</span>} column={1} labelStyle={{ fontWeight: 'bold', color: 'var(--text-secondary)' }} contentStyle={{ color: 'var(--text-primary)' }}>
                <Descriptions.Item label="摘要">{analysis.summary}</Descriptions.Item>
                <Descriptions.Item label="新闻舆情">
                    <Row gutter={16}>
                        <Col span={12}>
                            <List
                                header={<div style={{ fontWeight: 'bold', color: 'var(--up-color)' }}><RiseOutlined /> 利好因素</div>}
                                dataSource={analysis.news_sentiment.good_news}
                                renderItem={item => <List.Item style={{ padding: '4px 0', border: 'none', color: 'var(--text-primary)' }}>• {item}</List.Item>}
                                size="small"
                                split={false}
                            />
                        </Col>
                        <Col span={12}>
                            <List
                                header={<div style={{ fontWeight: 'bold', color: 'var(--down-color)' }}><FallOutlined /> 风险因素</div>}
                                dataSource={analysis.news_sentiment.bad_news}
                                renderItem={item => <List.Item style={{ padding: '4px 0', border: 'none', color: 'var(--text-primary)' }}>• {item}</List.Item>}
                                size="small"
                                split={false}
                            />
                        </Col>
                    </Row>
                </Descriptions.Item>
                <Descriptions.Item label="明日预测">
                    <Tag color={analysis.next_day_forecast.trend === 'Bullish' || analysis.next_day_forecast.trend === '看涨' ? 'var(--up-color)' : 'var(--down-color)'} style={{ border: 'none', fontWeight: 'bold' }}>
                        {analysis.next_day_forecast.trend.toUpperCase()}
                    </Tag> 
                    目标价: ¥{analysis.next_day_forecast.target_price} (概率: {analysis.next_day_forecast.probability})
                </Descriptions.Item>
                <Descriptions.Item label="9:25 竞价策略">
                    <InfoCircleOutlined style={{ marginRight: 8, color: 'var(--primary-color)' }} />
                    {analysis.auction_strategy_925}
                </Descriptions.Item>
            </Descriptions>
        </div>
    );
  };

  return (
    <div style={{ padding: 24 }}>
      <Row gutter={[16, 16]}>
        <Col span={24}>
          <div className="glass-widget" style={{ padding: '24px' }}>
            {/* Header */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                    <div style={{ 
                        width: 40, height: 40, 
                        borderRadius: '50%', 
                        background: 'linear-gradient(135deg, var(--primary-color) 0%, #8F85E3 100%)',
                        display: 'flex', alignItems: 'center', justifyContent: 'center',
                        boxShadow: '0 4px 8px rgba(108, 93, 211, 0.3)'
                    }}>
                        <RiseOutlined style={{ color: '#fff', fontSize: 20 }} />
                    </div>
                    <span style={{ fontSize: 20, fontWeight: 700, color: 'var(--text-primary)', fontFamily: 'Chakra Petch' }}>实时行情监控</span>
                </div>
            </div>

            <div style={{ marginBottom: 24, display: 'flex', gap: '12px' }}>
              <Input 
                placeholder="输入股票代码 (如 600519)" 
                value={inputValue}
                onChange={e => setInputValue(e.target.value)}
                className="glass-input"
                style={{ width: 240 }}
                onPressEnter={handleAddStock}
                bordered={false}
              />
              <button className="glass-btn primary" onClick={handleAddStock} style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                <SearchOutlined /> 添加监控
              </button>
              <button className="glass-btn" onClick={fetchData} style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                <ReloadOutlined /> 刷新
              </button>
            </div>

            <div className="glass-table">
                <Table 
                  columns={columns} 
                  dataSource={data} 
                  rowKey="code" 
                  loading={loading}
                  pagination={false}
                  bordered={false}
                  expandable={{
                    expandedRowRender,
                    expandRowByClick: true
                  }}
                />
            </div>
          </div>
        </Col>
      </Row>
    </div>
  );
};

export default MarketPage;
