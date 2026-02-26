import React, { useState, useEffect } from 'react';
import { Card, Row, Col, Statistic, List, Tag, Spin, Typography, Alert, Button } from 'antd';
import { PieChart, Pie, Cell, Tooltip, Legend, ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid } from 'recharts';
import { PrinterOutlined } from '@ant-design/icons';
import { getSectorAnalysis } from '../services/api';

const { Title, Text } = Typography;

const COLORS = ['#6C5DD3', '#00C49F', '#FFBB28', '#FF8042', '#8884d8', '#82ca9d', '#ffc658'];

const SectorAnalysisPage = () => {
  const [loading, setLoading] = useState(true);
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    setLoading(true);
    try {
      const response = await getSectorAnalysis();
      setData(response.data);
    } catch (err) {
      console.error("Failed to fetch sector analysis:", err);
      setError("无法加载板块分析数据，请稍后重试。");
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '400px' }}>
        <Spin size="large" tip="正在分析持仓板块..." />
      </div>
    );
  }

  if (error) {
    return <Alert message="错误" description={error} type="error" showIcon />;
  }

  if (!data) return null;

  // Prepare data for charts
  const sectorData = Object.entries(data.sector_allocation).map(([name, value]) => ({
    name,
    value
  }));

  // Neo-Brutalism Card Style
  const cardStyle = {
    border: '3px solid #000',
    boxShadow: '8px 8px 0 #000',
    borderRadius: '12px',
    marginBottom: '24px',
    overflow: 'hidden'
  };

  const headerStyle = {
    background: '#FFF500', // Yellow
    borderBottom: '3px solid #000',
    padding: '12px 24px',
    fontWeight: '900',
    fontSize: '18px'
  };

  return (
    <div style={{ padding: '24px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '32px' }}>
        <Title level={2} style={{ margin: 0, borderBottom: '4px solid #000', paddingRight: '40px' }}>
          持仓板块分析
        </Title>
        <Button 
          icon={<PrinterOutlined />} 
          onClick={() => window.print()} 
          style={{ border: '2px solid #000', fontWeight: 'bold', boxShadow: '4px 4px 0 #000' }}
          size="large"
        >
          导出分析报告
        </Button>
      </div>

      <Row gutter={[24, 24]}>
        {/* Sector Allocation Chart */}
        <Col span={24} md={12}>
          <div style={cardStyle}>
            <div style={headerStyle}>当前持仓分布</div>
            <div style={{ padding: '24px', height: '400px', background: '#fff' }}>
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={sectorData}
                    cx="50%"
                    cy="50%"
                    labelLine={false}
                    label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                    outerRadius={120}
                    fill="#8884d8"
                    dataKey="value"
                  >
                    {sectorData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} stroke="#000" strokeWidth={2} />
                    ))}
                  </Pie>
                  <Tooltip 
                    contentStyle={{ border: '2px solid #000', borderRadius: '8px', boxShadow: '4px 4px 0 #000' }}
                    itemStyle={{ fontWeight: 'bold' }}
                  />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>
        </Col>

        {/* Hot Sectors Recommendations */}
        <Col span={24} md={12}>
          <div style={cardStyle}>
            <div style={{ ...headerStyle, background: '#FFB6C1' }}>热门板块推荐</div>
            <div style={{ padding: '24px', background: '#fff', height: '400px', overflowY: 'auto' }}>
              <List
                itemLayout="horizontal"
                dataSource={data.hot_sectors}
                renderItem={item => (
                  <List.Item style={{ 
                    border: '2px solid #000', 
                    marginBottom: '12px', 
                    padding: '12px', 
                    borderRadius: '8px',
                    boxShadow: '4px 4px 0 #ddd'
                  }}>
                    <List.Item.Meta
                      title={
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                          <span style={{ fontSize: '16px', fontWeight: 'bold' }}>{item.name}</span>
                          <Tag color="var(--up-color)" style={{ border: '1px solid #000', fontWeight: 'bold' }}>
                            热度: {item.score}/10
                          </Tag>
                        </div>
                      }
                      description={
                        <div>
                          <div style={{ marginTop: '8px', color: '#000' }}>{item.reason}</div>
                          <div style={{ marginTop: '8px', display: 'flex', gap: '8px' }}>
                            <Tag color={item.risk === 'High' ? 'red' : item.risk === 'Medium' ? 'orange' : 'green'}>
                              风险: {item.risk}
                            </Tag>
                            <Tag color="#6C5DD3">建议关注</Tag>
                          </div>
                        </div>
                      }
                    />
                  </List.Item>
                )}
              />
            </div>
          </div>
        </Col>
      </Row>

      <Row gutter={[24, 24]}>
        <Col span={24}>
          <div style={{ ...cardStyle, background: '#9EF01A' }}>
            <div style={{ padding: '24px', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <div>
                <Title level={4} style={{ margin: 0 }}>投资建议</Title>
                <Text style={{ fontSize: '16px' }}>
                  当前持仓过于集中在 <strong>{sectorData.sort((a,b) => b.value - a.value)[0]?.name}</strong> 板块。
                  建议适当分散投资，关注 <strong>{data.hot_sectors[0]?.name}</strong> 等低估值高增长板块。
                </Text>
              </div>
              <Statistic title="建议调仓比例" value={15} suffix="%" valueStyle={{ fontWeight: 'bold', fontSize: '32px' }} />
            </div>
          </div>
        </Col>
      </Row>
    </div>
  );
};

export default SectorAnalysisPage;
