import React from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import {
  Card,
  CardBody,
  Button
} from '@nextui-org/react';

export function NavBar() {
  const navigate = useNavigate();
  const location = useLocation();

  const navItems = [
    { path: '/', label: '首页', icon: '🏠' },
    { path: '/leaderboard', label: '信号榜单', icon: '📊' },
    { path: '/market-status', label: '市场状况', icon: '📈' },
  ];

  const handleNavigation = (path: string) => {
    navigate(path);
  };

  return (
    <Card className="tet-card">
      <CardBody>
        <div className="flex flex-wrap items-center justify-center gap-4 text-center">
          {navItems.map((item) => (
            <Button
              key={item.path}
              color={location.pathname === item.path ? 'primary' : 'default'}
              variant={location.pathname === item.path ? 'solid' : 'bordered'}
              size="sm"
              onPress={() => handleNavigation(item.path)}
              startContent={item.icon}
              className="font-medium"
            >
              {item.label}
            </Button>
          ))}
        </div>
      </CardBody>
    </Card>
  );
}