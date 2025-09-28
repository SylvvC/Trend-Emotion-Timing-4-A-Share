import React, { useEffect, useRef } from 'react';
import { createChart, ColorType, LineSeries } from 'lightweight-charts';
import type { IChartApi, ISeriesApi } from 'lightweight-charts';

interface LineChartProps {
  data: any[];
  dataKey: string;
  color?: string;
  label?: string;
  height?: number;
  startTime?: number;
  endTime?: number;
}

export function LineChart({
  data,
  dataKey,
  color = '#2563eb',
  label = '',
  height = 180,
  startTime,
  endTime,
}: LineChartProps) {
  const chartContainerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const seriesRef = useRef<ISeriesApi<'Line'> | null>(null);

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

    // 创建线性序列
    const lineSeries = chart.addSeries(LineSeries, {
      color: color,
      lineWidth: 2,
    });

    seriesRef.current = lineSeries;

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
  }, [color, height]);

  useEffect(() => {
    if (!seriesRef.current || !data || data.length === 0) return;

    // 转换数据格式
    const chartData = data
      .map(item => {
        const timestamp = new Date(item.timestamp).getTime() / 1000;
        const value = item[dataKey];

        // 验证数据有效性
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

    if (chartData.length > 0) {
      seriesRef.current.setData(chartData as any);

      // 自动调整/对齐视图范围
      if (chartRef.current) {
        const lastTime = chartData[chartData.length - 1].time as any;
        if (startTime) {
          chartRef.current.timeScale().setVisibleRange({
            from: startTime as any,
            to: (endTime ?? lastTime) as any,
          } as any);
        } else {
          chartRef.current.timeScale().fitContent();
        }
      }
    }
  }, [data, dataKey, startTime, endTime]);

  return (
    <div className="w-full">
      {label && (
        <div className="text-sm text-gray-600 mb-2 text-center">
          {label}
        </div>
      )}
      <div
        ref={chartContainerRef}
        className="w-full"
        style={{ height: `${height}px` }}
      />
    </div>
  );
}
