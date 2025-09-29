import React from 'react';
import { Link, useLocation, useParams } from 'react-router-dom';
import { BreadcrumbItem, Breadcrumbs } from '@nextui-org/react';
import Icon from '../UI/Icon';

interface BreadcrumbConfig {
  path: string;
  label: string;
  icon: { library: 'material' | 'fa'; name: string };
}

const breadcrumbConfig: Record<string, BreadcrumbConfig> = {
  '/': {
    path: '/',
    label: 'Dashboard',
    icon: { library: 'material', name: 'home' },
  },
  '/leaderboard': {
    path: '/leaderboard',
    label: '信号榜单',
    icon: { library: 'material', name: 'trending_up' },
  },
  '/market-status': {
    path: '/market-status',
    label: '市场状况',
    icon: { library: 'material', name: 'stacked_line_chart' },
  },
  '/symbol': {
    path: '/symbol',
    label: '币种详情',
    icon: { library: 'material', name: 'paid' },
  },
};

export function Breadcrumb() {
  const location = useLocation();
  const params = useParams();

  const getBreadcrumbs = () => {
    const pathSegments = location.pathname.split('/').filter(Boolean);
    const breadcrumbs: BreadcrumbConfig[] = [];

    // 总是包含首页
    breadcrumbs.push(breadcrumbConfig['/']);

    // 如果不是首页，添加当前页面
    if (location.pathname !== '/') {
      let currentPath = '';

      pathSegments.forEach((segment) => {
        currentPath += `/${segment}`;

        if (segment === 'symbol' && params.symbol) {
          // 特殊处理symbol页面
          breadcrumbs.push({
            path: currentPath,
            label: `${params.symbol}`,
            icon: { library: 'material', name: 'paid' },
          });
        } else if (breadcrumbConfig[currentPath]) {
          breadcrumbs.push(breadcrumbConfig[currentPath]);
        }
      });
    }

    return breadcrumbs;
  };

  const breadcrumbs = getBreadcrumbs();

  return (
    <div className="mb-6">
      <Breadcrumbs
        separator="/"
        className="text-gray-600"
        classNames={{
          list: 'gap-1',
          separator: 'text-gray-400 px-1',
        }}
      >
        {breadcrumbs.map((breadcrumb, index) => {
          const isLast = index === breadcrumbs.length - 1;

          return (
            <BreadcrumbItem
              key={breadcrumb.path}
              className={`flex items-center gap-1 ${
                isLast ? 'text-blue-600 font-semibold' : 'text-gray-500 hover:text-blue-500 transition-colors'
              }`}
            >
              {isLast ? (
                <div className="flex items-center gap-1">
                  <Icon library={breadcrumb.icon.library} name={breadcrumb.icon.name} className="text-base" />
                  <span>{breadcrumb.label}</span>
                </div>
              ) : (
                <Link to={breadcrumb.path} className="flex items-center gap-1 hover:text-blue-600 transition-colors">
                  <Icon library={breadcrumb.icon.library} name={breadcrumb.icon.name} className="text-base" />
                  <span>{breadcrumb.label}</span>
                </Link>
              )}
            </BreadcrumbItem>
          );
        })}
      </Breadcrumbs>
    </div>
  );
}
