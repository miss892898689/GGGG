import React, { useState, useEffect } from 'react';
import { 
  Button, Modal, Form, Input, InputNumber, Popconfirm, message, 
  Row, Col, Drawer, List, Checkbox, Dropdown, Menu, Tooltip, Tag, Empty
} from 'antd';
import { 
  PlusOutlined, DeleteOutlined, EditOutlined, 
  MoreOutlined, RiseOutlined, FallOutlined, 
  BarChartOutlined, ReloadOutlined 
} from '@ant-design/icons';
import { 
  PieChart, Pie, Cell, Tooltip as RechartsTooltip, 
  AreaChart, Area, XAxis, YAxis, CartesianGrid, ResponsiveContainer 
} from 'recharts';
import { getHoldings, addHolding, deleteHolding, updateHolding, getRealtimeData } from '../services/api';
import { storageUtils } from '../utils/storageUtils';

// --- Sub-components for Modern UI ---

const StatCard = ({ title, value, prefix, suffix, trend, color, subValue }) => (
  <div className="glass-card" style={{ height: '100%', display: 'flex', flexDirection: 'column', justifyContent: 'center' }}>
    <div style={{ color: 'var(--text-secondary)', fontSize: 12, textTransform: 'uppercase', letterSpacing: 1, marginBottom: 8 }}>
      {title}
    </div>
    <div style={{ fontSize: 32, fontWeight: 700, color: color || 'var(--text-primary)', fontFamily: 'Chakra Petch' }}>
      {prefix}<span style={{ letterSpacing: -1 }}>{value}</span>{suffix}
    </div>
    {subValue && (
       <div style={{ marginTop: 8, display: 'flex', alignItems: 'center', gap: 4, fontSize: 13, fontWeight: 600 }}>
          {trend === 'up' ? <RiseOutlined style={{ color: 'var(--up-color)' }} /> : <FallOutlined style={{ color: 'var(--down-color)' }} />}
          <span style={{ color: trend === 'up' ? 'var(--up-color)' : 'var(--down-color)' }}>{subValue}</span>
       </div>
    )}
  </div>
);

