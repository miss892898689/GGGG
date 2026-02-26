import React, { useState, useEffect } from 'react';
import { Form, Input, Button, Tabs, Card, Alert, Typography, Row, Col, message, Switch, Space } from 'antd';
import { SaveOutlined, UndoOutlined, WifiOutlined, GlobalOutlined, CloudServerOutlined } from '@ant-design/icons';

const { Title, Text } = Typography;
const { TabPane } = Tabs;

const NetworkSettingsPage = () => {
  const [form] = Form.useForm();
  const [activeTab, setActiveTab] = useState('ipv4');
  const [loading, setLoading] = useState(false);
  const [autoSave, setAutoSave] = useState(true);

  // Load data from localStorage or Backend on mount
  useEffect(() => {
    const loadData = async () => {
      let localData = null;
      const savedData = localStorage.getItem('network_settings');
      
      if (savedData) {
        try {
          localData = JSON.parse(savedData);
        } catch (e) {
          console.error('Failed to parse saved network settings', e);
        }
      }

      try {
        const response = await fetch('/api/settings/network');
        if (response.ok) {
          const backendData = await response.json();
          // If no local draft, use backend data
          if (!localData || Object.keys(localData).length === 0) {
             form.setFieldsValue(backendData);
             if (backendData.activeTab) {
               setActiveTab(backendData.activeTab);
             }
          } else {
             // If local draft exists, use it but maybe notify user
             form.setFieldsValue(localData);
             if (localData.activeTab) {
               setActiveTab(localData.activeTab);
             }
             message.success('已恢复上次未保存的草稿');
          }
        } else {
          // If backend fails, just use local if available
          if (localData) {
             form.setFieldsValue(localData);
             if (localData.activeTab) {
               setActiveTab(localData.activeTab);
             }
             message.success('已恢复上次未保存的草稿 (离线模式)');
          }
        }
      } catch (error) {
        console.error("Failed to fetch settings", error);
        if (localData) {
           form.setFieldsValue(localData);
           if (localData.activeTab) {
             setActiveTab(localData.activeTab);
           }
           message.success('已恢复上次未保存的草稿 (网络错误)');
        }
      }
    };

    loadData();
  }, [form]);

  // Save to localStorage whenever values change (Auto-save)
  const handleValuesChange = (_, allValues) => {
    if (autoSave) {
      const dataToSave = {
        ...allValues,
        activeTab: activeTab
      };
      localStorage.setItem('network_settings', JSON.stringify(dataToSave));
    }
  };

  const handleTabChange = (key) => {
    setActiveTab(key);
    // Update active tab in storage
    const currentValues = form.getFieldsValue();
    localStorage.setItem('network_settings', JSON.stringify({ ...currentValues, activeTab: key }));
  };

  const onFinish = async (values) => {
    setLoading(true);
    try {
      // Save to Backend
      const response = await fetch('/api/settings/network', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          ...values,
          activeTab: activeTab
        }),
      });

      if (response.ok) {
        message.success('网络配置已保存到服务器');
        // Clear local draft as it is now synced
        localStorage.removeItem('network_settings');
        console.log('Submitted values:', values);
      } else {
        message.error('保存失败，请重试');
      }
    } catch (error) {
      console.error('Error saving settings:', error);
      message.error('保存出错: ' + error.message);
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    form.resetFields();
    localStorage.removeItem('network_settings');
    message.info('配置已重置');
  };

  // Neo-Brutalism Styles
  const cardStyle = {
    background: 'var(--neo-card)',
    border: '3px solid var(--neo-border)',
    boxShadow: 'var(--neo-shadow)',
    borderRadius: 'var(--neo-radius)',
    marginBottom: 24
  };

  const headerStyle = {
    background: 'var(--neo-header)',
    padding: '16px 24px',
    borderBottom: '3px solid var(--neo-border)',
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center'
  };

  return (
    <div style={{ padding: 24, maxWidth: 1200, margin: '0 auto' }}>
      <div style={{ marginBottom: 32, display: 'flex', alignItems: 'center' }}>
        <div style={{ 
          background: 'var(--neo-accent-blue)', 
          border: '3px solid var(--neo-border)', 
          width: 48, 
          height: 48, 
          display: 'flex', 
          justifyContent: 'center', 
          alignItems: 'center',
          marginRight: 16,
          boxShadow: '4px 4px 0 var(--neo-border)'
        }}>
          <GlobalOutlined style={{ fontSize: 24, color: '#000' }} />
        </div>
        <div>
          <Title level={2} style={{ margin: 0, textTransform: 'uppercase' }}>网络配置中心</Title>
          <Text>统一管理 IPv4 与 IPv6 网络设置</Text>
        </div>
      </div>

      <div style={cardStyle}>
        <div style={headerStyle}>
          <div style={{ fontWeight: 900, fontSize: 18, display: 'flex', alignItems: 'center' }}>
            <WifiOutlined style={{ marginRight: 8 }} /> 网络参数设置
          </div>
          <Space>
             <span style={{ fontWeight: 600, fontSize: 12 }}>自动保存: </span>
             <Switch 
                checked={autoSave} 
                onChange={setAutoSave} 
                checkedChildren="ON" 
                unCheckedChildren="OFF" 
                style={{ border: '2px solid #000', background: autoSave ? 'var(--neo-success)' : '#ccc' }}
             />
          </Space>
        </div>
        
        <div style={{ padding: 24 }}>
          <Alert
            message="配置持久化已启用"
            description="您的输入会自动保存到本地，刷新页面或切换路由不会丢失数据。"
            type="info"
            showIcon
            style={{ 
              marginBottom: 24, 
              border: '2px solid #000', 
              background: '#E6F7FF',
              boxShadow: '4px 4px 0 rgba(0,0,0,0.1)' 
            }}
          />

          <Form
            form={form}
            layout="vertical"
            onFinish={onFinish}
            onValuesChange={handleValuesChange}
            initialValues={{
              ipv4_mode: 'static',
              ipv6_mode: 'slaac'
            }}
          >
            <Tabs 
              activeKey={activeTab} 
              onChange={handleTabChange}
              type="card"
              className="neo-tabs"
              tabBarStyle={{ marginBottom: 24 }}
            >
              <TabPane 
                tab={
                  <span style={{ display: 'flex', alignItems: 'center', fontWeight: 700 }}>
                    <CloudServerOutlined /> IPv4 配置
                  </span>
                } 
                key="ipv4"
              >
                <Row gutter={24}>
                  <Col span={24} md={12}>
                    <Form.Item name="ipv4_mode" label={<span style={{ fontWeight: 700 }}>连接模式</span>}>
                       <div style={{ display: 'flex', gap: 16 }}>
                          <Button 
                            className="neo-btn" 
                            style={{ 
                                background: form.getFieldValue('ipv4_mode') === 'dhcp' ? 'var(--neo-accent-green)' : '#fff',
                                flex: 1 
                            }}
                            onClick={() => form.setFieldsValue({ ipv4_mode: 'dhcp' })}
                          >
                            DHCP (自动获取)
                          </Button>
                          <Button 
                            className="neo-btn" 
                            style={{ 
                                background: form.getFieldValue('ipv4_mode') === 'static' ? 'var(--neo-accent-green)' : '#fff',
                                flex: 1 
                            }}
                            onClick={() => form.setFieldsValue({ ipv4_mode: 'static' })}
                          >
                            静态 IP
                          </Button>
                       </div>
                       {/* Hidden input for form binding */}
                       <Form.Item name="ipv4_mode" noStyle><Input type="hidden" /></Form.Item>
                    </Form.Item>

                    <Form.Item 
                      name="ipv4_address" 
                      label={<span style={{ fontWeight: 700 }}>IP 地址</span>}
                      rules={[
                        { required: true, message: '请输入 IP 地址' },
                        { pattern: /^((25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$/, message: 'IP 地址格式不正确' }
                      ]}
                    >
                      <Input className="neo-input" placeholder="例如: 192.168.1.100" />
                    </Form.Item>

                    <Form.Item 
                      name="ipv4_netmask" 
                      label={<span style={{ fontWeight: 700 }}>子网掩码</span>}
                      rules={[{ required: true, message: '请输入子网掩码' }]}
                    >
                      <Input className="neo-input" placeholder="例如: 255.255.255.0" />
                    </Form.Item>
                  </Col>
                  <Col span={24} md={12}>
                    <Form.Item 
                      name="ipv4_gateway" 
                      label={<span style={{ fontWeight: 700 }}>默认网关</span>}
                    >
                      <Input className="neo-input" placeholder="例如: 192.168.1.1" />
                    </Form.Item>

                    <Form.Item 
                      name="ipv4_dns1" 
                      label={<span style={{ fontWeight: 700 }}>首选 DNS</span>}
                    >
                      <Input className="neo-input" placeholder="例如: 8.8.8.8" />
                    </Form.Item>

                    <Form.Item 
                      name="ipv4_dns2" 
                      label={<span style={{ fontWeight: 700 }}>备用 DNS</span>}
                    >
                      <Input className="neo-input" placeholder="例如: 114.114.114.114" />
                    </Form.Item>
                  </Col>
                </Row>
              </TabPane>

              <TabPane 
                tab={
                  <span style={{ display: 'flex', alignItems: 'center', fontWeight: 700 }}>
                    <GlobalOutlined /> IPv6 配置
                  </span>
                } 
                key="ipv6"
              >
                <Row gutter={24}>
                  <Col span={24} md={12}>
                     <Form.Item name="ipv6_mode" label={<span style={{ fontWeight: 700 }}>连接模式</span>}>
                       <div style={{ display: 'flex', gap: 16 }}>
                          <Button 
                            className="neo-btn" 
                            style={{ 
                                background: form.getFieldValue('ipv6_mode') === 'slaac' ? 'var(--neo-accent-green)' : '#fff',
                                flex: 1 
                            }}
                            onClick={() => form.setFieldsValue({ ipv6_mode: 'slaac' })}
                          >
                            SLAAC (自动)
                          </Button>
                          <Button 
                            className="neo-btn" 
                            style={{ 
                                background: form.getFieldValue('ipv6_mode') === 'static' ? 'var(--neo-accent-green)' : '#fff',
                                flex: 1 
                            }}
                            onClick={() => form.setFieldsValue({ ipv6_mode: 'static' })}
                          >
                            静态 IPv6
                          </Button>
                       </div>
                       <Form.Item name="ipv6_mode" noStyle><Input type="hidden" /></Form.Item>
                    </Form.Item>

                    <Form.Item 
                      name="ipv6_address" 
                      label={<span style={{ fontWeight: 700 }}>IPv6 地址</span>}
                      rules={[{ message: 'IPv6 地址格式不正确' }]}
                    >
                      <Input className="neo-input" placeholder="例如: 2001:db8::1" />
                    </Form.Item>

                    <Form.Item 
                      name="ipv6_prefix_len" 
                      label={<span style={{ fontWeight: 700 }}>前缀长度</span>}
                    >
                      <Input className="neo-input" type="number" placeholder="例如: 64" />
                    </Form.Item>
                  </Col>
                  <Col span={24} md={12}>
                    <Form.Item 
                      name="ipv6_gateway" 
                      label={<span style={{ fontWeight: 700 }}>IPv6 网关</span>}
                    >
                      <Input className="neo-input" placeholder="例如: fe80::1" />
                    </Form.Item>

                    <Form.Item 
                      name="ipv6_dns1" 
                      label={<span style={{ fontWeight: 700 }}>首选 IPv6 DNS</span>}
                    >
                      <Input className="neo-input" placeholder="例如: 2001:4860:4860::8888" />
                    </Form.Item>
                  </Col>
                </Row>
              </TabPane>
            </Tabs>

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 16, marginTop: 24, borderTop: '2px dashed #000', paddingTop: 24 }}>
              <Button 
                onClick={handleReset} 
                icon={<UndoOutlined />} 
                size="large"
                style={{ 
                    border: '3px solid #000', 
                    fontWeight: 700, 
                    boxShadow: '4px 4px 0 #000' 
                }}
              >
                重置
              </Button>
              <Button 
                type="primary" 
                htmlType="submit" 
                loading={loading} 
                icon={<SaveOutlined />} 
                size="large"
                className="neo-btn"
                style={{ background: 'var(--neo-header)' }}
              >
                保存配置
              </Button>
            </div>
          </Form>
        </div>
      </div>
    </div>
  );
};

export default NetworkSettingsPage;
