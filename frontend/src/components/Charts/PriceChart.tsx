import React, { useEffect, useRef, useState } from 'react';
import { createChart, ColorType, CandlestickSeries, LineSeries } from 'lightweight-charts';
import type { IChartApi, ISeriesApi } from 'lightweight-charts';
import { Button, ButtonGroup } from '@nextui-org/react';
import type { PriceHistoryItem } from '../../types';

interface PriceChartProps {
  data: PriceHistoryItem[];
  height?: number;
  signalData?: any[]; // 用于时间轴对齐
}

export function PriceChart({ data, height = 200, signalData }: PriceChartProps) {
  const chartContainerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const candlestickSeriesRef = useRef<ISeriesApi<'Candlestick'> | null>(null);
  const lineSeriesRef = useRef<ISeriesApi<'Line'> | null>(null);
  const [chartType, setChartType] = useState<'candlestick' | 'line'>('candlestick');

  useEffect(() => {
    if (!chartContainerRef.current) return;

    // 创建图表
    const chart = createChart(chartContainerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: 'transparent' },
        textColor: '#333',
      },
      width: chartContainerRef.current.clientWidth,
      height: height,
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

    // 创建K线序列
    const candlestickSeries = chart.addSeries(CandlestickSeries, {
      upColor: '#26a69a',
      downColor: '#ef5350',
      borderVisible: false,
      wickUpColor: '#26a69a',
      wickDownColor: '#ef5350',
      visible: chartType === 'candlestick',
    });

    // 创建折线序列
    const lineSeries = chart.addSeries(LineSeries, {
      color: '#2563eb',
      lineWidth: 2,
      visible: chartType === 'line',
    });

    candlestickSeriesRef.current = candlestickSeries;
    lineSeriesRef.current = lineSeries;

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
        candlestickSeriesRef.current = null;
        lineSeriesRef.current = null;
      }
    };
  }, [height, chartType]);

  useEffect(() => {
    if ((!candlestickSeriesRef.current && !lineSeriesRef.current) || !data || data.length === 0) return;

    // 转换K线数据格式
    const candlestickData = data
      .map(item => {
        const timestamp = new Date(item.timestamp).getTime() / 1000;

        // 转换数据类型
        const open = parseFloat(String(item.open));
        const high = parseFloat(String(item.high));
        const low = parseFloat(String(item.low));
        const close = parseFloat(String(item.close));

        // 验证数据有效性
        if (isNaN(timestamp) || isNaN(open) || isNaN(high) || isNaN(low) || isNaN(close)) {
          return null;
        }

        return {
          time: timestamp,
          open,
          high,
          low,
          close,
        };
      })
      .filter((item): item is NonNullable<typeof item> => item !== null)
      .sort((a, b) => a.time - b.time);

    // 转换折线数据格式(使用收盘价)
    const lineData = candlestickData.map(item => ({
      time: item.time,
      value: item.close,
    }));

    // 如果有signalData，使用相同的时间范围进行对齐
    let filteredData = candlestickData;
    let filteredLineData = lineData;

    if (signalData && signalData.length > 0) {
      const signalTimes = signalData
        .map(item => new Date(item.timestamp).getTime() / 1000)
        .sort((a, b) => a - b);

      const minTime = Math.min(...signalTimes);
      const maxTime = Math.max(...signalTimes);

      filteredData = candlestickData.filter(item => item.time >= minTime && item.time <= maxTime);
      filteredLineData = lineData.filter(item => item.time >= minTime && item.time <= maxTime);
    }

    if (filteredData.length > 0) {
      if (candlestickSeriesRef.current) {
        candlestickSeriesRef.current.setData(filteredData as any);
      }
      if (lineSeriesRef.current) {
        lineSeriesRef.current.setData(filteredLineData as any);
      }

      // 自动调整视图到数据范围
      if (chartRef.current) {
        chartRef.current.timeScale().fitContent();
      }
    }
  }, [data, signalData, chartType]);

  // 切换图表类型
  const handleChartTypeChange = (type: 'candlestick' | 'line') => {
    setChartType(type);

    if (candlestickSeriesRef.current && lineSeriesRef.current) {
      candlestickSeriesRef.current.applyOptions({ visible: type === 'candlestick' });
      lineSeriesRef.current.applyOptions({ visible: type === 'line' });
    }
  };

  return (
    <div className="w-full">
      {/* 图表类型切换按钮 */}
      <div className="flex justify-center mb-2">
        <ButtonGroup size="sm" variant="bordered">
          <Button
            color={chartType === 'candlestick' ? 'primary' : 'default'}
            onPress={() => handleChartTypeChange('candlestick')}
            className="text-xs"
          >
            K线
          </Button>
          <Button
            color={chartType === 'line' ? 'primary' : 'default'}
            onPress={() => handleChartTypeChange('line')}
            className="text-xs"
          >
            折线
          </Button>
        </ButtonGroup>
      </div>

      <div
        ref={chartContainerRef}
        className="w-full"
        style={{ height: `${height}px` }}
      />
    </div>
  );
}
