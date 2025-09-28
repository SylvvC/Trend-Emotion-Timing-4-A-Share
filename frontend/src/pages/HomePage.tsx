import React from 'react';
import { MarketOverviewSection } from '../components/MarketOverview/MarketOverviewSection';
import { LeaderboardSection } from '../components/Leaderboard/LeaderboardSection';
import { VolatilityRanking } from '../components/VolatilityRanking/VolatilityRanking';
import { useHealthCheck } from '../hooks/useApi';
import { Card, CardBody } from '@nextui-org/react';

function HomePage() {
  const { data: isHealthy } = useHealthCheck();

  return (
    <>
      {/* 页面介绍卡片 */}
      <Card className="tet-card bg-gradient-to-r from-blue-50 to-purple-50 border border-blue-200/50">
        <CardBody className="p-6">
          <div className="text-center">
            <h1 className="text-2xl font-bold text-gray-800 mb-2 flex items-center justify-center gap-2">
              <span className="text-2xl">🌍</span>
              TET市场制度看板
              <span className="text-2xl">📊</span>
            </h1>
            <p className="text-gray-600 text-sm">
              实时监控市场趋势、情绪和时机指标，全方位分析加密货币市场动态
            </p>
          </div>
        </CardBody>
      </Card>

      {/* TET市场制度看板 */}
      <MarketOverviewSection />

      {/* 波动率排行榜 */}
      <VolatilityRanking limit={20} />

      {/* 信号榜单区域 */}
      <div className="space-y-8">
        {/* 买入信号榜单 */}
        <LeaderboardSection
          signalType="buy"
          title="买入信号榜单"
          icon="📈"
          limit={20}
        />

        {/* 卖出信号榜单 */}
        <LeaderboardSection
          signalType="sell"
          title="卖出信号榜单"
          icon="📉"
          limit={20}
        />

        {/* 全部信号榜单 */}
        <LeaderboardSection
          signalType="all"
          title="全部信号榜单"
          icon="📊"
          limit={25}
        />
      </div>

      {/* 页面底部信息 */}
      <div className="text-center text-sm text-gray-500 mt-8 py-4 border-t border-gray-200">
        <div>
          📅 更新时间: {new Date().toLocaleString('zh-CN')} |
          🚀 TET Framework - Trend-Emotion-Timing Analysis Dashboard
        </div>
        <div className="mt-1">
          Powered by React + NextUI + TanStack Query
        </div>
      </div>
    </>
  );
}

export default HomePage;