const HoldingCard = ({ holding, marketData, onEdit, onDelete, onSelect, isSelected, onClick }) => {
  const currentPrice = marketData?.price || holding.cost_price;
  const marketValue = currentPrice * holding.quantity;
  const profit = (currentPrice - holding.cost_price) * holding.quantity;
  const profitPercent = ((currentPrice - holding.cost_price) / holding.cost_price) * 100;
  
  let statusColor = '#8A8A8A'; // Neutral
  let badgeBackground = '#8A8A8A';
  let badgeShadow = 'none';
  let prefix = '';

  if (profit > 0) {
    statusColor = 'var(--up-color)';
    badgeBackground = 'var(--gradient-gain-positive)';
    badgeShadow = 'var(--shadow-up)';
    prefix = '+';
  } else if (profit < 0) {
    statusColor = 'var(--down-color)';
    badgeBackground = 'var(--gradient-gain-negative)';
    badgeShadow = 'var(--shadow-down)';
  }

  return (
    <div 
      className={`glass-card ${isSelected ? 'selected' : ''}`}
      style={{ 
        padding: 20, 
        position: 'relative', 
        cursor: 'pointer',
        border: isSelected ? '2px solid var(--primary-color)' : '1px solid var(--glass-border)',
        transition: 'all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1)'
      }}
      onClick={onClick}
    >
      {/* Selection Checkbox */}
      <div style={{ position: 'absolute', top: 16, left: 16, zIndex: 2 }} onClick={e => e.stopPropagation()}>
        <Checkbox checked={isSelected} onChange={e => onSelect(holding.id, e.target.checked)} />
      </div>

      {/* Header */}
      <div style={{ paddingLeft: 28, display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 16 }}>
        <div>
          <div style={{ fontSize: 18, fontWeight: 700, color: 'var(--text-primary)' }}>{holding.stock_name}</div>
          <div style={{ fontSize: 12, color: 'var(--text-tertiary)', fontFamily: 'Chakra Petch' }}>{holding.stock_code}</div>
        </div>
        <div style={{ 
            background: badgeBackground,
            color: '#fff',
            padding: '2px 8px',
            borderRadius: '8px',
            fontWeight: 700,
            fontSize: '12px',
            boxShadow: badgeShadow
        }}>
          {prefix}{profitPercent.toFixed(2)}%
        </div>
      </div>

      {/* Metrics Grid */}
      <Row gutter={[12, 12]}>
        <Col span={12}>
          <div style={{ fontSize: 11, color: 'var(--text-secondary)' }}>市值</div>
          <div style={{ fontSize: 16, fontWeight: 600, fontFamily: 'Chakra Petch', color: 'var(--text-primary)' }}>¥{marketValue.toLocaleString()}</div>
        </Col>
        <Col span={12}>
          <div style={{ fontSize: 11, color: 'var(--text-secondary)' }}>盈亏</div>
          <div style={{ fontSize: 16, fontWeight: 600, fontFamily: 'Chakra Petch', color: statusColor }}>
            {prefix}{profit.toLocaleString()}
          </div>
        </Col>
        <Col span={12}>
          <div style={{ fontSize: 11, color: 'var(--text-secondary)' }}>持仓</div>
          <div style={{ fontSize: 14, fontWeight: 600, color: 'var(--text-primary)' }}>{holding.quantity}</div>
        </Col>
        <Col span={12}>
          <div style={{ fontSize: 11, color: 'var(--text-secondary)' }}>现价</div>
          <div style={{ fontSize: 14, fontWeight: 600, color: 'var(--text-primary)' }}>¥{currentPrice}</div>
        </Col>
      </Row>

      {/* Actions (Hover reveal could be implemented via CSS, but keeping it visible for usability) */}
      <div style={{ marginTop: 16, display: 'flex', justifyContent: 'flex-end', gap: 8 }} onClick={e => e.stopPropagation()}>
         <Button 
            type="text" 
            icon={<EditOutlined />} 
            size="small" 
            onClick={() => onEdit(holding)}
            style={{ color: 'var(--info-color)' }}
         />
         <Popconfirm title="确认删除?" onConfirm={() => onDelete(holding.id)}>
            <Button 
                type="text" 
                danger 
                icon={<DeleteOutlined />} 
                size="small" 
            />
         </Popconfirm>
      </div>
    </div>
  );
};

