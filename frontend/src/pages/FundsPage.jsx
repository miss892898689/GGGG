import React, { useState, useEffect } from 'react';
import { Table, Button, Modal, Form, Input, InputNumber, Popconfirm, message, Statistic, Card, Row, Col, Tag, Descriptions, Spin, Alert, Rate, Space, Typography, Radio } from 'antd';
import { PlusOutlined, DeleteOutlined, FundOutlined, SaveOutlined, ClearOutlined } from '@ant-design/icons';
import { getFundHoldings, addFundHolding, deleteFundHolding, getFundInfo, getFundDeepAnalysis } from '../services/api';
import { storageUtils } from '../utils/storageUtils';

const { Text } = Typography;

const ExpandedFundAnalysis = ({ record }) => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [period, setPeriod] = useState('1Y');

  useEffect(() => {
    let isMounted = true;
    setLoading(true);
    getFundDeepAnalysis(record.code, period)
      .then(response => {
        if (isMounted) {
          setData(response.data);
          setLoading(false);
        }
      })
      .catch(err => {
        if (isMounted) {
          console.error("Deep analysis fetch failed", err);
          setError("无法加载深度分析数据");
          setLoading(false);
        }
      });
    return () => { isMounted = false; };
  }, [record.code, period]);

  const { next_day_prediction, operation_advice } = record;

  return (
    <div style={{ padding: 16, background: '#fff', border: '2px solid #000', borderRadius: 8 }}>
      <Descriptions title="短期趋势预测 (现有模型)" bordered column={1} labelStyle={{ fontWeight: 'bold', borderRight: '2px solid #000', width: '150px' }} contentStyle={{ borderBottom: '1px solid #000' }}>
          {next_day_prediction && (
              <Descriptions.Item label="明日涨跌预测">
                  <div style={{ 
                      background: next_day_prediction.target_change > 0 ? 'var(--gradient-gain-positive)' : 'var(--gradient-gain-negative)',
                      color: '#fff',
                      padding: '2px 8px',
                      borderRadius: '4px',
                      display: 'inline-block',
                      fontWeight: 'bold',
                      boxShadow: next_day_prediction.target_change > 0 ? 'var(--shadow-up)' : 'var(--shadow-down)'
                  }}>
                      {next_day_prediction.trend}
                  </div>
                  <span style={{ marginLeft: 8 }}>
                      概率: {next_day_prediction.probability} | 预期波动: {next_day_prediction.target_change > 0 ? '+' : ''}{next_day_prediction.target_change}%
                  </span>
              </Descriptions.Item>
          )}
          {operation_advice && (
              <Descriptions.Item label="2:30 操作建议">
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                       <div style={{ 
                           background: operation_advice.type === 'BUY' ? 'var(--gradient-gain-positive)' : operation_advice.type === 'SELL' ? 'var(--gradient-gain-negative)' : '#8A8A8A',
                           color: '#fff',
                           padding: '2px 8px',
                           borderRadius: '4px',
                           fontWeight: 'bold',
                           fontSize: '14px',
                           boxShadow: '0 2px 4px rgba(0,0,0,0.1)'
                       }}>
                          {operation_advice.action}
                      </div>
                      {operation_advice.type !== 'HOLD' && (
                          <span style={{ fontWeight: 'bold' }}>
                              建议金额: {operation_advice.amount}元
                          </span>
                      )}
                      <span style={{ color: '#666', fontSize: '12px' }}>({operation_advice.reason})</span>
                  </div>
              </Descriptions.Item>
          )}
      </Descriptions>

      <div style={{ marginTop: 24 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
            <Text strong style={{ fontSize: 16, borderLeft: '4px solid #000', paddingLeft: 8 }}>
                深度持仓分析 & 智能加仓 (新功能)
            </Text>
            <Radio.Group value={period} onChange={e => setPeriod(e.target.value)} buttonStyle="solid" size="small">
                <Radio.Button value="1M">近1月</Radio.Button>
                <Radio.Button value="3M">近3月</Radio.Button>
                <Radio.Button value="6M">近6月</Radio.Button>
                <Radio.Button value="1Y">近1年</Radio.Button>
            </Radio.Group>
          </div>
          
          {loading ? (
             <div style={{ textAlign: 'center', padding: 20 }}><Spin tip="正在进行多维深度分析..." /></div>
          ) : error ? (
             <Alert message={error} type="error" showIcon />
          ) : data ? (
             <Descriptions bordered column={{ xxl: 2, xl: 2, lg: 2, md: 1, sm: 1, xs: 1 }} labelStyle={{ fontWeight: 'bold', background: '#fafafa' }}>
                <Descriptions.Item label="所属板块">
                    <Tag color="#6C5DD3">{data.sector}</Tag>
                </Descriptions.Item>
                <Descriptions.Item label="基金经理评分">
                   <Rate disabled allowHalf value={data.analysis.manager_score / 20} count={5} style={{ fontSize: 16 }} /> 
                   <span style={{ marginLeft: 8, fontWeight: 'bold' }}>{data.analysis.manager_score}分</span>
                </Descriptions.Item>
                <Descriptions.Item label={`最大回撤 (${period})`}>
                   <span style={{ color: 'green', fontWeight: 'bold' }}>{data.analysis.max_drawdown}</span>
                </Descriptions.Item>
                <Descriptions.Item label="夏普比率">
                   {data.analysis.sharpe_ratio}
                </Descriptions.Item>
                <Descriptions.Item label="波动率">
                   {data.analysis.volatility}
                </Descriptions.Item>
                <Descriptions.Item label="智能加仓策略" span={2}>
                    {data.smart_add_position.advice === 'BUY' ? (
                        <Alert 
                            message={<span style={{ fontWeight: 'bold' }}>建议加仓: {data.smart_add_position.amount}元</span>}
                            description={
                                <div>
                                    <div style={{ marginTop: 4 }}>理由: {data.smart_add_position.reason}</div>
                                    <div style={{ marginTop: 8 }}>
                                        {data.risk_tips.map((tip, idx) => (
                                            <Tag key={idx} color="orange" style={{ marginRight: 4 }}>{tip}</Tag>
                                        ))}
                                    </div>
                                </div>
                            }
                            type="warning"
                            showIcon
                            style={{ border: '1px solid #faad14', background: '#fffbe6' }}
                        />
                    ) : (
                        <Alert 
                            message="当前无需加仓" 
                            description={data.smart_add_position.reason} 
                            type="info" 
                            showIcon 
                        />
                    )}
                </Descriptions.Item>
             </Descriptions>
          ) : null}
      </div>
    </div>
  );
};

const FundsPage = () => {
  const [funds, setFunds] = useState([]);
  const [isModalVisible, setIsModalVisible] = useState(false);
  const [loading, setLoading] = useState(false);
  const [form] = Form.useForm();
  const [summary, setSummary] = useState({ totalValue: 0, totalGain: 0, totalDailyGain: 0 });

  // Load form draft on modal open
  useEffect(() => {
    if (isModalVisible) {
        const draft = storageUtils.load('fund_form_draft', null);
        if (draft) {
            form.setFieldsValue(draft);
        }
    }
  }, [isModalVisible]);

  // Save funds to local storage whenever they change (and are valid)
  useEffect(() => {
    if (funds.length > 0) {
        storageUtils.save('funds', funds);
    }
  }, [funds]);

  const fetchFunds = async () => {
    setLoading(true);
    try {
      const response = await getFundHoldings();
      const data = response.data;
      
      setFunds(data);
      
      // Calculate summary
      const totalValue = data.reduce((acc, curr) => acc + curr.market_value, 0);
      const totalGain = data.reduce((acc, curr) => acc + curr.holding_gain, 0);
      const totalDailyGain = data.reduce((acc, curr) => acc + curr.daily_gain, 0);
      setSummary({ totalValue, totalGain, totalDailyGain });
    } catch (error) {
      message.error('获取基金数据失败');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchFunds();
    // Auto refresh every 30s to match floating window
    const interval = setInterval(fetchFunds, 30000);
    return () => clearInterval(interval);
  }, []);

  const handleAdd = async (values) => {
    try {
      await addFundHolding({
        code: values.code,
        name: values.name,
        cost: values.cost,
        amount: values.amount
      });
      message.success('添加成功');
      setIsModalVisible(false);
      form.resetFields();
      storageUtils.remove('fund_form_draft'); // Clear draft
      fetchFunds();
    } catch (error) {
      message.error('添加失败');
    }
  };

  const handleDelete = async (id) => {
    try {
      await deleteFundHolding(id);
      message.success('删除成功');
      fetchFunds();
    } catch (error) {
      message.error('删除失败');
    }
  };

  const handleClearStorage = () => {
    storageUtils.remove('funds');
    storageUtils.remove('fund_form_draft');
    message.success('本地缓存已清除');
  };

  // Real-time save of form inputs
  const onFormValuesChange = (changedValues, allValues) => {
      storageUtils.save('fund_form_draft', allValues);

      // Auto-fetch fund name when code changes
      if (changedValues.code && changedValues.code.length >= 6) {
          getFundInfo(changedValues.code).then(res => {
              if (res.data && res.data.name) {
                  form.setFieldsValue({ name: res.data.name });
                  // Update draft
                  const currentValues = form.getFieldsValue();
                  storageUtils.save('fund_form_draft', currentValues);
              }
          }).catch(e => console.error("Error fetching fund name", e));
      }
  };

  const columns = [
    { title: '基金代码', dataIndex: 'code', key: 'code' },
    { title: '基金名称', dataIndex: 'name', key: 'name' },
    { title: '持仓份额', dataIndex: 'holding_amount', key: 'holding_amount' },
    { title: '持仓成本', dataIndex: 'cost', key: 'cost', render: val => val.toFixed(4) },
    { title: '最新净值', dataIndex: 'current_nav', key: 'current_nav', render: (val, record) => <span style={{ color: record.estimate_change >= 0 ? 'var(--up-color)' : 'var(--down-color)' }}>{val}</span> },
    { title: '估算涨跌', dataIndex: 'estimate_change', key: 'estimate_change', render: val => <Tag color={val >= 0 ? 'var(--up-color)' : 'var(--down-color)'} style={{ color: '#fff', border: 'none' }}>{val >= 0 ? '+' : ''}{val}%</Tag> },
    { title: '持仓市值', dataIndex: 'market_value', key: 'market_value', render: val => `¥${val}` },
    { title: '当日估值', dataIndex: 'daily_gain', key: 'daily_gain', render: val => <span style={{ color: val >= 0 ? 'var(--up-color)' : 'var(--down-color)', fontWeight: 'bold' }}>{val >= 0 ? '+' : ''}{val}</span> },
    { title: '持有收益', dataIndex: 'holding_gain', key: 'holding_gain', render: val => <span style={{ color: val >= 0 ? 'var(--up-color)' : 'var(--down-color)', fontWeight: 'bold' }}>{val >= 0 ? '+' : ''}{val}</span> },
    { title: '持有收益率', dataIndex: 'holding_yield', key: 'holding_yield', render: val => <span style={{ color: val >= 0 ? 'var(--up-color)' : 'var(--down-color)', fontWeight: 'bold' }}>{val >= 0 ? '+' : ''}{val}%</span> },
    {
      title: '操作',
      key: 'action',
      render: (_, record) => (
        <Popconfirm title="确定删除吗?" onConfirm={() => handleDelete(record.id)}>
          <Button type="text" danger icon={<DeleteOutlined />}>删除</Button>
        </Popconfirm>
      ),
    },
  ];

  const expandedRowRender = (record) => {
    return <ExpandedFundAnalysis record={record} />;
  };

  return (
    <div>
      <Row gutter={16} style={{ marginBottom: 24 }}>
        <Col span={8}>
          <Card className="glass-card" bordered={false}>
            <Statistic 
                title={<span style={{ color: 'var(--text-secondary)' }}>基金总市值</span>}
                value={summary.totalValue} 
                precision={2} 
                prefix={<FundOutlined />} 
                suffix="元"
                valueStyle={{ fontWeight: 'bold', color: 'var(--text-primary)', fontFamily: 'Chakra Petch' }}
            />
          </Card>
        </Col>
        <Col span={8}>
          <Card className="glass-card" bordered={false}>
            <Statistic 
                title={<span style={{ color: 'var(--text-secondary)' }}>总持有收益</span>}
                value={summary.totalGain} 
                precision={2} 
                valueStyle={{ color: summary.totalGain >= 0 ? 'var(--up-color)' : 'var(--down-color)', fontWeight: 'bold', fontFamily: 'Chakra Petch' }}
                prefix={summary.totalGain >= 0 ? '+' : ''}
                suffix="元"
            />
          </Card>
        </Col>
        <Col span={8}>
          <Card className="glass-card" bordered={false}>
            <Statistic 
                title={<span style={{ color: 'var(--text-secondary)' }}>当日估值</span>}
                value={summary.totalDailyGain} 
                precision={2} 
                valueStyle={{ color: summary.totalDailyGain >= 0 ? 'var(--up-color)' : 'var(--down-color)', fontWeight: 'bold', fontFamily: 'Chakra Petch' }}
                prefix={summary.totalDailyGain >= 0 ? '+' : ''}
                suffix="元"
            />
          </Card>
        </Col>
      </Row>

      <div style={{ marginBottom: 16 }}>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => setIsModalVisible(true)}>
          添加基金
        </Button>
        <Button onClick={fetchFunds} style={{ marginLeft: 8 }}>刷新</Button>
        <Popconfirm title="确定要清除本地缓存吗？这不会删除服务器数据。" onConfirm={handleClearStorage}>
            <Button icon={<ClearOutlined />} style={{ marginLeft: 8 }}>清除缓存</Button>
        </Popconfirm>
      </div>

      <Table 
        columns={columns} 
        dataSource={funds} 
        rowKey="id" 
        loading={loading} 
        pagination={false}
        expandable={{
            expandedRowRender,
            expandRowByClick: true
        }}
      />


      <Modal
        title="添加持仓基金"
        open={isModalVisible}
        onOk={() => form.submit()}
        onCancel={() => setIsModalVisible(false)}
      >
        <Form form={form} layout="vertical" onFinish={handleAdd} onValuesChange={onFormValuesChange}>
          <Form.Item name="code" label="基金代码" rules={[{ required: true }]}>
            <Input placeholder="例如: 000001" />
          </Form.Item>
          <Form.Item name="name" label="基金名称" rules={[{ required: true }]}>
            <Input placeholder="例如: 华夏成长混合" />
          </Form.Item>
          <Form.Item name="amount" label="持仓份额" rules={[{ required: true }]}>
            <InputNumber style={{ width: '100%' }} min={0} />
          </Form.Item>
          <Form.Item name="cost" label="持仓成本" rules={[{ required: true }]}>
            <InputNumber style={{ width: '100%' }} min={0} step={0.0001} />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default FundsPage;