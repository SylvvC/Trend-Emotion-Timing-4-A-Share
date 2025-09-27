import React from 'react';
import { Card, CardBody, CardHeader } from '@nextui-org/react';
import type { MarketOverview } from '../../types';

interface MarketAnalysisProps {
  marketOverview: MarketOverview;
}

export function MarketAnalysis({ marketOverview }: MarketAnalysisProps) {
  const { summary } = marketOverview;

  // 生成市场分析文本（简化版，基于原HTML中的逻辑）
  const generateAnalysis = () => {
    const { market_health, sentiment_bias, avg_emotion_index, dominant_regime, theoretical_timing } = summary;

    let sentiment = '';
    let sentimentDesc = '';
    let timingAnalysis = '';

    if (market_health === 'STRESSED') {
      if (sentiment_bias === 'NEGATIVE' || avg_emotion_index < -0.3) {
        sentiment = 'EXTREME_FEAR';
        sentimentDesc = `市场压力大(${dominant_regime})，情绪极度悲观，可能存在超卖机会`;
        timingAnalysis = '市场制度显示压力 - 关注反弹信号，情绪恐慌可能提供买入机会';
      } else {
        sentiment = 'STRESSED_NEUTRAL';
        sentimentDesc = `市场承压(${dominant_regime})，情绪相对稳定，需谨慎观察`;
        timingAnalysis = '市场承压但情绪中性 - 观望为主，等待明确方向';
      }
    } else if (market_health.includes('HEALTHY_BULL')) {
      if (sentiment_bias === 'POSITIVE' && avg_emotion_index > 0.3) {
        sentiment = 'STRONG_BULL';
        sentimentDesc = '健康多头市场，情绪积极，上升趋势确立';
        timingAnalysis = `健康牛市(${dominant_regime}) - 趋势跟随策略，注意过热风险`;
      } else {
        sentiment = 'MODERATE_BULL';
        sentimentDesc = '健康多头市场，情绪温和，可持续上涨';
        timingAnalysis = '稳健牛市 - 适合逐步建仓或持有优质标的';
      }
    } else if (market_health.includes('HEALTHY_BEAR')) {
      if (sentiment_bias === 'NEGATIVE' && avg_emotion_index < -0.3) {
        sentiment = 'STRONG_BEAR';
        sentimentDesc = '健康空头市场，情绪悲观，下跌趋势明确';
        timingAnalysis = `健康熊市(${dominant_regime}) - 防守为主，关注超跌反弹`;
      } else {
        sentiment = 'MODERATE_BEAR';
        sentimentDesc = '健康空头市场，情绪温和，缓慢下跌';
        timingAnalysis = '温和熊市 - 谨慎操作，等待底部信号';
      }
    } else {
      if (summary.volatility_level === 'HIGH') {
        sentiment = 'VOLATILE_NEUTRAL';
        sentimentDesc = '市场中性但波动较大，方向不明';
        timingAnalysis = '高波动震荡市 - 适合短线操作，严格止损';
      } else {
        sentiment = 'CALM_NEUTRAL';
        sentimentDesc = '市场平静，趋势不明显';
        timingAnalysis = '平静市场 - 耐心等待，寻找结构性机会';
      }
    }

    // 根据理论时机指标进行微调
    if (Math.abs(theoretical_timing) > 1.0) {
      if (theoretical_timing > 1.0) {
        timingAnalysis += ` | 时机指标(${theoretical_timing.toFixed(2)})显示强买入信号`;
      } else {
        timingAnalysis += ` | 时机指标(${theoretical_timing.toFixed(2)})显示强卖出信号`;
      }
    } else if (Math.abs(theoretical_timing) > 0.5) {
      if (theoretical_timing > 0.5) {
        timingAnalysis += ` | 时机指标(${theoretical_timing.toFixed(2)})偏向买入`;
      } else {
        timingAnalysis += ` | 时机指标(${theoretical_timing.toFixed(2)})偏向卖出`;
      }
    }

    return { sentiment, sentimentDesc, timingAnalysis };
  };

  const analysis = generateAnalysis();

  return (
    <Card className="tet-card mb-6">
      <CardHeader className="pb-3">
        <h4 className="text-lg font-bold text-center w-full">🔍 TET综合分析</h4>
      </CardHeader>
      <CardBody className="pt-0">
        <div className="space-y-4">
          <div className="border-b border-gray-200 pb-4">
            <div className="flex flex-wrap items-center gap-2 mb-2">
              <span className="font-bold text-gray-800">{analysis.sentiment}:</span>
              <span className="text-gray-600">{analysis.sentimentDesc}</span>
            </div>
          </div>
          <div>
            <div className="flex flex-wrap items-start gap-2">
              <span className="font-bold text-gray-800">💡 操作建议:</span>
              <span className="text-gray-600 flex-1">{analysis.timingAnalysis}</span>
            </div>
          </div>
        </div>
      </CardBody>
    </Card>
  );
}