const DailyGainCalendar = ({ dailyGain }) => {
  const [data, setData] = useState([]);

  useEffect(() => {
    // Load from local storage (Persistent Real Data)
    const updateDailyRecord = () => {
        // Use China Standard Time (UTC+8) to ensure consistency regardless of user's local timezone
        const now = new Date();
        const formatter = new Intl.DateTimeFormat('en-US', {
            timeZone: 'Asia/Shanghai',
            month: 'numeric',
            day: 'numeric',
            hour: 'numeric',
            minute: 'numeric',
            hour12: false
        });
        
        // Robust parsing using formatToParts
        const parts = formatter.formatToParts(now);
        const getPart = (type) => parts.find(p => p.type === type)?.value;
        
        const month = getPart('month');
        const day = getPart('day');
        const hourStr = getPart('hour');
        const minuteStr = getPart('minute');
        
        const dateStr = `${month}-${day}`;
        const hours = parseInt(hourStr, 10);
        const minutes = parseInt(minuteStr, 10);
        
        const timeValue = hours * 60 + minutes;
        const openTime = 9 * 60 + 30; // 09:30

        // Cleanup old keys to ensure fresh start as requested
        storageUtils.remove('daily_gain_history');
        storageUtils.remove('daily_gain_record_v2'); 

        // Use new key v3 to start fresh from today
        let localData = storageUtils.load('daily_gain_record_v3', []);

        // 1. Find today's entry
        const todayIndex = localData.findIndex(d => d.date === dateStr);
        
        // 2. Determine value
        // "0:00 to open is 0, after open follows daily total profit/loss"
        let currentValue = dailyGain;
        if (timeValue < openTime) {
            currentValue = 0;
        }

        const newEntry = {
            date: dateStr,
            gain: currentValue,
            isToday: true
        };

        if (todayIndex !== -1) {
            // Update today
            localData[todayIndex] = newEntry;
        } else {
            // New day (0:00 cutoff implicit by date change)
            // Mark previous days as not today
            localData.forEach(d => d.isToday = false);
            localData.push(newEntry);
        }

        // Keep only last 7 days
        if (localData.length > 7) {
            localData = localData.slice(localData.length - 7);
        }

        storageUtils.save('daily_gain_record_v3', localData);
        setData([...localData]);
    };
    
    updateDailyRecord();
  }, [dailyGain]); // Update when dailyGain changes

  return (
    <div className="glass-card" style={{ padding: '20px', marginBottom: 32 }}>
      <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div style={{ fontSize: 16, fontWeight: 700, display: 'flex', alignItems: 'center', gap: 8 }}>
          <RiseOutlined style={{ color: 'var(--primary-color)' }} />
          <span>近7日收益</span>
        </div>
      </div>
      
      {data.length === 0 ? (
        <Empty description="暂无记录" image={Empty.PRESENTED_IMAGE_SIMPLE} />
      ) : (
        <List
            grid={{ gutter: 12, xs: 3, sm: 4, md: 5, lg: 7, xl: 7, xxl: 7 }}
            dataSource={data}
            renderItem={item => {
              let color = '#8A8A8A';
              let bgColor = 'rgba(138, 138, 138, 0.05)';
              let prefix = '';
              
              if (item.gain > 0) {
                 color = 'var(--up-color)';
                 bgColor = 'rgba(255, 95, 95, 0.05)';
                 prefix = '+';
              } else if (item.gain < 0) {
                 color = 'var(--down-color)';
                 bgColor = 'rgba(69, 178, 107, 0.05)';
              }

              return (
                <List.Item style={{ marginBottom: 0 }}>
                  <div style={{ 
                    background: item.isToday ? 'var(--glass-bg-hover)' : bgColor, 
                    border: item.isToday ? '1px solid var(--primary-color)' : '1px solid transparent', 
                    borderRadius: 12, 
                    padding: '8px',
                    height: 60,
                    display: 'flex',
                    flexDirection: 'column',
                    justifyContent: 'center',
                    alignItems: 'center',
                    transition: 'all 0.3s',
                    boxShadow: item.isToday ? '0 0 0 2px rgba(108, 93, 211, 0.1)' : 'none'
                  }}>
                    <div style={{ fontSize: 11, color: 'var(--text-secondary)', marginBottom: 2 }}>
                        {item.date} {item.isToday && <span style={{color: 'var(--primary-color)', fontWeight: 'bold'}}>•</span>}
                    </div>
                    <div style={{ 
                      fontSize: 14, 
                      fontWeight: 700, 
                      color: color, 
                      fontFamily: 'Chakra Petch'
                    }}>
                      {prefix}{item.gain.toFixed(2)}
                    </div>
                  </div>
                </List.Item>
              );
            }}
        />
      )}
    </div>
  );
};

