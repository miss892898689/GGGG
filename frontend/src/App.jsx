import React, { useState, Suspense } from 'react';
import { Layout, Menu, Breadcrumb, Spin, Button } from 'antd';
import {
  PieChartOutlined,
  LineChartOutlined,
  AlertOutlined,
  BulbOutlined,
  FundOutlined,
  HomeOutlined,
  MenuUnfoldOutlined,
  MenuFoldOutlined
} from '@ant-design/icons';
import { BrowserRouter as Router, Routes, Route, Link, useLocation } from 'react-router-dom';
import HoldingsPage from './pages/HoldingsPage';
import MarketPage from './pages/MarketPage';
import SignalsPage from './pages/SignalsPage';
import NewStocksPage from './pages/NewStocksPage';
// Lazy load heavy pages
const FundsPage = React.lazy(() => import('./pages/FundsPage'));
import FundFloatingWindow from './components/FundFloatingWindow';
import TotalAssetsWidget from './components/TotalAssetsWidget';
import ProfitAlertWidget from './components/ProfitAlertWidget';
import { useDataPersistence } from './hooks/useDataPersistence';
import { ThemeProvider } from './context/ThemeContext';
import ThemeToggle from './components/ThemeToggle';

const { Header, Content, Footer, Sider } = Layout;

function getItem(label, key, icon, to) {
  return {
    key,
    icon,
    label: <Link to={to}>{label}</Link>,
  };
}

const items = [
  getItem('持仓管理', '/', <PieChartOutlined />, '/'),
  getItem('实时行情', '/market', <LineChartOutlined />, '/market'),
  getItem('交易信号', '/signals', <AlertOutlined />, '/signals'),
  getItem('新股推荐', '/new-stocks', <BulbOutlined />, '/new-stocks'),
  getItem('基金实盘', '/funds', <FundOutlined />, '/funds'),
];

const AppContent = () => {
  const [collapsed, setCollapsed] = useState(false);
  const location = useLocation();
  useDataPersistence(); // Initialize global data restoration

  // Helper to find key from path
  const getSelectedKey = () => {
    const path = location.pathname;
    const item = items.find(i => i.label.props.to === path);
    return item ? [item.key] : ['/'];
  };

  const getPageTitle = () => {
    const item = items.find(i => i.label.props.to === location.pathname);
    return item ? item.label.props.children : '仪表盘';
  };

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider 
        collapsible 
        collapsed={collapsed} 
        onCollapse={(value) => setCollapsed(value)}
        width={250}
        trigger={null}
        className="neo-sider"
        style={{
          overflow: 'auto',
          height: '100vh',
          position: 'fixed',
          left: 0,
          top: 0,
          bottom: 0,
          zIndex: 100
        }}
      >
        <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
          <div style={{ 
            height: 64, 
            margin: '24px 16px', 
            background: 'var(--neo-header)', 
            border: '3px solid var(--neo-border)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            fontWeight: 900,
            fontSize: collapsed ? 16 : 24,
            boxShadow: 'var(--neo-shadow)',
            flexShrink: 0,
            color: '#000', // Always black on yellow
            fontFamily: '"Chakra Petch", sans-serif',
            letterSpacing: '1px',
            transition: 'all 0.3s ease'
          }}>
            {collapsed ? 'GP' : 'STOCK TOOL'}
          </div>
          <div style={{ flex: 1 }}>
            <Menu 
              mode="inline"
              defaultSelectedKeys={['/']} 
              selectedKeys={getSelectedKey()} 
              items={items}
              style={{ borderRight: 0 }}
            />
          </div>
          {/* Total Assets Widget in Sider */}
          {!collapsed && (
            <div style={{ padding: '0 16px 24px' }}>
              <ProfitAlertWidget />
              <TotalAssetsWidget />
            </div>
          )}
        </div>
      </Sider>
      <Layout className="site-layout" style={{ marginLeft: collapsed ? 80 : 250, transition: 'all 0.2s' }}>
        <Header className="site-layout-background" style={{ padding: '0 24px', background: 'transparent', height: 80, display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <div style={{ display: 'flex', alignItems: 'center' }}>
            {React.createElement(collapsed ? MenuUnfoldOutlined : MenuFoldOutlined, {
              className: 'trigger',
              onClick: () => setCollapsed(!collapsed),
              style: { fontSize: '24px', cursor: 'pointer', marginRight: 24, color: 'var(--neo-text)' }
            })}
            <h1 style={{ margin: 0, fontSize: '28px' }}>{getPageTitle()}</h1>
          </div>
          <div style={{ display: 'flex', alignItems: 'center' }}>
            <ThemeToggle />
          </div>
        </Header>
        <Content style={{ margin: '0 16px', overflow: 'initial' }}>
          <div className="site-layout-background" style={{ padding: 24, minHeight: 360 }}>
            <Suspense fallback={
              <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%', minHeight: 400 }}>
                <Spin size="large" tip="Loading Module..." />
              </div>
            }>
              <Routes>
                <Route path="/" element={<HoldingsPage />} />
                <Route path="/market" element={<MarketPage />} />
                <Route path="/signals" element={<SignalsPage />} />
                <Route path="/new-stocks" element={<NewStocksPage />} />
                <Route path="/funds" element={<FundsPage />} />
              </Routes>
            </Suspense>
          </div>
        </Content>
        <Footer style={{ textAlign: 'center', background: 'transparent', color: 'var(--neo-text)', opacity: 0.6 }}>
          Stock Trading Tool ©{new Date().getFullYear()} Created with Neo-Brutalism Design
        </Footer>
      </Layout>
      <FundFloatingWindow />
    </Layout>
  );
};

const App = () => {
  return (
    <ThemeProvider>
      <Router>
        <AppContent />
      </Router>
    </ThemeProvider>
  );
};

export default App;
