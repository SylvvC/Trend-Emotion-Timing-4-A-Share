import React from 'react';
import {
  Card,
  CardBody,
  CardHeader,
  Tabs,
  Tab,
  Chip,
  Button
} from '@nextui-org/react';
import { useNavigate } from 'react-router-dom';
import { LeaderboardTable } from './LeaderboardTable';
import { useLeaderboard, useTimeframes } from '../../hooks/useApi';
import { useAppStore } from '../../stores/useAppStore';
import type { SignalType } from '../../types';

interface LeaderboardSectionProps {
  signalType: SignalType;
  title: string;
  icon?: 'buy' | 'sell' | 'all';
  limit?: number;
}

const timeframeDisplayMap: Record<string, string> = {
  '15m': '15分钟',
  '30m': '30分钟',
  '1h': '1小时',
  '2h': '2小时',
  '4h': '4小时',
  '1d': '日线',
};

export function LeaderboardSection({ signalType, title, icon, limit = 50 }: LeaderboardSectionProps) {
  const navigate = useNavigate();
  const { timeframeBySignal, setSignalTimeframe } = useAppStore();
  const currentTimeframe = timeframeBySignal[signalType];
  const { data: timeframes = [] } = useTimeframes();
  const { data: leaderboardData = [], isLoading } = useLeaderboard(signalType, currentTimeframe, limit);

  const handleTimeframeChange = (timeframe: string) => {
    setSignalTimeframe(signalType, timeframe as any);
  };

  const getHeaderColor = () => {
    switch (signalType) {
      case 'buy': return 'text-green-700 bg-gradient-to-r from-green-50 to-green-100';
      case 'sell': return 'text-red-700 bg-gradient-to-r from-red-50 to-red-100';
      case 'all': return 'text-gray-700 bg-gradient-to-r from-gray-50 to-gray-100';
      default: return 'text-gray-700 bg-gradient-to-r from-gray-50 to-gray-100';
    }
  };

  const getSignalIcon = () => {
    switch (signalType) {
      case 'buy': return { library: 'material', name: 'trending_up' } as const;
      case 'sell': return { library: 'material', name: 'trending_down' } as const;
      case 'all': return { library: 'material', name: 'stacked_line_chart' } as const;
      default: return { library: 'material', name: 'stacked_line_chart' } as const;
    }
  };

  const getButtonProps = () => {
    switch (signalType) {
      case 'buy':
        return {
          color: 'success' as const,
          text: '查看更多买入信号',
          icon: '📈'
        };
      case 'sell':
        return {
          color: 'danger' as const,
          text: '查看更多卖出信号',
          icon: '📉'
        };
      case 'all':
        return {
          color: 'primary' as const,
          text: '查看完整信号榜单',
          icon: '📊'
        };
      default:
        return {
          color: 'primary' as const,
          text: '查看更多',
          icon: '📊'
        };
    }
  };

  return (
    <Card className="tet-card">
      <CardHeader className={`${getHeaderColor()} rounded-t-2xl`}>
        <h2 className="text-xl font-semibold flex items-center gap-2">
          {/* Icon replaced with Material Icons */}
          <span className="text-lg">
            <i className={`material-icons-outlined`}>
              {getSignalIcon().name}
            </i>
          </span>
          {title}
        </h2>
      </CardHeader>
      <CardBody className="p-0">
        {/* 时间框架选择器 */}
        <div className="p-4 bg-gradient-to-r from-gray-50 to-gray-100 border-b border-gray-200">
          <Tabs
            aria-label="时间框架选择"
            selectedKey={currentTimeframe}
            onSelectionChange={(key) => handleTimeframeChange(key)}
            variant="underlined"
            classNames={{
              tabList: "gap-6 w-full relative rounded-none p-0 border-b border-divider",
              cursor: "w-full bg-blue-500",
              tab: "max-w-fit px-4 h-12",
              tabContent: "group-data-[selected=true]:text-blue-600"
            }}
          >
            {timeframes.map((timeframe) => (
              <Tab
                key={timeframe}
                title={
                  <div className="flex items-center gap-2">
                    <span>⏰ {timeframeDisplayMap[timeframe] || timeframe.toUpperCase()}</span>
                    <Chip size="sm" variant="flat" color="primary">
                      {timeframe}
                    </Chip>
                  </div>
                }
              />
            ))}
          </Tabs>
        </div>

        {/* 榜单表格 */}
        <div className="p-6">
          <LeaderboardTable
            data={leaderboardData}
            isLoading={isLoading}
          />

          {/* 数据统计信息和查看更多按钮 */}
          {leaderboardData.length > 0 && (
            <div className="mt-4 text-center space-y-3">
              <div className="text-sm text-gray-500">
                显示 {leaderboardData.length} 条记录，时间框架：{timeframeDisplayMap[currentTimeframe] || currentTimeframe}
              </div>
              {limit <= 25 && (
                <Button
                  color={getButtonProps().color}
                  variant="bordered"
                  size="sm"
                  onPress={() => navigate('/leaderboard')}
                  startContent={<i className="material-icons-outlined">arrow_forward</i>}
                >
                  {getButtonProps().text}
                </Button>
              )}
            </div>
          )}
        </div>
      </CardBody>
    </Card>
  );
}
