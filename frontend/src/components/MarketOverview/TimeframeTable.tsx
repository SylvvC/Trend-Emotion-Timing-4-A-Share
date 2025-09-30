import React from 'react';
import {
  Card,
  CardBody,
  CardHeader,
  Table,
  TableHeader,
  TableColumn,
  TableBody,
  TableRow,
  TableCell,
  Chip
} from '@nextui-org/react';
import type { MarketOverview } from '../../types';

interface TimeframeTableProps {
  marketOverview: MarketOverview;
}

const timeframeDisplayMap: Record<string, string> = {
  '15m': '15分钟',
  '30m': '30分钟',
  '1h': '1小时',
  '2h': '2小时',
  '4h': '4小时',
  '1d': '日线',
  '1D': '日线',  // 支持大写格式
};

export function TimeframeTable({ marketOverview }: TimeframeTableProps) {
  const { timeframes } = marketOverview;

  // 过滤出有数据的时间周期（symbols_count > 0 或有任何可用数据）
  const availableTimeframes = React.useMemo(() => {
    return Object.entries(timeframes).filter(([_, data]) => {
      // 有标的数量，或者有制度数据，或者有情绪数据
      return (data.symbols_count && data.symbols_count > 0) ||
             data.regime_data_available ||
             data.emotion_data_available;
    });
  }, [timeframes]);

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

  const getDataStatusDisplay = (regimeAvailable: boolean, emotionAvailable: boolean) => {
    if (regimeAvailable && emotionAvailable) {
      return { text: '✅ 完整', color: 'success' as const };
    } else if (regimeAvailable || emotionAvailable) {
      return { text: '⚠️ 部分', color: 'warning' as const };
    } else {
      return { text: '❌ 缺失', color: 'danger' as const };
    }
  };

  return (
    <Card className="tet-card">
      <CardHeader className="pb-3">
        <h4 className="text-lg font-semibold">⏱️ 多时间框架制度分布</h4>
      </CardHeader>
      <CardBody className="pt-0">
        <Table
          aria-label="时间框架制度分布"
          classNames={{
            wrapper: 'shadow-none rounded-none bg-transparent',
            table: 'rounded-none',
            thead: 'bg-transparent',
            tbody: 'bg-transparent',
          }}
        >
          <TableHeader>
            <TableColumn>时间框架</TableColumn>
            <TableColumn>主导制度</TableColumn>
            <TableColumn>健康度</TableColumn>
            <TableColumn>情绪偏向</TableColumn>
            <TableColumn>标的数</TableColumn>
            <TableColumn>信号数</TableColumn>
            <TableColumn>数据状态</TableColumn>
          </TableHeader>
          <TableBody emptyContent="暂无时间周期数据">
            {availableTimeframes.map(([timeframe, data]) => {
              const totalSignals = (data.buy_signals || 0) + (data.sell_signals || 0) + (data.neutral_signals || 0);
              const dataStatus = getDataStatusDisplay(
                data.regime_data_available || false,
                data.emotion_data_available || false
              );

              return (
                <TableRow key={timeframe}>
                  <TableCell>
                    <span className="font-semibold">
                      {timeframeDisplayMap[timeframe] || timeframe.toUpperCase()}
                    </span>
                  </TableCell>
                  <TableCell>
                    <Chip
                      color={getRegimeColor(data.dominant_regime)}
                      variant="solid"
                      size="sm"
                    >
                      {data.dominant_regime}
                    </Chip>
                  </TableCell>
                  <TableCell>
                    <Chip
                      color={getHealthColor(data.market_health)}
                      variant="solid"
                      size="sm"
                    >
                      {data.market_health}
                    </Chip>
                  </TableCell>
                  <TableCell>
                    <Chip
                      color={getSentimentColor(data.sentiment_bias)}
                      variant="solid"
                      size="sm"
                    >
                      {data.sentiment_bias}
                    </Chip>
                  </TableCell>
                  <TableCell>{data.symbols_count || 0}</TableCell>
                  <TableCell>
                    <div className="flex gap-1 font-mono text-sm">
                      <span className="text-green-600">{data.buy_signals || 0}</span>
                      <span>/</span>
                      <span className="text-red-600">{data.sell_signals || 0}</span>
                      <span>/</span>
                      <span className="text-gray-500">{data.neutral_signals || 0}</span>
                    </div>
                  </TableCell>
                  <TableCell>
                    <Chip
                      color={dataStatus.color}
                      variant="flat"
                      size="sm"
                    >
                      {dataStatus.text}
                    </Chip>
                  </TableCell>
                </TableRow>
              );
            })}
          </TableBody>
        </Table>
      </CardBody>
    </Card>
  );
}
