import React, { useState, useEffect } from 'react';
import { Table, Tag, Button, Card, Row, Col, Statistic, Select, Descriptions, Collapse, List, Typography } from 'antd';
import { getSignals, getHoldings } from '../services/api';
import { WarningOutlined, CheckCircleOutlined, CloseCircleOutlined, RiseOutlined, FallOutlined, InfoCircleOutlined } from '@ant-design/icons';

const { Panel } = Collapse;
const { Text, Title } = Typography;

const SignalsPage = () => {
  const [holdings, setHoldings] = useState([]);
  const [signals, setSignals] = useState([]);
  const [loading, setLoading] = useState(false);

  const fetchSignals = async () => {
    setLoading(true);
    try {
      const holdingsRes = await getHoldings();
      setHoldings(holdingsRes.data);
      
      const stockCodes = holdingsRes.data.map(h => h.stock_code);
      if (stockCodes.length === 0) {
          // If no holdings, generate for some sample stocks
          stockCodes.push('600519', '000858', '601318');
      }
      
      const signalsRes = await getSignals(stockCodes);
      setSignals(signalsRes.data);
    } catch (error) {
      console.error('获取信号失败');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSignals();
  }, []);

  const columns = [
    { title: '代码', dataIndex: 'code', key: 'code', render: text => <b>{text}</b> },
    { title: '名称', dataIndex: 'name', key: 'name' },
    { 
        title: '信号', 
        dataIndex: 'signal', 
        key: 'signal',
        render: (text) => {
            let background = '#8A8A8A';
            let label = text;
            let boxShadow = 'none';
            
            if (text === 'BUY') { 
                background = 'var(--gradient-gain-positive)'; 
                label = '买入'; 
                boxShadow = 'var(--shadow-up)';
            }
            if (text === 'SELL') { 
                background = 'var(--gradient-gain-negative)'; 
                label = '卖出'; 
                boxShadow = 'var(--shadow-down)';
            }
            if (text === 'HOLD') { label = '持有'; }
            
            return (
                <div style={{ 
                    background: background,
                    color: '#fff',
                    padding: '2px 8px',
                    borderRadius: '4px',
                    display: 'inline-block',
                    fontWeight: 'bold',
                    fontSize: '12px',
                    boxShadow: boxShadow
                }}>
                    {label}
                </div>
            );
        }
    },
    { 
        title: '置信度', 
        dataIndex: 'confidence', 
        key: 'confidence',
        render: (text) => <b>{(text * 100).toFixed(0)}%</b>
    },
    { title: '理由', dataIndex: 'reason', key: 'reason' },
  ];

  const expandedRowRender = (record) => {
    const { analysis } = record;
    if (!analysis) return null;

    return (
        <div className="glass-card" style={{ padding: 16, marginTop: 16, border: 'none' }}>
            <Descriptions 
                title={<span style={{color: 'var(--text-primary)'}}>深度分析</span>} 
                bordered={false} 
                column={1} 
                labelStyle={{ fontWeight: 'bold', color: 'var(--text-secondary)' }} 
                contentStyle={{ color: 'var(--text-primary)' }}
            >
                <Descriptions.Item label="摘要">{analysis.summary}</Descriptions.Item>
                <Descriptions.Item label="新闻舆情">
                    <Row gutter={16}>
                        <Col span={12}>
                            <List
                                header={<div style={{ fontWeight: 'bold', color: 'var(--up-color)' }}><RiseOutlined /> 利好因素</div>}
                                dataSource={analysis.news_sentiment.good_news}
                                renderItem={item => <List.Item style={{ padding: '4px 0' }}>• {item}</List.Item>}
                                size="small"
                                split={false}
                            />
                        </Col>
                        <Col span={12}>
                            <List
                                header={<div style={{ fontWeight: 'bold', color: 'var(--down-color)' }}><FallOutlined /> 风险因素</div>}
                                dataSource={analysis.news_sentiment.bad_news}
                                renderItem={item => <List.Item style={{ padding: '4px 0' }}>• {item}</List.Item>}
                                size="small"
                                split={false}
                            />
                        </Col>
                    </Row>
                </Descriptions.Item>
                <Descriptions.Item label="明日预测">
                    <div style={{ 
                        background: analysis.next_day_forecast.trend === 'Bullish' || analysis.next_day_forecast.trend === '看涨' ? 'var(--gradient-gain-positive)' : 'var(--gradient-gain-negative)',
                        color: '#fff',
                        padding: '2px 8px',
                        borderRadius: '4px',
                        display: 'inline-block',
                        fontWeight: 'bold',
                        marginRight: 8,
                        boxShadow: analysis.next_day_forecast.trend === 'Bullish' || analysis.next_day_forecast.trend === '看涨' ? 'var(--shadow-up)' : 'var(--shadow-down)'
                    }}>
                        {analysis.next_day_forecast.trend.toUpperCase()}
                    </div> 
                    目标价: ¥{analysis.next_day_forecast.target_price} (概率: {analysis.next_day_forecast.probability})
                </Descriptions.Item>
                <Descriptions.Item label="9:25 竞价策略">
                    <InfoCircleOutlined style={{ marginRight: 8 }} />
                    {analysis.auction_strategy_925}
                </Descriptions.Item>
            </Descriptions>
        </div>
    );
  };

  return (
    <div style={{ padding: 24 }}>
        <div className="glass-widget" style={{ padding: 24 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
                <Title level={2} style={{ margin: 0, fontFamily: 'Chakra Petch', color: 'var(--text-primary)' }}>智能信号</Title>
                <button className="glass-btn primary" onClick={fetchSignals}>刷新分析</button>
            </div>
            
            <div className="glass-table">
                <Table 
                    columns={columns} 
                    dataSource={signals} 
                    rowKey="code" 
                    loading={loading} 
                    pagination={false}
                    expandable={{
                        expandedRowRender,
                        defaultExpandAllRows: true,
                        expandRowByClick: true
                    }}
                    bordered={false}
                />
            </div>
        </div>
    </div>
  );
};

export default SignalsPage;
