import React from 'react';
import { Card, CardBody } from '@nextui-org/react';
import Icon from '../components/UI/Icon';
import { LeaderboardSection } from '../components/Leaderboard/LeaderboardSection';

function LeaderboardPage() {
  return (
    <div className="space-y-8">
      {/* 页面介绍卡片 */}
      <Card className="tet-card bg-gradient-to-r from-green-50 to-blue-50 border border-green-200/50">
        <CardBody className="p-6">
          <div className="text-center">
            <h1 className="text-2xl font-bold text-gray-800 mb-2 flex items-center justify-center gap-3">
              <Icon library="material" name="insights" className="text-2xl text-blue-600" />
              TET信号榜单
              <Icon library="material" name="trending_up" className="text-2xl text-green-600" />
            </h1>
            <p className="text-gray-600 text-sm">
              基于趋势-情绪-时机分析的完整信号排行榜，助您把握市场机会
            </p>
          </div>
        </CardBody>
      </Card>

      {/* 买入信号榜单 */}
      <LeaderboardSection
        signalType="buy"
        title="买入信号榜单"
        icon="buy"
        limit={50}
      />

      {/* 卖出信号榜单 */}
      <LeaderboardSection
        signalType="sell"
        title="卖出信号榜单"
        icon="sell"
        limit={50}
      />

      {/* 全部信号榜单 */}
      <LeaderboardSection
        signalType="all"
        title="全部信号榜单"
        icon="all"
        limit={100}
      />
    </div>
  );
}

export default LeaderboardPage;
