import React from 'react';
import { MarketOverviewSection } from '../components/MarketOverview/MarketOverviewSection';
import { VolatilityRanking } from '../components/VolatilityRanking/VolatilityRanking';
import { LiquidationRanking } from '../components/LiquidationRanking/LiquidationRanking';
import { OpenInterestRanking } from '../components/OpenInterestRanking/OpenInterestRanking';
import { Card, CardBody } from '@nextui-org/react';

function MarketStatusPage() {

  return (
    <div className="space-y-8">
      {/* 页面介绍卡片 */}
      <Card className="tet-card bg-gradient-to-r from-purple-50 to-pink-50 border border-purple-200/50">
        <CardBody className="p-6">
          <div className="text-center">
            <h1 className="text-2xl font-bold text-gray-800 mb-2 flex items-center justify-center gap-2">
              <span className="text-2xl">📈</span>
              市场状况总览
              <span className="text-2xl">📊</span>
            </h1>
            <p className="text-gray-600 text-sm">
              全面的市场制度分析、波动率排行、爆仓数据和持仓量统计
            </p>
          </div>
        </CardBody>
      </Card>

      {/* TET市场制度看板 */}
      <MarketOverviewSection />

      {/* 波动率排行榜 */}
      <VolatilityRanking limit={50} />

      {/* 爆仓榜单 */}
      <LiquidationRanking limit={30} />

      {/* 持仓量排行榜 */}
      <OpenInterestRanking limit={30} />

      {/* 页面底部信息 */}
      <div className="text-center text-sm text-gray-500 mt-8 py-4 border-t border-gray-200">
        <div>
          📅 数据更新时间: {new Date().toLocaleString('zh-CN')} |
          📊 市场状况数据实时监控
        </div>
        <div className="mt-1">
          包含制度分析、波动率、爆仓和持仓量数据
        </div>
      </div>
    </div>
  );
}

export default MarketStatusPage;