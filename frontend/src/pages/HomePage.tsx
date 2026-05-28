import React from 'react';
import { MarketOverviewSection } from '../components/MarketOverview/MarketOverviewSection';
import { LeaderboardSection } from '../components/Leaderboard/LeaderboardSection';
import { VolatilityRanking } from '../components/VolatilityRanking/VolatilityRanking';
import { useHealthCheck } from '../hooks/useApi';
import { Card, CardBody } from '@nextui-org/react';
import Icon from '../components/UI/Icon';

function HomePage() {
  const { data: isHealthy } = useHealthCheck();

  return (
    <>
      {/* 页面介绍卡片 */}
      <Card className="tet-card bg-gradient-to-r from-blue-50 to-purple-50 border border-blue-200/50">
        <CardBody className="p-6">
          <div className="text-center">
            <h1 className="text-2xl font-bold text-gray-800 mb-2 flex items-center justify-center gap-3">
              <Icon library="material" name="public" className="text-2xl text-blue-600" />
              TET市场制度看板
              <Icon library="material" name="stacked_line_chart" className="text-2xl text-purple-600" />
            </h1>
            <p className="text-gray-600 text-sm">
              实时监控A股趋势、情绪和时机指标，基于 TET 框架全方位分析沪深两市动态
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
          icon="buy"
          limit={20}
        />

        {/* 卖出信号榜单 */}
        <LeaderboardSection
          signalType="sell"
          title="卖出信号榜单"
          icon="sell"
          limit={20}
        />

        {/* 全部信号榜单 */}
        <LeaderboardSection
          signalType="all"
          title="全部信号榜单"
          icon="all"
          limit={25}
        />
      </div>

      {/* 页面底部信息 */}
      <div className="text-center text-sm text-gray-500 mt-8 py-4 border-t border-gray-200">
        <div className="flex items-center justify-center gap-3">
          <Icon library="material" name="event" className="text-gray-500" />
          <span>更新时间: {new Date().toLocaleString('zh-CN')}</span>
          <span className="mx-2">|</span>
          <Icon library="material" name="rocket_launch" className="text-gray-500" />
          <span>TET Framework - Trend-Emotion-Timing Analysis Dashboard</span>
        </div>
        <div className="mt-1">
          Powered by React + NextUI + TanStack Query
        </div>
      </div>
    </>
  );
}

export default HomePage;
