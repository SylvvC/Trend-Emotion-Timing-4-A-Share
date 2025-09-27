import React from 'react';
import { useNavigate } from 'react-router-dom';
import { RefreshControls } from '../components/ControlPanel/RefreshControls';
import { MarketRegimeCards } from '../components/MarketOverview/MarketRegimeCards';
import { MarketAnalysis } from '../components/MarketOverview/MarketAnalysis';
import { TimeframeTable } from '../components/MarketOverview/TimeframeTable';
import { LeaderboardSection } from '../components/Leaderboard/LeaderboardSection';
import { VolatilityRanking } from '../components/VolatilityRanking/VolatilityRanking';
import { useMarketOverview, useHealthCheck } from '../hooks/useApi';
import { Card, CardBody, Spinner, Button } from '@nextui-org/react';

function HomePage() {
  const navigate = useNavigate();
  const { data: marketOverview, isLoading: isMarketLoading, error: marketError } = useMarketOverview();
  const { data: isHealthy } = useHealthCheck();

  if (isMarketLoading) {
    return (
      <div className="flex justify-center items-center min-h-[400px]">
        <Spinner size="lg" label="正在加载TET分析数据..." />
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
          {!isHealthy && (
            <div className="mt-4 text-sm text-orange-600">
              🔴 后端服务健康检查失败
            </div>
          )}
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
    <>
      {/* 控制面板 */}
      <RefreshControls />

      {/* TET市场制度看板 */}
      <div className="space-y-6">
        <div className="text-center">
          <h2 className="text-2xl font-bold text-gray-800 mb-2">
            🌍 TET市场制度看板
          </h2>
        </div>

        {/* 市场制度卡片 */}
        <MarketRegimeCards marketOverview={marketOverview} />

        {/* TET综合分析 */}
        <MarketAnalysis marketOverview={marketOverview} />

        {/* 多时间框架制度分布表格 */}
        <TimeframeTable marketOverview={marketOverview} />
      </div>

      {/* 波动率排行榜 */}
      <div className="space-y-4">
        <VolatilityRanking limit={20} />
        <div className="text-center">
          <Button
            color="primary"
            variant="bordered"
            size="sm"
            onPress={() => navigate('/market-status')}
            startContent="📊"
          >
            查看更多市场数据
          </Button>
        </div>
      </div>

      {/* 信号榜单区域 */}
      <div className="space-y-8">
        {/* 买入信号榜单 */}
        <div className="space-y-4">
          <LeaderboardSection
            signalType="buy"
            title="买入信号榜单"
            icon="📈"
            limit={20}
          />
          <div className="text-center">
            <Button
              color="success"
              variant="bordered"
              size="sm"
              onPress={() => navigate('/leaderboard')}
              startContent="📈"
            >
              查看更多买入信号
            </Button>
          </div>
        </div>

        {/* 卖出信号榜单 */}
        <div className="space-y-4">
          <LeaderboardSection
            signalType="sell"
            title="卖出信号榜单"
            icon="📉"
            limit={20}
          />
          <div className="text-center">
            <Button
              color="danger"
              variant="bordered"
              size="sm"
              onPress={() => navigate('/leaderboard')}
              startContent="📉"
            >
              查看更多卖出信号
            </Button>
          </div>
        </div>

        {/* 全部信号榜单 */}
        <div className="space-y-4">
          <LeaderboardSection
            signalType="all"
            title="全部信号榜单"
            icon="📊"
            limit={25}
          />
          <div className="text-center">
            <Button
              color="primary"
              variant="bordered"
              size="sm"
              onPress={() => navigate('/leaderboard')}
              startContent="📊"
            >
              查看完整信号榜单
            </Button>
          </div>
        </div>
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