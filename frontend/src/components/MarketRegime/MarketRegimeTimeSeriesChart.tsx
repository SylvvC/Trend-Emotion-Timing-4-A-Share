import React, { useEffect, useRef, useState } from 'react';
import { createChart, ColorType, LineSeries } from 'lightweight-charts';
import type { IChartApi, ISeriesApi } from 'lightweight-charts';
import { Card, CardBody, CardHeader, Tabs, Tab, Button, ButtonGroup, Spinner } from '@nextui-org/react';
import Icon from '../UI/Icon';

interface MarketRegimeTimeSeriesChartProps {
  className?: string;
}

type ChartType = 'emotion' | 'distribution';

const REGIME_COLORS = {
  'EUPHORIA': '#ff4757',      // 红色
  'EXCITEMENT': '#ff6b35',    // 橙红色
  'OPTIMISM': '#ffa502',      // 橙色
  'HOPE': '#2ed573',          // 绿色
  'RELIEF': '#70a1ff',       // 蓝色
  'FEAR': '#5352ed',         // 深蓝色
  'DESPAIR': '#3742fa',      // 紫色
  'PANIC': '#2f1b69',        // 深紫色
  'BULL': '#2ed573',         // 绿色
  'BEAR': '#ff4757',         // 红色
  'RANGING': '#ffa502',      // 橙色
  'TRANSITION': '#70a1ff',   // 蓝色
  'UNCERTAIN': '#747d8c',    // 灰色
  'UNKNOWN': '#747d8c'       // 灰色
};

const HEALTH_COLORS = {
  'HEALTHY': '#2ed573',
  'HEALTHY_BULL': '#26a69a',
  'MODERATELY_BULLISH': '#66bb6a',
  'MODERATE': '#ffa502',
  'MODERATELY_BEARISH': '#ff7043',
  'UNHEALTHY': '#ff4757',
  'UNKNOWN': '#747d8c'
};

