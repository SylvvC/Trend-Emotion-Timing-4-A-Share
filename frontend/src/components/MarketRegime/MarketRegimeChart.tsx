import React, { useEffect, useRef, useState } from 'react';
import { createChart, ColorType } from 'lightweight-charts';
import type { IChartApi, ISeriesApi } from 'lightweight-charts';
import { Card, CardBody, CardHeader, Tabs, Tab, Button, ButtonGroup } from '@nextui-org/react';
import { useMarketOverview } from '../../hooks/useApi';
import Icon from '../UI/Icon';

interface MarketRegimeChartProps {
  className?: string;
}

type ChartType = 'emotion' | 'health' | 'distribution';

const TIMEFRAMES = [
  { key: '5m', label: '5分钟' },
  { key: '15m', label: '15分钟' },
  { key: '1h', label: '1小时' },
  { key: '4h', label: '4小时' },
  { key: '1d', label: '1天' }
];

const REGIME_COLORS = {
  'EUPHORIA': '#ff4757',      // 红色
  'EXCITEMENT': '#ff6b35',    // 橙红色
  'OPTIMISM': '#ffa502',      // 橙色
  'HOPE': '#2ed573',          // 绿色
  'RELIEF': '#70a1ff',       // 蓝色
  'FEAR': '#5352ed',         // 深蓝色
  'DESPAIR': '#3742fa',      // 紫色
  'PANIC': '#2f1b69',        // 深紫色
  'UNKNOWN': '#747d8c'       // 灰色
};

