import React from 'react';
import { LeaderboardSection } from '../components/Leaderboard/LeaderboardSection';

function LeaderboardPage() {
  return (
    <div className="space-y-8">
      <div className="text-center">
        <h1 className="text-3xl font-bold text-gray-800 mb-2">
          📊 TET信号榜单
        </h1>
        <p className="text-gray-600">
          基于趋势-情绪-时机分析的完整信号排行榜
        </p>
      </div>

      {/* 买入信号榜单 */}
      <LeaderboardSection
        signalType="buy"
        title="买入信号榜单"
        icon="📈"
        limit={50}
      />

      {/* 卖出信号榜单 */}
      <LeaderboardSection
        signalType="sell"
        title="卖出信号榜单"
        icon="📉"
        limit={50}
      />

      {/* 全部信号榜单 */}
      <LeaderboardSection
        signalType="all"
        title="全部信号榜单"
        icon="📊"
        limit={100}
      />
    </div>
  );
}

export default LeaderboardPage;