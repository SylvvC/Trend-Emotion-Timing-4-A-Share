import React from 'react';
import {
  Navbar,
  NavbarBrand,
  NavbarContent,
  NavbarItem,
  Link,
  Button,
  Dropdown,
  DropdownTrigger,
  DropdownMenu,
  DropdownItem
} from '@nextui-org/react';
import { useNavigate, useLocation } from 'react-router-dom';

export function NavBar() {
  const navigate = useNavigate();
  const location = useLocation();

  const isActive = (path: string) => {
    if (path === '/' && location.pathname === '/') return true;
    if (path !== '/' && location.pathname.startsWith(path)) return true;
    return false;
  };

  const navItems = [
    {
      label: 'Dashboard',
      path: '/',
      icon: '🏠',
      description: '市场概览仪表板'
    },
    {
      label: '信号榜单',
      path: '/leaderboard',
      icon: '📈',
      description: '买卖信号排行榜'
    },
    {
      label: '市场状态',
      path: '/market-status',
      icon: '📊',
      description: '市场数据与波动率'
    }
  ];

  return (
    <Navbar
      className="bg-white/90 backdrop-blur-md border-b border-gray-200/50 shadow-sm"
      maxWidth="full"
      height="4rem"
    >
      {/* 品牌Logo */}
      <NavbarBrand>
        <div
          className="flex items-center gap-3 cursor-pointer hover:opacity-80 transition-opacity"
          onClick={() => navigate('/')}
        >
          <div className="text-2xl animate-pulse">🚀</div>
          <div className="font-bold text-xl bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent">
            TET分析平台
          </div>
        </div>
      </NavbarBrand>

      {/* 桌面端导航菜单 */}
      <NavbarContent className="hidden sm:flex gap-8" justify="center">
        {navItems.map((item) => (
          <NavbarItem key={item.path}>
            <Button
              className={`flex items-center gap-2 px-4 py-2 rounded-xl transition-all duration-200 ${
                isActive(item.path)
                  ? 'bg-gradient-to-r from-blue-500 to-purple-500 text-white shadow-lg scale-105'
                  : 'text-gray-600 hover:text-blue-600 hover:bg-blue-50 hover:scale-105'
              }`}
              variant="light"
              onPress={() => navigate(item.path)}
              startContent={<span className="text-lg">{item.icon}</span>}
            >
              {item.label}
            </Button>
          </NavbarItem>
        ))}
      </NavbarContent>

      {/* 右侧操作区 */}
      <NavbarContent justify="end">
        <NavbarItem className="hidden lg:flex">
          <Button
            color="primary"
            variant="flat"
            size="sm"
            startContent="⚡"
            className="font-medium"
          >
            实时刷新
          </Button>
        </NavbarItem>

        {/* 移动端菜单 */}
        <NavbarItem className="sm:hidden">
          <Dropdown>
            <DropdownTrigger>
              <Button
                variant="light"
                isIconOnly
                className="text-xl"
              >
                ☰
              </Button>
            </DropdownTrigger>
            <DropdownMenu
              aria-label="导航菜单"
              className="w-64"
            >
              {navItems.map((item) => (
                <DropdownItem
                  key={item.path}
                  startContent={<span className="text-lg">{item.icon}</span>}
                  description={item.description}
                  className={`${
                    isActive(item.path)
                      ? 'bg-blue-50 text-blue-700'
                      : 'hover:bg-gray-50'
                  } py-3`}
                  onPress={() => navigate(item.path)}
                >
                  <span className="font-medium">{item.label}</span>
                </DropdownItem>
              ))}
            </DropdownMenu>
          </Dropdown>
        </NavbarItem>
      </NavbarContent>
    </Navbar>
  );
}