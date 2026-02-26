import React, { useState, useEffect } from 'react';
import { Card, Row, Col, Statistic, Tag, Divider, Typography, Skeleton, Empty, message, Switch, Modal, Button, Timeline, Progress, Tooltip, Badge, Descriptions, List, Table, Radio, notification } from 'antd';
import { RiseOutlined, FallOutlined, InfoCircleOutlined, ClockCircleOutlined, ThunderboltOutlined, RocketOutlined, FileTextOutlined, CheckCircleOutlined, WarningOutlined, SafetyCertificateOutlined, DollarOutlined, BankOutlined, ExperimentOutlined, StockOutlined } from '@ant-design/icons';
import { getNewStockRecommendations, getFundRecommendations } from '../services/api';

const { Title, Text, Paragraph } = Typography;

const NewStocksPage = () => {
  const [recommendations, setRecommendations] = useState([]);
  const [fundRecommendations, setFundRecommendations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [strategyMode, setStrategyMode] = useState('real_active'); // 'real_active' or 'small_capital'
  const [reportModalVisible, setReportModalVisible] = useState(false);
  const [currentReportStock, setCurrentReportStock] = useState(null);
  const [lastUpdated, setLastUpdated] = useState('暂无');
  
  const isSmallCapitalMode = strategyMode === 'small_capital';

  // Daily Update Polling
  useEffect(() => {
    const checkUpdate = async () => {
      try {
        const res = await fetch('http://localhost:8000/api/market/status');
        const data = await res.json();
        if (data.last_updated && data.last_updated !== lastUpdated) {
           if (lastUpdated !== '暂无') {
              notification.info({
                  message: '每日推荐更新',
                  description: `最新推荐数据已于 ${data.last_updated} 更新，请及时查看。`,
                  placement: 'topRight',
                  duration: 5,
              });
              fetchData(); // Refresh data
           }
           setLastUpdated(data.last_updated);
        }
      } catch (e) {
        console.error("Failed to check update status", e);
      }
    };
    
    // Initial check
    checkUpdate();
    
    // Poll every 60 seconds
    const interval = setInterval(checkUpdate, 60000);
    return () => clearInterval(interval);
  }, [lastUpdated]);

  const fetchData = async () => {
    setLoading(true);
    try {
      // Simulate network delay for loading skeleton demonstration
      await new Promise(resolve => setTimeout(resolve, 800));
      
      const [stockRes, fundRes] = await Promise.all([
        getNewStockRecommendations(strategyMode),
        getFundRecommendations()
      ]);
      setRecommendations(stockRes.data || []);
      setFundRecommendations(fundRes.data || []);
    } catch (error) {
      console.error('获取推荐失败', error);
      message.error('获取推荐数据失败，请检查网络或稍后重试');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [strategyMode]);

  const handleViewReport = (stock) => {
    setCurrentReportStock(stock);
    setReportModalVisible(true);
  };

  // --- Neo-Brutalism Card Component ---
  const NeoCard = ({ title, color, children, icon, extra }) => (
    <div 
      className="neo-card"
      style={{
        background: color || 'var(--neo-card)',
        padding: 0, // Reset padding as we have header/body structure
        height: '100%',
        display: 'flex',
        flexDirection: 'column'
      }}
    >
      <div style={{ 
        padding: '12px 16px', 
        borderBottom: '3px solid var(--neo-border)',
        background: 'var(--neo-header)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between'
      }}>
        <div style={{ display: 'flex', alignItems: 'center' }}>
          {icon && <span style={{ marginRight: 8, fontSize: 18, color: '#000' }}>{icon}</span>}
          <span style={{ fontWeight: 900, fontSize: 16, color: '#000', textTransform: 'uppercase', letterSpacing: 1 }}>{title}</span>
        </div>
        {extra}
      </div>
      <div style={{ padding: '16px', flex: 1, overflow: 'auto' }}>
        {children}
      </div>
    </div>
  );

  return (
    <div style={{ 
      padding: 24, 
      background: 'transparent', // Let layout background show
      minHeight: '100%',
      fontFamily: "'Chakra Petch', sans-serif" 
    }}>
        
      {/* --- Header --- */}
      <div style={{ marginBottom: 32, textAlign: 'center' }}>
        <Title level={1} style={{ 
          fontSize: 42, 
          fontWeight: 900, 
          margin: 0, 
          textTransform: 'uppercase',
          letterSpacing: 4,
          color: 'var(--neo-text)',
          textShadow: '4px 4px 0px var(--neo-shadow-color, rgba(0,0,0,0.1))'
        }}>
          市场雷达
        </Title>
        <div style={{ 
          background: 'var(--neo-header)', 
          height: 8, 
          width: 120, 
          margin: '16px auto',
          border: '2px solid var(--neo-border)',
          boxShadow: '4px 4px 0px var(--neo-border)'
        }} />
        <p style={{ fontWeight: 600, fontSize: 16, color: 'var(--neo-text)', opacity: 0.8 }}>
          基于深度学习与大数据的实时投资风向标
        </p>
      </div>

      {/* --- Fund Recommendation Section --- */}
      <div style={{ marginBottom: 48 }}>
        <div style={{ display: 'flex', alignItems: 'center', marginBottom: 24 }}>
          <div style={{ 
            background: 'var(--neo-accent-green)', 
            border: '3px solid var(--neo-border)', 
            width: 48, 
            height: 48, 
            display: 'flex', 
            justifyContent: 'center', 
            alignItems: 'center',
            marginRight: 16,
            boxShadow: '4px 4px 0 var(--neo-border)'
          }}>
            <ThunderboltOutlined style={{ fontSize: 24, color: '#000' }} />
          </div>
          <Title level={3} style={{ margin: 0, fontWeight: 900, textTransform: 'uppercase' }}>基金预测 (48h)</Title>
        </div>

        <Row gutter={[24, 24]}>
          {loading ? (
            Array(3).fill(0).map((_, i) => (
              <Col xs={24} sm={12} md={8} key={i}>
                <div className="neo-card" style={{ height: 300 }}>
                  <Skeleton active paragraph={{ rows: 6 }} />
                </div>
              </Col>
            ))
          ) : fundRecommendations.length > 0 ? (
            fundRecommendations.map(fund => (
              <Col xs={24} sm={12} md={8} key={fund.code}>
                <NeoCard 
                  title={`${fund.name}`} 
                  color="var(--neo-card)"
                  icon={<RiseOutlined />}
                  extra={<Tag color="black" style={{ border: '2px solid #000', fontWeight: 'bold' }}>{fund.code}</Tag>}
                >
                  <Statistic 
                    title={<span style={{ fontWeight: 700, color: 'var(--neo-text)' }}>预计涨幅</span>}
                    value={fund.predicted_rise} 
                    valueStyle={{ 
                      color: parseFloat(fund.predicted_rise) > 0 ? 'var(--up-color)' : 'var(--down-color)', 
                      fontWeight: 900, 
                      fontSize: 36, 
                      fontFamily: 'monospace' 
                    }}
                    prefix={<RiseOutlined />}
                  />
                  <Divider style={{ borderColor: '#000', margin: '16px 0', borderBottomWidth: 2 }} />
                  
                  <div style={{ marginBottom: 12 }}>
                    <div style={{ display: 'flex', alignItems: 'center', marginBottom: 4 }}>
                      <ClockCircleOutlined style={{ marginRight: 8 }} />
                      <strong style={{ fontSize: 12, textTransform: 'uppercase' }}>最佳买点:</strong>
                    </div>
                    <Tag color="#000" style={{ 
                      fontSize: 14, 
                      padding: '4px 10px', 
                      borderRadius: 4, 
                      fontWeight: 700,
                      border: '1px solid #000' 
                    }}>
                      {fund.best_buy_time}
                    </Tag>
                  </div>
                  
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', marginBottom: 4 }}>
                      <InfoCircleOutlined style={{ marginRight: 8 }} />
                      <strong style={{ fontSize: 12, textTransform: 'uppercase' }}>推荐逻辑:</strong>
                    </div>
                    <div style={{ fontSize: 14, lineHeight: 1.4, fontWeight: 500 }}>
                      {fund.reason}
                    </div>
                  </div>
                </NeoCard>
              </Col>
            ))
          ) : (
            <Col span={24}>
               <Empty description={<span style={{ fontWeight: 700 }}>暂无基金推荐数据</span>} />
            </Col>
          )}
        </Row>
      </div>

      {/* --- Stock Recommendation Section --- */}
      <div>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 24 }}>
          <div style={{ display: 'flex', alignItems: 'center' }}>
            <div style={{ 
              background: 'var(--neo-accent-orange)', 
              border: '3px solid var(--neo-border)', 
              width: 48, 
              height: 48, 
              display: 'flex', 
              justifyContent: 'center', 
              alignItems: 'center',
              marginRight: 16,
              boxShadow: '4px 4px 0 var(--neo-border)'
            }}>
              <RocketOutlined style={{ fontSize: 24, color: '#000' }} />
            </div>
            <div>
              <Title level={3} style={{ margin: 0, fontWeight: 900, textTransform: 'uppercase' }}>新股申购 / 推荐</Title>
              <Text type="secondary" style={{ fontSize: 12, fontWeight: 700 }}>数据更新时间: {lastUpdated}</Text>
            </div>
          </div>
          <div style={{ display: 'flex', alignItems: 'center' }}>
            <Radio.Group 
              value={strategyMode} 
              onChange={e => setStrategyMode(e.target.value)}
              buttonStyle="solid"
              style={{ marginRight: 16 }}
              className="neo-radio-group"
            >
              <Radio.Button value="real_active" style={{ fontWeight: 700 }}>实盘推荐 (A股)</Radio.Button>
              <Radio.Button value="small_capital" style={{ fontWeight: 700 }}>小资金打板 (IPO)</Radio.Button>
            </Radio.Group>
          </div>
        </div>
        
        {strategyMode === 'real_active' ? (
          <div className="neo-card" style={{ padding: 0, overflow: 'hidden' }}>
            <Table 
              dataSource={recommendations} 
              rowKey="code"
              loading={loading}
              pagination={{ pageSize: 10 }}
              columns={[
                { title: '代码', dataIndex: 'code', key: 'code', render: text => <Tag color="default" style={{ border: '1px solid #000', fontWeight: 'bold' }}>{text}</Tag> },
                { title: '名称', dataIndex: 'name', key: 'name', render: text => <b style={{ fontSize: 16 }}>{text}</b> },
                { title: '所属概念/行业', dataIndex: 'concept', key: 'concept', render: text => <Tag color="#6C5DD3" style={{ color: '#fff' }}>{text}</Tag> },
                { title: '现价', dataIndex: 'latest_price', key: 'latest_price', render: val => <span style={{ fontWeight: 700 }}>¥{val?.toFixed(2)}</span> },
                { title: '涨跌幅', dataIndex: 'change_percent', key: 'change_percent', render: val => <span style={{ color: val > 0 ? 'var(--up-color)' : 'var(--down-color)', fontWeight: 900 }}>{val > 0 ? '+' : ''}{val}%</span> },
                { title: 'PE(TTM)', dataIndex: 'industry_pe', key: 'pe', render: val => val ? val.toFixed(1) : '-' },
                { title: '推荐理由', dataIndex: 'recommendation_reason', key: 'reason', width: 250, render: text => <span style={{ fontSize: 12 }}>{text}</span> },
                { title: '目标价区间', dataIndex: 'target_price_range', key: 'target', render: val => <Tag color="purple">{val}</Tag> },
                { title: '建议仓位', dataIndex: 'position_suggest', key: 'pos', render: val => <b>{val}</b> },
                { title: '风险等级', dataIndex: 'risk_level', key: 'risk', render: val => <Tag color={val === '低风险' ? 'var(--up-color)' : val === '中风险' ? 'var(--warning-color)' : 'var(--down-color)'} style={{ border: '1px solid currentColor', fontWeight: 'bold' }}>{val}</Tag> },
                { title: '预期周期', dataIndex: 'holding_period', key: 'period' },
              ]}
            />
          </div>
        ) : (
        <Row gutter={[24, 24]}>
          {loading ? (
             Array(3).fill(0).map((_, i) => (
              <Col xs={24} sm={12} md={8} lg={6} key={i}>
                <div className="neo-card" style={{ height: 300 }}>
                  <Skeleton active paragraph={{ rows: 6 }} />
                </div>
              </Col>
            ))
          ) : recommendations.length > 0 ? (
            recommendations.map(stock => {
              // Calculate display values
              const changeVal = parseFloat(stock.change_percent);
              const isPositive = changeVal > 0;
              const prefix = isPositive ? '+' : '';
              
              const bestBuyInfo = stock.analysis?.next_day_forecast?.trend === '看涨' 
                  ? `目标价: ¥${stock.analysis.next_day_forecast.target_price}` 
                  : (stock.analysis?.auction_strategy_925 || `上市日期: ${stock.listing_date}`);

              return (
                <Col xs={24} sm={12} md={8} lg={6} key={stock.code}>
                  <NeoCard 
                    title={stock.name} 
                    color="var(--neo-card)" 
                    icon={<span style={{ fontSize: 12, border: '2px solid #000', padding: '2px 6px', fontWeight: 'bold' }}>{stock.code}</span>}
                  >
                    <Row gutter={16} align="middle">
                      <Col span={12}>
                        <Statistic 
                          title={<span style={{ fontWeight: 700, color: 'var(--neo-text)', fontSize: 12 }}>最新价</span>}
                          value={stock.latest_price} 
                          precision={2}
                          prefix="¥"
                          valueStyle={{ color: 'var(--neo-text)', fontWeight: 800, fontSize: 24 }}
                        />
                      </Col>
                      <Col span={12}>
                        <Statistic 
                          title={<span style={{ fontWeight: 700, color: 'var(--neo-text)', fontSize: 12 }}>涨跌幅</span>}
                          value={stock.change_percent} 
                          precision={2}
                          prefix={prefix}
                          suffix="%"
                          valueStyle={{ color: isPositive ? 'var(--up-color)' : 'var(--down-color)', fontWeight: 900, fontSize: 24 }}
                        />
                      </Col>
                    </Row>
                    
                    {/* Small Capital Mode Extra Info */}
                    {isSmallCapitalMode && stock.score && (
                       <div style={{ marginTop: 12, marginBottom: 12 }}>
                          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                            <span style={{ fontWeight: 700, fontSize: 12, color: 'var(--neo-text)' }}>综合评分</span>
                            <span style={{ fontWeight: 900, fontSize: 12, color: 'var(--neo-text)' }}>{stock.score}分</span>
                          </div>
                          <Progress percent={stock.score} showInfo={false} strokeColor="var(--neo-header)" trailColor="var(--neo-border)" size="small" />
                          <div style={{ marginTop: 8, display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '4px' }}>
                             {stock.concept && <Tag color="purple" style={{ border: '1px solid #000' }}>{stock.concept}</Tag>}
                             <Tag color={stock.risk_level === '低风险' || stock.risk_level === '低' ? 'success' : stock.risk_level === '中风险' || stock.risk_level === '中' ? 'warning' : 'error'} style={{ border: '1px solid currentColor', fontWeight: 'bold' }}>
                                {stock.risk_level}
                             </Tag>
                             {stock.type === 'ipo' && <Tag color="#FF5F5F" style={{ border: '1px solid #000' }}>建议申购</Tag>}
                             {stock.type === 'hot_stock' && <Tag color="magenta" style={{ border: '1px solid #000' }}>热门短线</Tag>}
                          </div>
                       </div>
                    )}
                    
                    <div style={{ 
                      marginTop: 16, 
                      padding: 12, 
                      background: 'var(--neo-bg)', 
                      border: '2px solid var(--neo-border)', 
                      boxShadow: '4px 4px 0 rgba(0,0,0,0.1)' 
                    }}>
                      <div style={{ marginBottom: 8, display: 'flex', alignItems: 'flex-start' }}>
                        <RocketOutlined style={{ marginRight: 8, marginTop: 4, color: 'var(--neo-accent-blue)' }} />
                        <div>
                          <strong style={{ display: 'block', fontSize: 12, color: 'var(--neo-text)', textTransform: 'uppercase', opacity: 0.7 }}>核心看点</strong>
                          <span style={{ fontWeight: 700, fontSize: 13, color: 'var(--neo-text)' }}>
                            {bestBuyInfo.length > 20 ? bestBuyInfo.substring(0, 20) + '...' : bestBuyInfo}
                          </span>
                        </div>
                      </div>
                      
                      {stock.analysis && (
                         <div style={{ marginTop: 8, borderTop: '1px dashed var(--neo-border)', paddingTop: 8 }}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                               <span style={{ fontSize: 12, fontWeight: 700, color: 'var(--neo-text)' }}>趋势预测:</span>
                               <Tag color={stock.analysis.next_day_forecast.trend === '看涨' ? 'error' : 'success'} style={{ border: '1px solid currentColor', fontWeight: 'bold' }}>
                                 {stock.analysis.next_day_forecast.trend}
                               </Tag>
                            </div>
                         </div>
                      )}
                      
                      {strategyMode === 'small_capital' && (
                        <Button 
                          block 
                          className="neo-btn"
                          style={{ marginTop: 12, fontWeight: 700 }}
                          onClick={() => handleViewReport(stock)}
                        >
                          查看申购报告
                        </Button>
                      )}
                    </div>
                  </NeoCard>
                </Col>
              );
            })
          ) : (
            <Col span={24}>
               <Empty description={<span style={{ fontWeight: 700 }}>暂无新股推荐数据</span>} />
            </Col>
          )}
        </Row>
        )}
        
        {/* Recommendation Report Modal */}
        <Modal
          title={
            <div style={{ display: 'flex', alignItems: 'center' }}>
              <FileTextOutlined style={{ marginRight: 8 }} />
              <span style={{ fontWeight: 800 }}>{currentReportStock?.name} ({currentReportStock?.code}) 申购推荐报告</span>
            </div>
          }
          visible={reportModalVisible}
          onCancel={() => setReportModalVisible(false)}
          footer={[
            <Button key="close" onClick={() => setReportModalVisible(false)} style={{ fontWeight: 700 }}>
              关闭
            </Button>
          ]}
          width={700}
          bodyStyle={{ fontFamily: "'Chakra Petch', sans-serif" }}
        >
          {currentReportStock && (
            <div>
              <Row gutter={[24, 24]}>
                <Col span={12}>
                   <Card title="综合评估" bordered={false} size="small" headStyle={{ fontWeight: 700 }}>
                      <div style={{ textAlign: 'center', marginBottom: 16 }}>
                        <Progress type="circle" percent={currentReportStock.score} format={percent => `${percent}分`} strokeColor="#000" />
                      </div>
                      <Descriptions column={1} size="small" bordered>
                        <Descriptions.Item label="风险等级">
                           <Tag color={currentReportStock.risk_level === '低' ? 'green' : 'red'}>{currentReportStock.risk_level}</Tag>
                        </Descriptions.Item>
                        <Descriptions.Item label="中签率">{currentReportStock.winning_rate ? (currentReportStock.winning_rate * 100).toFixed(2) + '%' : 'N/A'}</Descriptions.Item>
                        <Descriptions.Item label="行业PE">{currentReportStock.industry_pe}</Descriptions.Item>
                      </Descriptions>
                   </Card>
                </Col>
                <Col span={12}>
                   <Card title="申购建议" bordered={false} size="small" headStyle={{ fontWeight: 700 }}>
                      <Timeline>
                        <Timeline.Item color="green" dot={<ClockCircleOutlined />}>
                           <span style={{ fontWeight: 700 }}>T日申购:</span> {currentReportStock.listing_date}
                        </Timeline.Item>
                        <Timeline.Item color="blue" dot={<DollarOutlined />}>
                           <span style={{ fontWeight: 700 }}>建议数量:</span> {currentReportStock.optimal_share_qty || 1000}股
                        </Timeline.Item>
                        <Timeline.Item color="red" dot={<WarningOutlined />}>
                           <span style={{ fontWeight: 700 }}>最大止损:</span> ¥{currentReportStock.max_loss_amount?.toFixed(0) || 0} (2%)
                        </Timeline.Item>
                      </Timeline>
                      <div style={{ background: '#f5f5f5', padding: 8, borderRadius: 4, marginTop: 8 }}>
                         <Text strong><BankOutlined /> 资金分配:</Text> 建议占用仓位不超过30%。
                      </div>
                   </Card>
                </Col>
              </Row>
              
              <Divider orientation="left" style={{ borderColor: '#000' }}><ExperimentOutlined /> 推荐理由</Divider>
              <List
                size="small"
                dataSource={currentReportStock.recommendation_reason || []}
                renderItem={item => (
                  <List.Item>
                    <Typography.Text><CheckCircleOutlined style={{ color: 'green', marginRight: 8 }} /> {item}</Typography.Text>
                  </List.Item>
                )}
              />
              
              <Divider orientation="left" style={{ borderColor: '#000' }}><SafetyCertificateOutlined /> 替代标的</Divider>
              <div style={{ display: 'flex', gap: 8 }}>
                 <Tag>暂无同行业更优标的</Tag>
              </div>
            </div>
          )}
        </Modal>
      </div>
    </div>
  );
};

export default NewStocksPage;
