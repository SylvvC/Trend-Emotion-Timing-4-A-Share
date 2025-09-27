import React from 'react';
import {
  Card,
  CardBody,
  CardHeader,
  Tabs,
  Tab,
  Chip
} from '@nextui-org/react';
import { LeaderboardTable } from './LeaderboardTable';
import { useLeaderboard, useTimeframes } from '../../hooks/useApi';
import { useAppStore } from '../../stores/useAppStore';
import type { SignalType } from '../../types';

interface LeaderboardSectionProps {
  signalType: SignalType;
  title: string;
  icon: string;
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
      case 'buy': return '📈';
      case 'sell': return '📉';
      case 'all': return '📊';
      default: return '📊';
    }
  };

  return (
    <Card className="tet-card">
      <CardHeader className={`${getHeaderColor()} rounded-t-2xl`}>
        <h2 className="text-xl font-semibold flex items-center gap-2">
          {getSignalIcon()} {title}
        </h2>
      </CardHeader>
      <CardBody className="p-0">
        {/* 时间框架选择器 */}
        <div className="p-4 bg-gradient-to-r from-gray-50 to-gray-100 border-b border-gray-200">
          <Tabs
            aria-label="时间框架选择"
            selectedKey={currentTimeframe}
            onSelectionChange={handleTimeframeChange}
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

          {/* 数据统计信息 */}
          {leaderboardData.length > 0 && (
            <div className="mt-4 text-center text-sm text-gray-500">
              显示 {leaderboardData.length} 条记录，时间框架：{timeframeDisplayMap[currentTimeframe] || currentTimeframe}
            </div>
          )}
        </div>
      </CardBody>
    </Card>
  );
}
