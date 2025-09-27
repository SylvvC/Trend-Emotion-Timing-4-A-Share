import React from 'react';
import { Card, CardBody, Chip } from '@nextui-org/react';
import type { MarketOverview } from '../../types';

interface MarketRegimeCardsProps {
  marketOverview: MarketOverview;
}

export function MarketRegimeCards({ marketOverview }: MarketRegimeCardsProps) {
  const { summary } = marketOverview;

  const getRegimeColor = (regime: string) => {
    const colors = {
      'BULL': 'success',
      'BEAR': 'danger',
      'RANGING': 'warning',
      'SIDEWAYS': 'warning',
      'UNKNOWN': 'default'
    } as const;

    return colors[regime as keyof typeof colors] || 'default';
  };

  const getHealthColor = (health: string) => {
    const colors = {
      'HEALTHY_BULL': 'success',
      'HEALTHY_BEAR': 'danger',
      'STRESSED': 'danger',
      'NEUTRAL': 'primary',
      'UNKNOWN': 'default'
    } as const;

    return colors[health as keyof typeof colors] || 'default';
  };

  const getSentimentColor = (sentiment: string) => {
    const colors = {
      'POSITIVE': 'success',
      'NEGATIVE': 'danger',
      'NEUTRAL': 'primary'
    } as const;

    return colors[sentiment as keyof typeof colors] || 'default';
  };

  const getTimingColor = (timing: number) => {
    return timing > 0 ? 'success' : 'danger';
  };

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
      {/* 主导制度卡片 */}
      <Card className="tet-card">
        <CardBody className="text-center p-6">
          <div className="text-3xl mb-3">📊</div>
          <h3 className="text-sm font-semibold text-gray-600 uppercase tracking-wider mb-2">
            主导制度
          </h3>
          <Chip
            color={getRegimeColor(summary.dominant_regime)}
            variant="solid"
            size="lg"
            className="mb-2 font-bold mx-auto"
          >
            {summary.dominant_regime}
          </Chip>
          <p className="text-xs text-gray-500">当前市场主导状态</p>
        </CardBody>
      </Card>

      {/* 市场健康度卡片 */}
      <Card className="tet-card">
        <CardBody className="text-center p-6">
          <div className="text-3xl mb-3">❤️</div>
          <h3 className="text-sm font-semibold text-gray-600 uppercase tracking-wider mb-2">
            市场健康度
          </h3>
          <Chip
            color={getHealthColor(summary.market_health)}
            variant="solid"
            size="lg"
            className="mb-2 font-bold mx-auto"
          >
            {summary.market_health}
          </Chip>
          <p className="text-xs text-gray-500">整体市场状况</p>
        </CardBody>
      </Card>

      {/* 情绪状态卡片 */}
      <Card className="tet-card">
        <CardBody className="text-center p-6">
          <div className="text-3xl mb-3">🎭</div>
          <h3 className="text-sm font-semibold text-gray-600 uppercase tracking-wider mb-2">
            情绪偏向
          </h3>
          <Chip
            color={getSentimentColor(summary.sentiment_bias)}
            variant="solid"
            size="lg"
            className="mb-2 font-bold mx-auto"
          >
            {summary.sentiment_bias}
          </Chip>
          <div className="text-xs text-gray-500">
            波动: {summary.volatility_level} |
            变化率: {(summary.emotion_change_rate * 100).toFixed(1)}%
          </div>
        </CardBody>
      </Card>

      {/* 时机指标卡片 */}
      <Card className="tet-card">
        <CardBody className="text-center p-6">
          <div className="text-3xl mb-3">⏰</div>
          <h3 className="text-sm font-semibold text-gray-600 uppercase tracking-wider mb-2">
            时机指标
          </h3>
          <div className={`text-2xl font-bold mb-2 ${
            summary.theoretical_timing > 0 ? 'text-green-600' : 'text-red-600'
          }`}>
            {summary.theoretical_timing.toFixed(3)}
          </div>
          <div className="text-xs text-gray-500">
            过滤率: {(summary.filtered_rate * 100).toFixed(1)}% |
            监控: {summary.total_symbols}标的
          </div>
        </CardBody>
      </Card>
    </div>
  );
}