const HoldingsPage = () => {
  const [holdings, setHoldings] = useState([]);
  const [loading, setLoading] = useState(false);
  const [marketData, setMarketData] = useState({});
  const [selectedIds, setSelectedIds] = useState([]);
  
  // Modal & Drawer State
  const [isModalVisible, setIsModalVisible] = useState(false);
  const [editingHolding, setEditingHolding] = useState(null);
  const [drawerVisible, setDrawerVisible] = useState(false);
  const [currentDetail, setCurrentDetail] = useState(null);

  const [form] = Form.useForm();

  // --- Data Fetching ---
  const fetchHoldings = async () => {
    setLoading(true);
    try {
      const res = await getHoldings();
      setHoldings(res.data);
      if (res.data.length > 0) {
        const codes = res.data.map(h => h.stock_code);
        const marketRes = await getRealtimeData(codes);
        const marketMap = {};
        marketRes.data.forEach(item => {
          marketMap[item.code] = item;
        });
        setMarketData(marketMap);
      }
    } catch (error) {
      console.error("Error fetching holdings", error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchHoldings();
    const interval = setInterval(fetchHoldings, 10000);
    return () => clearInterval(interval);
  }, []);

  // --- Actions ---
  const handleSave = async (values) => {
    try {
      if (editingHolding) {
        await updateHolding(editingHolding.id, values);
        message.success('更新成功');
      } else {
        await addHolding(values);
        message.success('添加成功');
      }
      setIsModalVisible(false);
      setEditingHolding(null);
      form.resetFields();
      fetchHoldings();
    } catch {
      message.error('操作失败');
    }
  };

  const handleDelete = async (id) => {
    try {
      await deleteHolding(id);
      message.success('删除成功');
      fetchHoldings();
      if (currentDetail?.id === id) setDrawerVisible(false);
    } catch {
      message.error('删除失败');
    }
  };

  const handleBatchDelete = async () => {
      if (selectedIds.length === 0) return;
      try {
          await Promise.all(selectedIds.map(id => deleteHolding(id)));
          message.success(`成功删除 ${selectedIds.length} 项`);
          setSelectedIds([]);
          fetchHoldings();
      } catch (e) {
          message.error('批量删除失败');
      }
  };

  const handleSelect = (id, checked) => {
      if (checked) {
          setSelectedIds([...selectedIds, id]);
      } else {
          setSelectedIds(selectedIds.filter(i => i !== id));
      }
  };

  const openDetail = (holding) => {
      setCurrentDetail(holding);
      setDrawerVisible(true);
  };

  // --- Calculations ---
  const calculateMarketValue = (holding) => {
    const price = marketData[holding.stock_code]?.price || holding.cost_price;
    return price * holding.quantity;
  };
  
  const totalMarketValue = holdings.reduce((sum, h) => sum + calculateMarketValue(h), 0);
  const totalCost = holdings.reduce((sum, h) => sum + (h.cost_price * h.quantity), 0);
  const totalProfit = totalMarketValue - totalCost;
  const totalProfitPercent = totalCost > 0 ? (totalProfit / totalCost) * 100 : 0;

  // Calculate Daily Gain (Current Price - Prev Close) * Quantity
  const calculateDailyGain = (holding) => {
    const data = marketData[holding.stock_code];
    if (!data) return 0;
    
    const price = data.price || 0;
    const prevClose = data.prev_close || 0;
    
    if (price === 0 || prevClose === 0) return 0;
    
    // Direct calculation is more accurate than reverse engineering from percentage
    const changeAmount = price - prevClose;
    return changeAmount * holding.quantity;
  };
  const totalDailyGain = holdings.reduce((sum, h) => sum + calculateDailyGain(h), 0);

  // Chart Data
  const pieData = holdings.map(h => ({
      name: h.stock_name,
      value: calculateMarketValue(h)
  })).sort((a, b) => b.value - a.value);

  const COLORS = ['#6C5DD3', '#FF754C', '#FFD166', '#45B26B', '#8F85E3', '#B2B3BD']; // Replaced #2D9CDB with #8F85E3

  // Mock Trend Data for Drawer (Since we lack historical API)
  const generateMockTrend = () => {
      const data = [];
      let base = 100;
      for (let i = 0; i < 30; i++) {
          base = base * (1 + (Math.random() - 0.45) * 0.1);
          data.push({ day: `Day ${i+1}`, value: base.toFixed(2) });
      }
      return data;
  };

  return (
    <div style={{ paddingBottom: 80 }}>
      {/* 1. Dashboard Section */}
      <Row gutter={[24, 24]} style={{ marginBottom: 32 }}>
        <Col xs={24} md={8}>
          <StatCard 
            title="总持仓市值" 
            value={totalMarketValue.toLocaleString(undefined, { maximumFractionDigits: 0 })} 
            prefix="¥" 
            color="#6C5DD3"
            subValue={`持仓 ${holdings.length} 只`}
            trend="up"
          />
        </Col>
        <Col xs={24} md={8}>
          <StatCard 
            title="总盈亏" 
            value={Math.abs(totalProfit).toLocaleString(undefined, { maximumFractionDigits: 0 })} 
            prefix={totalProfit >= 0 ? "+¥" : "-¥"}
            color={totalProfit >= 0 ? "var(--up-color)" : "var(--down-color)"}
            subValue={`${totalProfitPercent.toFixed(2)}%`}
            trend={totalProfit >= 0 ? "up" : "down"}
          />
        </Col>
        <Col xs={24} md={8}>
           <div className="glass-card" style={{ height: '100%', padding: 0, overflow: 'hidden', display: 'flex', alignItems: 'center' }}>
               <ResponsiveContainer width="100%" height={160}>
                   <PieChart>
                       <Pie
                           data={pieData}
                           cx="50%"
                           cy="50%"
                           innerRadius={40}
                           outerRadius={60}
                           paddingAngle={5}
                           dataKey="value"
                       >
                           {pieData.map((entry, index) => (
                               <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                           ))}
                       </Pie>
                       <RechartsTooltip 
                           contentStyle={{ 
                               backgroundColor: 'var(--glass-bg)', 
                               border: 'var(--glass-border)', 
                               backdropFilter: 'blur(12px)',
                               borderRadius: 8,
                               boxShadow: 'var(--shadow-md)'
                           }}
                           itemStyle={{ color: 'var(--text-primary)' }}
                           labelStyle={{ color: 'var(--text-secondary)' }}
                       />
                   </PieChart>
               </ResponsiveContainer>
               <div style={{ paddingRight: 24, minWidth: 100 }}>
                   <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>最大持仓</div>
                   <div style={{ fontWeight: 700 }}>{pieData[0]?.name || '-'}</div>
               </div>
           </div>
        </Col>
      </Row>

      {/* 2. Daily Gain Calendar */}
      <DailyGainCalendar dailyGain={totalDailyGain} />

      {/* 3. Toolbar */}
      <div style={{ marginBottom: 24, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div style={{ fontSize: 20, fontWeight: 700 }}>持仓列表</div>
        <div style={{ display: 'flex', gap: 12 }}>
            {selectedIds.length > 0 && (
                <Button danger type="primary" onClick={handleBatchDelete} icon={<DeleteOutlined />}>
                    删除 ({selectedIds.length})
                </Button>
            )}
            <Button 
                type="primary" 
                icon={<PlusOutlined />} 
                onClick={() => { setEditingHolding(null); setIsModalVisible(true); }}
                className="neo-btn"
                style={{ boxShadow: 'var(--shadow-md)' }}
            >
                添加持仓
            </Button>
            <Button icon={<ReloadOutlined />} onClick={fetchHoldings} />
        </div>
      </div>

      {/* 3. Grid List */}
      <List
        grid={{ gutter: 24, xs: 1, sm: 2, md: 3, lg: 4, xl: 4 }}
        dataSource={holdings}
        renderItem={item => (
          <List.Item>
            <HoldingCard 
                holding={item} 
                marketData={marketData[item.stock_code]}
                onEdit={(h) => { setEditingHolding(h); setIsModalVisible(true); }}
                onDelete={handleDelete}
                onSelect={handleSelect}
                isSelected={selectedIds.includes(item.id)}
                onClick={() => openDetail(item)}
            />
          </List.Item>
        )}
      />

      {holdings.length === 0 && !loading && (
          <Empty description="暂无持仓数据" style={{ marginTop: 48 }} />
      )}

      {/* 4. Edit Modal */}
      <Modal
        title={editingHolding ? "编辑持仓" : "添加新持仓"}
        open={isModalVisible}
        onOk={form.submit}
        onCancel={() => setIsModalVisible(false)}
        footer={null} // Custom footer if needed, or default
        maskClosable={false}
      >
        <Form form={form} layout="vertical" onFinish={handleSave} initialValues={editingHolding}>
          <Row gutter={16}>
              <Col span={12}>
                <Form.Item name="stock_code" label="股票代码" rules={[{ required: true }]}>
                    <Input placeholder="600519" />
                </Form.Item>
              </Col>
              <Col span={12}>
                <Form.Item name="stock_name" label="股票名称" rules={[{ required: true }]}>
                    <Input placeholder="贵州茅台" />
                </Form.Item>
              </Col>
          </Row>
          <Row gutter={16}>
              <Col span={12}>
                <Form.Item name="quantity" label="持仓数量" rules={[{ required: true }]}>
                    <InputNumber style={{ width: '100%' }} min={1} />
                </Form.Item>
              </Col>
              <Col span={12}>
                <Form.Item name="cost_price" label="成本均价" rules={[{ required: true }]}>
                    <InputNumber style={{ width: '100%' }} min={0} step={0.01} prefix="¥" />
                </Form.Item>
              </Col>
          </Row>
          <Row gutter={16}>
              <Col span={12}>
                <Form.Item name="target_profit_price" label="止盈目标">
                    <InputNumber style={{ width: '100%' }} min={0} step={0.01} prefix="¥" />
                </Form.Item>
              </Col>
              <Col span={12}>
                 <Form.Item name="stop_loss_price" label="止损警戒">
                    <InputNumber style={{ width: '100%' }} min={0} step={0.01} prefix="¥" />
                </Form.Item>
              </Col>
          </Row>
          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 12, marginTop: 16 }}>
              <Button onClick={() => setIsModalVisible(false)}>取消</Button>
              <Button type="primary" htmlType="submit" className="neo-btn">保存</Button>
          </div>
        </Form>
      </Modal>

      {/* 5. Detail Drawer */}
      <Drawer
        title={
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                <span style={{ fontSize: 20, fontWeight: 700 }}>{currentDetail?.stock_name}</span>
                <Tag>{currentDetail?.stock_code}</Tag>
            </div>
        }
        placement="right"
        width={500}
        onClose={() => setDrawerVisible(false)}
        open={drawerVisible}
        bodyStyle={{ background: 'var(--bg-body)' }}
      >
        {currentDetail && (
            <div>
                {/* Drawer Header Stats */}
                <div className="glass-card" style={{ background: 'linear-gradient(135deg, #6C5DD3 0%, #8F85E3 100%)', color: 'white', border: 'none' }}>
                    <div style={{ opacity: 0.8 }}>当前市值</div>
                    <div style={{ fontSize: 32, fontWeight: 700, fontFamily: 'Chakra Petch' }}>
                        ¥{calculateMarketValue(currentDetail).toLocaleString()}
                    </div>
                    <div style={{ marginTop: 8, display: 'flex', gap: 16 }}>
                        <div>
                            <div style={{ fontSize: 12, opacity: 0.7 }}>成本</div>
                            <div style={{ fontWeight: 600 }}>¥{(currentDetail.cost_price * currentDetail.quantity).toLocaleString()}</div>
                        </div>
                        <div>
                            <div style={{ fontSize: 12, opacity: 0.7 }}>盈亏</div>
                            <div style={{ fontWeight: 600 }}>
                                {calculateMarketValue(currentDetail) - (currentDetail.cost_price * currentDetail.quantity) > 0 ? '+' : ''}
                                {(calculateMarketValue(currentDetail) - (currentDetail.cost_price * currentDetail.quantity)).toLocaleString()}
                            </div>
                        </div>
                    </div>
                </div>

                {/* Trend Chart */}
                <div className="glass-card">
                    <div style={{ marginBottom: 16, fontWeight: 600, display: 'flex', alignItems: 'center', gap: 8 }}>
                        <BarChartOutlined /> 价格趋势 (模拟)
                    </div>
                    <div style={{ height: 200, width: '100%' }}>
                        <ResponsiveContainer>
                            <AreaChart data={generateMockTrend()}>
                                <defs>
                                    <linearGradient id="colorValue" x1="0" y1="0" x2="0" y2="1">
                                    <stop offset="5%" stopColor="#6C5DD3" stopOpacity={0.3}/>
                                    <stop offset="95%" stopColor="#6C5DD3" stopOpacity={0}/>
                                    </linearGradient>
                                </defs>
                                <XAxis dataKey="day" hide />
                                <YAxis hide domain={['auto', 'auto']} />
                                <RechartsTooltip />
                                <Area type="monotone" dataKey="value" stroke="#6C5DD3" fillOpacity={1} fill="url(#colorValue)" />
                            </AreaChart>
                        </ResponsiveContainer>
                    </div>
                </div>

                {/* Risk & Advice */}
                <div className="glass-card" style={{ borderLeft: '4px solid #FFD166' }}>
                    <div style={{ fontWeight: 600, marginBottom: 8 }}>持仓诊断</div>
                    <div style={{ fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.6 }}>
                        当前持仓占比合理。建议关注短期波动，若跌破止损价 ¥{currentDetail.stop_loss_price || '-'} 应考虑减仓。
                        止盈目标位 ¥{currentDetail.target_profit_price || '-'}。
                    </div>
                </div>
            </div>
        )}
      </Drawer>
    </div>
  );
};

export default HoldingsPage;
