import React from 'react';
import { Card, CardBody, Spinner } from '@nextui-org/react';
import { MarketRegimeCards } from './MarketRegimeCards';
import { MarketAnalysis } from './MarketAnalysis';
import { TimeframeTable } from './TimeframeTable';
import { useMarketOverview, useHealthCheck } from '../../hooks/useApi';

export function MarketOverviewSection() {
  const { data: marketOverview, isLoading: isMarketLoading, error: marketError } = useMarketOverview();
  const { data: isHealthy } = useHealthCheck();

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
          {!isHealthy && (
            <div className="mt-4 text-sm text-orange-600">
              🔴 后端服务健康检查失败
            </div>
          )}
        </CardBody>
      </Card>
    );
  }

  if (isMarketLoading) {
    return (
      <div className="space-y-6">
        {/* 市场制度卡片加载状态 */}
        <Card className="tet-card">
          <CardBody className="p-6">
            <div className="flex justify-center items-center min-h-[200px]">
              <div className="text-center">
                <Spinner size="lg" className="mb-4" />
                <div className="text-gray-500">正在加载市场制度数据...</div>
              </div>
            </div>
          </CardBody>
        </Card>

        {/* TET综合分析加载状态 */}
        <Card className="tet-card">
          <CardBody className="p-6">
            <div className="flex justify-center items-center min-h-[150px]">
              <div className="text-center">
                <Spinner size="md" className="mb-3" />
                <div className="text-gray-500">正在加载综合分析...</div>
              </div>
            </div>
          </CardBody>
        </Card>

        {/* 多时间框架表格加载状态 */}
        <Card className="tet-card">
          <CardBody className="p-6">
            <div className="flex justify-center items-center min-h-[300px]">
              <div className="text-center">
                <Spinner size="md" className="mb-3" />
                <div className="text-gray-500">正在加载时间框架数据...</div>
              </div>
            </div>
          </CardBody>
        </Card>
      </div>
    );
  }

  if (!marketOverview) {
    return (
      <Card className="tet-card">
        <CardBody className="text-center p-8">
          <div className="text-gray-500">
            暂无市场数据
          </div>
        </CardBody>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      {/* 市场制度卡片 */}
      <MarketRegimeCards marketOverview={marketOverview} />

      {/* TET综合分析 */}
      <MarketAnalysis marketOverview={marketOverview} />

      {/* 多时间框架制度分布表格 */}
      <TimeframeTable marketOverview={marketOverview} />
    </div>
  );
}