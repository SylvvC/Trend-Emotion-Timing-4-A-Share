import { useEffect } from 'react';
import {
  Navbar,
  NavbarBrand,
  NavbarContent,
  NavbarItem,
  Button,
  Dropdown,
  DropdownTrigger,
  DropdownMenu,
  DropdownItem,
} from '@nextui-org/react';
import { useNavigate, useLocation } from 'react-router-dom';
import Icon from '../UI/Icon';

declare const anime: any;

type NavIcon = { library: 'material' | 'fa'; name: string };

export function NavBar() {
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    if (typeof anime !== 'undefined') {
      anime({
        targets: '#brandPulse',
        scale: [1, 1.08],
        easing: 'easeInOutSine',
        direction: 'alternate',
        duration: 1200,
        loop: true,
      });
    }
  }, []);

  const isActive = (path: string) => {
    if (path === '/' && location.pathname === '/') return true;
    if (path !== '/' && location.pathname.startsWith(path)) return true;
    return false;
  };

  const navItems: Array<{ label: string; path: string; icon: NavIcon; description: string }> = [
    {
      label: 'Dashboard',
      path: '/',
      icon: { library: 'material', name: 'dashboard' },
      description: '市场概览仪表盘',
    },
    {
      label: '信号榜单',
      path: '/leaderboard',
      icon: { library: 'material', name: 'trending_up' },
      description: '买卖信号排行榜',
    },
    {
      label: '市场状况',
      path: '/market-status',
      icon: { library: 'material', name: 'insights' },
      description: '市场数据与波动率',
    },
  ];

  return (
    <Navbar className="bg-white/90 backdrop-blur-md border-b border-gray-200/50 shadow-sm" maxWidth="full" height="4rem">
      <NavbarBrand>
        <div className="flex items-center gap-3 cursor-pointer hover:opacity-80 transition-opacity" onClick={() => navigate('/')}> 
          <div id="brandPulse" className="text-2xl">
            <Icon library="material" name="rocket_launch" className="text-blue-600" />
          </div>
          <div className="font-bold text-xl bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent">TET分析平台</div>
        </div>
      </NavbarBrand>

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
              startContent={<Icon library={item.icon.library} name={item.icon.name} className="text-lg" />}
            >
              {item.label}
            </Button>
          </NavbarItem>
        ))}
      </NavbarContent>

      <NavbarContent justify="end">
        <NavbarItem className="hidden lg:flex">
          <Button color="primary" variant="flat" size="sm" startContent={<Icon library="material" name="refresh" />} className="font-medium">
            实时刷新
          </Button>
        </NavbarItem>

        <NavbarItem className="sm:hidden">
          <Dropdown>
            <DropdownTrigger>
              <Button variant="light" isIconOnly className="text-xl">
                <Icon library="material" name="menu" />
              </Button>
            </DropdownTrigger>
            <DropdownMenu aria-label="导航菜单" className="w-64">
              {navItems.map((item) => (
                <DropdownItem
                  key={item.path}
                  startContent={<Icon library={item.icon.library} name={item.icon.name} className="text-lg" />}
                  description={item.description}
                  className={`${isActive(item.path) ? 'bg-blue-50 text-blue-700' : 'hover:bg-gray-50'} py-3`}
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