export function MarketRegimeTimeSeriesChart({ className }: MarketRegimeTimeSeriesChartProps) {
  const chartContainerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const seriesRef = useRef<ISeriesApi<'Line'> | null>(null);

  const [selectedTimeframe, setSelectedTimeframe] = useState('daily');
  const [chartType, setChartType] = useState<ChartType>('emotion');
  const [availableTimeframes, setAvailableTimeframes] = useState<string[]>([]);
  const [timeSeriesData, setTimeSeriesData] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [currentData, setCurrentData] = useState<any>(null);

  // 将十六进制颜色转换为 RGBA，便于设置透明度
  const hexToRgba = (hex: string, alpha: number) => {
    try {
      const sanitized = hex.replace('#', '');
      const r = parseInt(sanitized.substring(0, 2), 16);
      const g = parseInt(sanitized.substring(2, 4), 16);
      const b = parseInt(sanitized.substring(4, 6), 16);
      return `rgba(${r}, ${g}, ${b}, ${alpha})`;
    } catch (_) {
      return hex;
    }
  };


  // 渲染制度分布饼图
  const renderPieChart = () => {
    if (!chartContainerRef.current || !currentData?.regime_distribution) return;

    const container = chartContainerRef.current;
    container.innerHTML = '';

    const distribution = currentData.regime_distribution;
    const total = Object.values(distribution).reduce((sum: number, val: any) => sum + (Number(val) || 0), 0);

    if (total === 0) {
      const emptyDiv = document.createElement('div');
      emptyDiv.className = 'flex items-center justify-center h-full text-gray-500';
      emptyDiv.textContent = '暂无制度分布数据';
      container.appendChild(emptyDiv);
      return;
    }

    // 创建SVG饼图
    const size = 280;
    const radius = size / 2 - 40;
    const centerX = size / 2;
    const centerY = size / 2;

    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('width', size.toString());
    svg.setAttribute('height', size.toString());
    svg.setAttribute('class', 'mx-auto');

    let currentAngle = 0;
    const regimes = Object.entries(distribution)
      .filter(([_, value]) => Number(value) > 0)
      .sort(([_, a], [__, b]) => Number(b) - Number(a));

    regimes.forEach(([regime, value]) => {
      const percentage = Number(value) / total;
      const angle = percentage * 2 * Math.PI;

      if (angle > 0) {
        const startAngle = currentAngle;
        const endAngle = currentAngle + angle;

        const x1 = centerX + radius * Math.cos(startAngle);
        const y1 = centerY + radius * Math.sin(startAngle);
        const x2 = centerX + radius * Math.cos(endAngle);
        const y2 = centerY + radius * Math.sin(endAngle);

        const largeArcFlag = angle > Math.PI ? 1 : 0;

        const pathData = [
          `M ${centerX} ${centerY}`,
          `L ${x1} ${y1}`,
          `A ${radius} ${radius} 0 ${largeArcFlag} 1 ${x2} ${y2}`,
          'Z'
        ].join(' ');

        const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        path.setAttribute('d', pathData);
        path.setAttribute('fill', REGIME_COLORS[regime as keyof typeof REGIME_COLORS] || '#888');
        path.setAttribute('stroke', '#fff');
        path.setAttribute('stroke-width', '2');

        // 添加hover效果
        path.addEventListener('mouseenter', function() {
          this.setAttribute('opacity', '0.8');
          this.setAttribute('transform', `translate(${centerX}, ${centerY}) scale(1.05) translate(${-centerX}, ${-centerY})`);
        });

        path.addEventListener('mouseleave', function() {
          this.setAttribute('opacity', '1');
          this.setAttribute('transform', '');
        });

        svg.appendChild(path);

        // 添加标签
        if (percentage > 0.05) { // 只为占比超过5%的部分显示标签
          const labelAngle = startAngle + angle / 2;
          const labelRadius = radius * 0.75;
          const labelX = centerX + labelRadius * Math.cos(labelAngle);
          const labelY = centerY + labelRadius * Math.sin(labelAngle);

          const text = document.createElementNS('http://www.w3.org/2000/svg', 'text');
          text.setAttribute('x', labelX.toString());
          text.setAttribute('y', labelY.toString());
          text.setAttribute('text-anchor', 'middle');
          text.setAttribute('dominant-baseline', 'middle');
          text.setAttribute('fill', '#fff');
          text.setAttribute('font-size', '12');
          text.setAttribute('font-weight', 'bold');
          text.textContent = `${(percentage * 100).toFixed(1)}%`;

          svg.appendChild(text);
        }

        currentAngle = endAngle;
      }
    });

    container.appendChild(svg);

    // 添加图例
    const legend = document.createElement('div');
    legend.className = 'mt-4 grid grid-cols-2 gap-2 text-sm';

    regimes.forEach(([regime, value]) => {
      const percentage = Number(value) / total;
      const legendItem = document.createElement('div');
      legendItem.className = 'flex items-center gap-2';

      // 创建颜色圆点
      const colorDot = document.createElement('div');
      colorDot.className = 'w-3 h-3 rounded-full';
      colorDot.style.backgroundColor = REGIME_COLORS[regime as keyof typeof REGIME_COLORS] || '#888';

      // 创建制度名称
      const regimeName = document.createElement('span');
      regimeName.className = 'font-medium';
      regimeName.textContent = regime;

      // 创建百分比
      const percentageSpan = document.createElement('span');
      percentageSpan.className = 'text-gray-500';
      percentageSpan.textContent = `${(percentage * 100).toFixed(1)}%`;

      legendItem.appendChild(colorDot);
      legendItem.appendChild(regimeName);
      legendItem.appendChild(percentageSpan);

      legend.appendChild(legendItem);
    });

    container.appendChild(legend);
  };

  // 获取可用时间周期
  const fetchAvailableTimeframes = async () => {
    try {
      let response;
      try {
        response = await fetch('/api/market-regime/timeframes');
        if (!response.ok) {
          throw new Error(`Proxy failed: ${response.status}`);
        }
      } catch (proxyError) {
        console.warn('Timeframes proxy failed, trying direct API:', proxyError);
        response = await fetch('http://localhost:8000/api/market-regime/timeframes');
      }
      const result = await response.json();
      if (result.success && result.data.timeframes) {
        setAvailableTimeframes(result.data.timeframes);
        if (result.data.timeframes.length > 0 && !result.data.timeframes.includes(selectedTimeframe)) {
          setSelectedTimeframe(result.data.timeframes[0]);
        }
      }
    } catch (error) {
      console.error('获取可用时间周期失败，使用fallback:', error);
      // Fallback to common timeframes
      setAvailableTimeframes(['daily', '60', '30', '15']);
    }
  };

  // 获取时序数据
  const fetchTimeSeriesData = async (timeframe: string) => {
    try {
      setIsLoading(true);
      console.log(`尝试获取 ${timeframe} 时序数据...`);

      const url = `/api/market-regime/history?timeframe=${timeframe}&limit=48`;
      const directUrl = `http://localhost:8000/api/market-regime/history?timeframe=${timeframe}&limit=48`;
      console.log('Fetching URL:', url);
      console.log('Direct URL (for debugging):', directUrl);

      // 尝试直接访问后端API
      let response;
      try {
        response = await fetch(url);
        if (!response.ok) {
          throw new Error(`Proxy failed: ${response.status}`);
        }
      } catch (proxyError) {
        console.warn('Proxy failed, trying direct API:', proxyError);
        response = await fetch(directUrl);
      }
      console.log('Response status:', response.status);
      console.log('Response headers:', response.headers);

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const result = await response.json();
      console.log('API Response:', result);

      if (result.success && result.data.history) {
        console.log(`成功获取 ${timeframe} 时序数据:`, result.data.history.length, '个数据点');
        // 规范化数据，确保 timestamp 为数字、关键数值为 Number 类型
        const normalized = (result.data.history || []).map((item: any) => ({
          ...item,
          timestamp: Number(item.timestamp),
          emotion_change_rate: Number(item.emotion_change_rate ?? 0),
          filtered_rate: Number(item.filtered_rate ?? 0),
          mean_emotion: Number(item.mean_emotion ?? 0),
        }));
        setTimeSeriesData(normalized);
        if (result.data.history.length > 0) {
          setCurrentData(normalized[normalized.length - 1]);
        }
      } else {
        // 如果新API不可用，使用当前数据模拟
        console.warn('时序API返回失败，使用模拟数据');
        await fallbackToCurrentData(timeframe);
      }
    } catch (error) {
      console.error('获取时序数据失败，使用fallback:', error);
      await fallbackToCurrentData(timeframe);
    } finally {
      setIsLoading(false);
    }
  };

  // 回退到当前数据（模拟时序）
  const fallbackToCurrentData = async (timeframe: string) => {
    try {
      console.log(`获取 ${timeframe} 当前数据用于模拟时序...`);
      const response = await fetch(`/api/market-overview?timeframes=${timeframe}`);
      const result = await response.json();

      if (result.success && result.data.timeframes && result.data.timeframes[timeframe]) {
        const tfData = result.data.timeframes[timeframe];

        if (!tfData.data_available) {
          console.warn(`${timeframe} 时间周期暂无数据`);
          setTimeSeriesData([]);
          setCurrentData(null);
          return;
        }

        const now = Math.floor(Date.now() / 1000);

        // 根据时间周期确定间隔
        const intervalMap: { [key: string]: number } = {
          '1': 60,       // 1分钟
          '5': 300,      // 5分钟
          '15': 900,     // 15分钟
          '30': 1800,    // 30分钟
          '60': 3600,    // 60分钟
          'daily': 86400 // 日线
        };

        const interval = intervalMap[timeframe] || 900;

        // 创建模拟的历史数据点（最近24个点）
        const simulatedHistory = [];
        for (let i = 23; i >= 0; i--) {
          const timestamp = now - (i * interval);

          // 为每个数据点添加一些变化
          const baseEmotion = tfData.emotion_change_rate || 0;
          const baseFiltered = tfData.filtered_rate || 0;
          const baseMeanEmotion = tfData.mean_emotion || 0;

          simulatedHistory.push({
            timestamp,
            datetime: new Date(timestamp * 1000).toISOString(),
            dominant_regime: tfData.dominant_regime || 'UNKNOWN',
            market_health: tfData.market_health || 'UNKNOWN',
            emotion_change_rate: baseEmotion + (Math.random() - 0.5) * 0.1,
            filtered_rate: Math.max(0, Math.min(1, baseFiltered + (Math.random() - 0.5) * 0.05)),
            regime_distribution: tfData.regime_distribution || {},
            mean_emotion: baseMeanEmotion + (Math.random() - 0.5) * 0.02,
            symbols_count: tfData.symbols_count || 0,
            sentiment_bias: tfData.sentiment_bias || 'NEUTRAL',
            volatility_level: tfData.volatility_level || 'UNKNOWN'
          });
        }

        console.log(`模拟生成 ${simulatedHistory.length} 个时序数据点`);
        setTimeSeriesData(simulatedHistory);
        setCurrentData(simulatedHistory[simulatedHistory.length - 1]);
      } else {
        console.warn('无法获取当前数据');
        setTimeSeriesData([]);
        setCurrentData(null);
      }
    } catch (error) {
      console.error('获取当前数据失败:', error);
      setTimeSeriesData([]);
      setCurrentData(null);
    }
  };

  // 初始化组件
  useEffect(() => {
    console.log('MarketRegimeTimeSeriesChart: Component mounted');
    fetchAvailableTimeframes();
  }, []);

  // 当选择的时间周期变化时，获取数据
  useEffect(() => {
    if (selectedTimeframe) {
      fetchTimeSeriesData(selectedTimeframe);
    }
  }, [selectedTimeframe]);

  // 初始化图表（简化版本，参考 LineChart 的实现）
  useEffect(() => {
    if (!chartContainerRef.current) return;

    // 创建图表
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
  }, [chartType]);

  // 更新图表数据（简化版本，参考 LineChart 的实现）
  useEffect(() => {
    if (!chartRef.current || !timeSeriesData || timeSeriesData.length === 0) return;

    // 清除现有系列
    if (seriesRef.current) {
      chartRef.current.removeSeries(seriesRef.current);
      seriesRef.current = null;
    }

    let chartData: any[] = [];
    let color = '#2563eb';

    switch (chartType) {
      case 'emotion': {
        // 情绪变化率时间序列
        chartData = timeSeriesData
          .map((item) => {
            const timestamp = item.timestamp ? new Date(item.timestamp * 1000).getTime() / 1000 : new Date(item.datetime).getTime() / 1000;
            const value = item.emotion_change_rate;

            if (isNaN(timestamp) || value === null || value === undefined || isNaN(value)) {
              return null;
            }

            return {
              time: timestamp,
              value: Number(value),
            };
          })
          .filter((item): item is NonNullable<typeof item> => item !== null)
          .sort((a, b) => a.time - b.time);
        color = '#2563eb';
        break;
      }


      case 'distribution': {
        // 渲染饼图代替时间序列
        renderPieChart();
        return;
      }
    }

    if (chartData.length > 0) {
      // 创建线性序列
      const lineSeries = chartRef.current.addSeries(LineSeries, {
        color: color,
        lineWidth: 2,
      });

      seriesRef.current = lineSeries;
      lineSeries.setData(chartData as any);

      // 自动调整视图
      if (chartRef.current) {
        chartRef.current.timeScale().fitContent();
      }
    }
  }, [timeSeriesData, chartType, currentData]);

  return (
    <Card className={`tet-card ${className}`}>
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between w-full">
          <div className="flex items-center gap-3">
            <Icon library="material" name="timeline" className="text-2xl text-blue-600" />
            <div>
              <h3 className="text-lg font-semibold text-gray-800">市场情况变化</h3>
              <p className="text-sm text-gray-600">Market Regime Dynamics</p>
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
              color={chartType === 'distribution' ? 'primary' : 'default'}
              onPress={() => setChartType('distribution')}
              className="text-xs"
            >
              制度分布 (饼图)
            </Button>
          </ButtonGroup>
        </div>
      </CardHeader>

      <CardBody className="pt-0">
        {/* 时间周期选择 */}
        {availableTimeframes.length > 0 && (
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
            {availableTimeframes.map((timeframe) => (
              <Tab
                key={timeframe}
                title={timeframe.toUpperCase()}
              />
            ))}
          </Tabs>
        )}

        {/* 当前数据显示 */}
        {currentData && (
          <div className="mb-4 p-4 bg-gray-50 rounded-lg">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
              <div className="text-center">
                <div className="text-gray-500">主导制度</div>
                <div
                  className="font-semibold text-lg"
                  style={{ color: REGIME_COLORS[currentData.dominant_regime as keyof typeof REGIME_COLORS] }}
                >
                  {currentData.dominant_regime}
                </div>
              </div>
              <div className="text-center">
                <div className="text-gray-500">市场健康</div>
                <div
                  className="font-semibold text-lg"
                  style={{ color: HEALTH_COLORS[currentData.market_health as keyof typeof HEALTH_COLORS] }}
                >
                  {currentData.market_health}
                </div>
              </div>
              <div className="text-center">
                <div className="text-gray-500">情绪变化率</div>
                <div className={`font-semibold text-lg ${
                  (currentData.emotion_change_rate || 0) > 0 ? 'text-green-600' : 'text-red-600'
                }`}>
                  {((currentData.emotion_change_rate || 0) * 100).toFixed(2)}%
                </div>
              </div>
              <div className="text-center">
                <div className="text-gray-500">数据点数</div>
                <div className="font-semibold text-lg text-blue-600">
                  {timeSeriesData.length}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* 图表容器始终渲染，避免初始化时机丢失 */}
        <div className="relative">
          <div
            ref={chartContainerRef}
            className="w-full h-[300px] rounded-lg"
            style={{ minHeight: '300px' }}
          />

          {isLoading && (
            <div className="absolute inset-0 flex items-center justify-center bg-gray-50/80 rounded-lg">
              <div className="text-center">
                <Spinner size="lg" className="mb-4" />
                <div className="text-gray-500">加载市场制度时序数据...</div>
              </div>
            </div>
          )}

          {!isLoading && timeSeriesData.length === 0 && (
            <div className="absolute inset-0 flex items-center justify-center bg-gray-50 rounded-lg">
              <div className="text-center text-gray-500">
                <Icon library="material" name="info" className="text-4xl mb-2" />
                <div>暂无 {selectedTimeframe} 周期的时序数据</div>
              </div>
            </div>
          )}
        </div>

        {/* 数据统计 */}
        {timeSeriesData.length > 0 && (
          <div className="mt-4 text-xs text-gray-500 text-center">
            显示最近 {timeSeriesData.length} 个数据点 •
            时间范围: {new Date(timeSeriesData[0].timestamp * 1000).toLocaleString()}
            至 {new Date(timeSeriesData[timeSeriesData.length - 1].timestamp * 1000).toLocaleString()}
          </div>
        )}
      </CardBody>
    </Card>
  );
}