export function MarketRegimeChart({ className }: MarketRegimeChartProps) {
  const chartContainerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const seriesRef = useRef<ISeriesApi<'Line' | 'Area'> | null>(null);

  const [selectedTimeframe, setSelectedTimeframe] = useState('15m');
  const [chartType, setChartType] = useState<ChartType>('emotion');

  const { data: marketOverview, isLoading } = useMarketOverview(TIMEFRAMES.map(tf => tf.key) as any[]);

  // 初始化图表
  useEffect(() => {
    if (!chartContainerRef.current) return;

    const chart = createChart(chartContainerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: 'transparent' },
        textColor: '#333',
      },
      width: chartContainerRef.current.clientWidth,
      height: 300,
      grid: {
        vertLines: { color: '#f0f0f0' },
        horzLines: { color: '#f0f0f0' },
      },
      crosshair: {
        mode: 1,
      },
      rightPriceScale: {
        borderColor: '#cccccc',
      },
      timeScale: {
        borderColor: '#cccccc',
        timeVisible: true,
        secondsVisible: false,
      },
    });

    chartRef.current = chart;

    // 处理窗口大小变化
    const handleResize = () => {
      if (chartContainerRef.current && chartRef.current) {
        chartRef.current.applyOptions({
          width: chartContainerRef.current.clientWidth,
        });
      }
    };

    window.addEventListener('resize', handleResize);

    return () => {
      window.removeEventListener('resize', handleResize);
      if (chartRef.current) {
        chartRef.current.remove();
        chartRef.current = null;
        seriesRef.current = null;
      }
    };
  }, []);

  // 更新图表数据
  useEffect(() => {
    if (!chartRef.current || !marketOverview?.timeframes) return;

    // 清除现有系列
    if (seriesRef.current) {
      chartRef.current.removeSeries(seriesRef.current);
      seriesRef.current = null;
    }

    const timeframeData = marketOverview.timeframes[selectedTimeframe];
    if (!timeframeData || !timeframeData.data_available) return;

    const currentTime = Math.floor(Date.now() / 1000);

    switch (chartType) {
      case 'emotion': {
        // 情绪变化率折线图
        const series = chartRef.current.addLineSeries({
          color: '#2563eb',
          lineWidth: 2,
        });

        series.setData([{
          time: currentTime,
          value: timeframeData.emotion_change_rate || 0,
        }]);

        seriesRef.current = series;
        break;
      }

      case 'health': {
        // 市场健康度面积图
        const healthValue = timeframeData.market_health === 'HEALTHY' ? 1 :
                           timeframeData.market_health === 'MODERATE' ? 0.5 : 0;

        const series = chartRef.current.addAreaSeries({
          topColor: healthValue > 0.7 ? 'rgba(34, 197, 94, 0.3)' :
                    healthValue > 0.3 ? 'rgba(251, 191, 36, 0.3)' : 'rgba(239, 68, 68, 0.3)',
          bottomColor: 'rgba(255, 255, 255, 0.1)',
          lineColor: healthValue > 0.7 ? '#22c55e' :
                     healthValue > 0.3 ? '#fbbf24' : '#ef4444',
          lineWidth: 2,
        });

        series.setData([{
          time: currentTime,
          value: healthValue,
        }]);

        seriesRef.current = series;
        break;
      }

      case 'distribution': {
        // 制度分布 - 显示主导制度的占比
        const distribution = timeframeData.regime_distribution || {};
        const dominantRegime = timeframeData.dominant_regime || 'UNKNOWN';
        const dominantValue = distribution[dominantRegime] || 0;

        const series = chartRef.current.addAreaSeries({
          topColor: REGIME_COLORS[dominantRegime as keyof typeof REGIME_COLORS] + '40',
          bottomColor: 'rgba(255, 255, 255, 0.1)',
          lineColor: REGIME_COLORS[dominantRegime as keyof typeof REGIME_COLORS],
          lineWidth: 2,
        });

        series.setData([{
          time: currentTime,
          value: dominantValue,
        }]);

        seriesRef.current = series;
        break;
      }
    }

    // 自动调整视图
    chartRef.current.timeScale().fitContent();
  }, [marketOverview, selectedTimeframe, chartType]);

  const getCurrentTimeframeData = () => {
    if (!marketOverview?.timeframes) return null;
    return marketOverview.timeframes[selectedTimeframe];
  };

  const timeframeData = getCurrentTimeframeData();

  return (
    <Card className={`tet-card ${className}`}>
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between w-full">
          <div className="flex items-center gap-3">
            <Icon library="material" name="timeline" className="text-2xl text-blue-600" />
            <div>
              <h3 className="text-lg font-semibold text-gray-800">市场制度变化</h3>
              <p className="text-sm text-gray-600">Market Regime Analysis</p>
            </div>
          </div>

          {/* 图表类型切换 */}
          <ButtonGroup size="sm" variant="bordered">
            <Button
              color={chartType === 'emotion' ? 'primary' : 'default'}
              onPress={() => setChartType('emotion')}
              className="text-xs"
            >
              情绪变化
            </Button>
            <Button
              color={chartType === 'health' ? 'primary' : 'default'}
              onPress={() => setChartType('health')}
              className="text-xs"
            >
              市场健康
            </Button>
            <Button
              color={chartType === 'distribution' ? 'primary' : 'default'}
              onPress={() => setChartType('distribution')}
              className="text-xs"
            >
              制度分布
            </Button>
          </ButtonGroup>
        </div>
      </CardHeader>

      <CardBody className="pt-0">
        {/* 时间周期选择 */}
        <Tabs
          selectedKey={selectedTimeframe}
          onSelectionChange={(key) => setSelectedTimeframe(key as string)}
          variant="underlined"
          classNames={{
            tabList: "w-full",
            cursor: "w-full bg-blue-500",
            tab: "max-w-fit px-4 h-10",
            tabContent: "group-data-[selected=true]:text-blue-600"
          }}
        >
          {TIMEFRAMES.map((timeframe) => (
            <Tab key={timeframe.key} title={timeframe.label} />
          ))}
        </Tabs>

        {/* 当前数据显示 */}
        {timeframeData && timeframeData.data_available && (
          <div className="mb-4 p-4 bg-gray-50 rounded-lg">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
              <div className="text-center">
                <div className="text-gray-500">主导制度</div>
                <div
                  className="font-semibold text-lg"
                  style={{ color: REGIME_COLORS[timeframeData.dominant_regime as keyof typeof REGIME_COLORS] }}
                >
                  {timeframeData.dominant_regime}
                </div>
              </div>
              <div className="text-center">
                <div className="text-gray-500">市场健康</div>
                <div className={`font-semibold text-lg ${
                  timeframeData.market_health === 'HEALTHY' ? 'text-green-600' :
                  timeframeData.market_health === 'MODERATE' ? 'text-yellow-600' : 'text-red-600'
                }`}>
                  {timeframeData.market_health}
                </div>
              </div>
              <div className="text-center">
                <div className="text-gray-500">情绪变化率</div>
                <div className={`font-semibold text-lg ${
                  (timeframeData.emotion_change_rate || 0) > 0 ? 'text-green-600' : 'text-red-600'
                }`}>
                  {((timeframeData.emotion_change_rate || 0) * 100).toFixed(2)}%
                </div>
              </div>
              <div className="text-center">
                <div className="text-gray-500">过滤率</div>
                <div className="font-semibold text-lg text-blue-600">
                  {((timeframeData.filtered_rate || 0) * 100).toFixed(2)}%
                </div>
              </div>
            </div>
          </div>
        )}

        {/* 图表容器 */}
        <div className="relative">
          {isLoading ? (
            <div className="flex items-center justify-center h-[300px] bg-gray-50 rounded-lg">
              <div className="text-center">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto mb-2"></div>
                <div className="text-gray-500">加载市场制度数据...</div>
              </div>
            </div>
          ) : timeframeData && timeframeData.data_available ? (
            <div
              ref={chartContainerRef}
              className="w-full h-[300px] rounded-lg"
              style={{ minHeight: '300px' }}
            />
          ) : (
            <div className="flex items-center justify-center h-[300px] bg-gray-50 rounded-lg">
              <div className="text-center text-gray-500">
                <Icon library="material" name="info" className="text-4xl mb-2" />
                <div>暂无 {selectedTimeframe} 周期的市场制度数据</div>
              </div>
            </div>
          )}
        </div>

        {/* 制度分布详情 */}
        {timeframeData && timeframeData.data_available && timeframeData.regime_distribution && (
          <div className="mt-4">
            <h4 className="text-sm font-semibold text-gray-700 mb-2">制度分布详情</h4>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
              {Object.entries(timeframeData.regime_distribution).map(([regime, percentage]) => (
                <div key={regime} className="text-center p-2 bg-gray-50 rounded">
                  <div
                    className="text-xs font-medium"
                    style={{ color: REGIME_COLORS[regime as keyof typeof REGIME_COLORS] }}
                  >
                    {regime}
                  </div>
                  <div className="text-sm font-semibold text-gray-700">
                    {((percentage as number) * 100).toFixed(1)}%
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </CardBody>
    </Card>
  );
}
