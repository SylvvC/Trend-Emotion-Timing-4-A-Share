import React from 'react';
import { MarketRegimeCards } from '../components/MarketOverview/MarketRegimeCards';
import { VolatilityRanking } from '../components/VolatilityRanking/VolatilityRanking';
import { LiquidationRanking } from '../components/LiquidationRanking/LiquidationRanking';
import { OpenInterestRanking } from '../components/OpenInterestRanking/OpenInterestRanking';
import { useMarketOverview } from '../hooks/useApi';
import { Card, CardBody, Spinner } from '@nextui-org/react';

function MarketStatusPage() {
  const { data: marketOverview, isLoading: isMarketLoading, error: marketError } = useMarketOverview();

  if (isMarketLoading) {
    return (
      <div className="flex justify-center items-center min-h-[400px]">
        <Spinner size="lg" label="正在加载市场状况数据..." />
      </div>
    );
  }

  if (marketError) {
    return (
      <Card className="tet-card">
        <CardBody className="text-center p-8">
          <div className="text-red-500 text-lg font-semibold mb-2">
            ⚠️ 数据加载失败
          </div>
          <p className="text-gray-600 mb-4">
            无法连接到TET分析服务，请检查后端服务是否正常运行。
          </p>
          <div className="text-sm text-gray-500">
            错误信息: {marketError.message}
          </div>
        </CardBody>
      </Card>
    );
  }

  if (!marketOverview) {
    return (
      <div className="text-center text-gray-500">
        暂无市场数据
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div className="text-center">
        <h1 className="text-3xl font-bold text-gray-800 mb-2">
          📈 市场状况总览
        </h1>
        <p className="text-gray-600">
          全面的市场制度分析、波动率排行、爆仓数据和持仓量统计
        </p>
      </div>

      {/* TET市场制度看板 */}
      <div className="space-y-6">
        <div className="text-center">
          <h2 className="text-2xl font-bold text-gray-800 mb-2">
            🌍 TET市场制度看板
          </h2>
        </div>
        <MarketRegimeCards marketOverview={marketOverview} />
      </div>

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