import React from 'react';
import { MarketOverviewSection } from '../components/MarketOverview/MarketOverviewSection';
import { VolatilityRanking } from '../components/VolatilityRanking/VolatilityRanking';
import { LiquidationRanking } from '../components/LiquidationRanking/LiquidationRanking';
import { OpenInterestRanking } from '../components/OpenInterestRanking/OpenInterestRanking';
import { Card, CardBody } from '@nextui-org/react';
import Icon from '../components/UI/Icon';
import { useMarketOverview } from '../hooks/useApi';

function MarketStatusPage() {
  const { data: marketOverview } = useMarketOverview();

  const analysis = React.useMemo(() => {
    const summary: any = (marketOverview as any)?.summary;
    if (!summary) return null;

    const { market_health, sentiment_bias, avg_emotion_index, dominant_regime, theoretical_timing, volatility_level } = summary;

    let sentimentDesc = '';
    let timingAdvice = '';

    if (market_health === 'STRESSED') {
      if (sentiment_bias === 'NEGATIVE' || (avg_emotion_index ?? 0) < -0.3) {
        sentimentDesc = `市场承压（${dominant_regime}），情绪偏悲观，可能存在超卖机会`;
        timingAdvice = '关注反弹信号，分批低吸，严格控制仓位';
      } else {
        sentimentDesc = `市场承压（${dominant_regime}），情绪中性，需谨慎观察`;
        timingAdvice = '以观望为主，等待明确方向与量能配合';
      }
    } else if ((market_health || '').includes('HEALTHY_BULL')) {
      if (sentiment_bias === 'POSITIVE' && (avg_emotion_index ?? 0) > 0.3) {
        sentimentDesc = '健康多头，情绪积极，上升趋势较稳';
        timingAdvice = `趋势跟随为主，回撤低吸；关注过热风险（制度：${dominant_regime}）`;
      } else {
        sentimentDesc = '健康多头，情绪温和，可持续上涨';
        timingAdvice = '稳健建仓或持有优质标的，控制节奏';
      }
    } else if ((market_health || '').includes('HEALTHY_BEAR')) {
      if (sentiment_bias === 'NEGATIVE' && (avg_emotion_index ?? 0) < -0.3) {
        sentimentDesc = '健康空头，情绪悲观，下跌趋势明确';
        timingAdvice = `防守为主，逢反弹减仓；择机短线（制度：${dominant_regime}）`;
      } else {
        sentimentDesc = '健康空头，情绪温和，缓慢下跌';
        timingAdvice = '谨慎操作，等待底部信号，止损纪律严格';
      }
    } else {
      if (volatility_level === 'HIGH') {
        sentimentDesc = '中性但波动较大，方向不明';
        timingAdvice = '适合短线策略，关注关键位与风控';
      } else {
        sentimentDesc = '市场平静，趋势不明显';
        timingAdvice = '耐心等待结构性机会与突破信号';
      }
    }

    const t = Number(theoretical_timing ?? 0);
    if (Math.abs(t) > 1.0) {
      timingAdvice += t > 1.0 ? ' ｜ 时机指标显示强买入信号' : ' ｜ 时机指标显示强卖出信号';
    } else if (Math.abs(t) > 0.5) {
      timingAdvice += t > 0.5 ? ' ｜ 时机指标偏向买入' : ' ｜ 时机指标偏向卖出';
    }

    return { sentimentDesc, timingAdvice };
  }, [marketOverview]);

  // Tone-aware styles for notice bar
  const summary: any = (marketOverview as any)?.summary || {};
  const bias: string = summary.sentiment_bias || '';
  const avgEmotion: number = Number(summary.avg_emotion_index ?? 0);
  const timingScore: number = Number(summary.theoretical_timing ?? 0);

  const sentimentChipClass = React.useMemo(() => {
    if (bias === 'POSITIVE' || avgEmotion > 0.3) return 'bg-emerald-100 text-emerald-700';
    if (bias === 'NEGATIVE' || avgEmotion < -0.3) return 'bg-rose-100 text-rose-700';
    return 'bg-amber-100 text-amber-700';
  }, [bias, avgEmotion]);

  const sentimentTextClass = React.useMemo(() => {
    if (bias === 'POSITIVE' || avgEmotion > 0.3) return 'text-emerald-700';
    if (bias === 'NEGATIVE' || avgEmotion < -0.3) return 'text-rose-700';
    return 'text-amber-700';
  }, [bias, avgEmotion]);

  const adviceChipClass = React.useMemo(() => {
    if (timingScore > 0.5) return 'bg-emerald-100 text-emerald-700';
    if (timingScore < -0.5) return 'bg-rose-100 text-rose-700';
    return 'bg-sky-100 text-sky-700';
  }, [timingScore]);

  const adviceTextClass = React.useMemo(() => {
    if (timingScore > 0.5) return 'text-emerald-700';
    if (timingScore < -0.5) return 'text-rose-700';
    return 'text-sky-700';
  }, [timingScore]);

  return (
    <div className="space-y-8">
      {/* 页面介绍卡片 */}
      <Card className="tet-card bg-gradient-to-r from-purple-50 to-pink-50 border border-purple-200/50">
        <CardBody className="p-6">
          <div className="text-center">
            <h1 className="text-2xl font-bold text-gray-800 mb-2 flex items-center justify-center gap-3">
              <Icon library="material" name="stacked_line_chart" className="text-xl text-blue-600" />
              <span className="leading-tight">市场状况总览</span>
              <Icon library="material" name="insights" className="text-xl text-purple-600" />
            </h1>
            <p className="text-gray-600 text-sm">
              全面的市场制度分析、波动率排行、爆仓数据和持仓量统计
            </p>
            {analysis && (
              <div className="mt-4 mx-auto max-w-5xl flex justify-center">
                <div className="flex items-center gap-3 md:gap-4 px-4 py-2 md:px-5 md:py-3 rounded-xl bg-gradient-to-r from-white/90 via-white/80 to-white/70 backdrop-blur">
                  <Icon library="material" name="campaign" className="text-amber-500 text-lg md:text-xl" />
                  <span className={`px-2 py-0.5 rounded-full text-[11px] md:text-xs font-semibold ${sentimentChipClass}`}>市场分析</span>
                  <span className={`text-xs md:text-sm leading-relaxed ${sentimentTextClass}`} title={analysis.sentimentDesc}>{analysis.sentimentDesc}</span>
                  <span className="text-slate-300">/</span>
                  <span className={`px-2 py-0.5 rounded-full text-[11px] md:text-xs font-semibold ${adviceChipClass}`}>操作建议</span>
                  <span className={`text-xs md:text-sm leading-relaxed ${adviceTextClass}`} title={analysis.timingAdvice}>{analysis.timingAdvice}</span>
                </div>
              </div>
            )}
          </div>
        </CardBody>
      </Card>

      {/* TET市场制度看板 */}
      <MarketOverviewSection />

      {/* 波动率排行榜 */}
      <VolatilityRanking limit={10} />

      {/* 爆仓榜单 */}
      <LiquidationRanking limit={10} />

      {/* 持仓量排行榜 */}
      <OpenInterestRanking limit={10} />

      {/* 页面底部信息 */}
      <div className="text-center text-sm text-gray-500 mt-8 py-4 border-t border-gray-200">
        <div className="flex items-center justify-center gap-1">
          <Icon library="material" name="event" className="text-gray-500" />
          <span>数据更新时间: {new Date().toLocaleString('zh-CN')}</span>
          <span className="mx-1">|</span>
          <Icon library="material" name="stacked_line_chart" className="text-gray-500" />
          <span>市场状况数据实时监控</span>
        </div>
        <div className="mt-1">
          包含制度分析、波动率、爆仓和持仓量数据
        </div>
      </div>
    </div>
  );
}

export default MarketStatusPage;
