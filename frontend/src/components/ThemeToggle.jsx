import React from 'react';
import { Button } from 'antd';
import { BulbOutlined, BulbFilled } from '@ant-design/icons';
import { useTheme } from '../context/ThemeContext';

const ThemeToggle = () => {
  const { theme, toggleTheme } = useTheme();

  return (
    <Button 
      type="text" 
      icon={theme === 'light' ? <BulbOutlined /> : <BulbFilled />} 
      onClick={toggleTheme}
      style={{
        color: 'var(--neo-text)',
        fontSize: '18px',
        border: '2px solid var(--neo-border)',
        background: 'var(--neo-card)',
        boxShadow: 'var(--neo-shadow)',
        marginRight: '16px'
      }}
      className="neo-btn"
    >
      {theme === 'light' ? 'Light' : 'Dark'}
    </Button>
  );
};

export default ThemeToggle;
