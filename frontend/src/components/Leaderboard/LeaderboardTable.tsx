import React from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Table,
  TableHeader,
  TableColumn,
  TableBody,
  TableRow,
  TableCell,
  Chip,
  Tooltip,
  Button
} from '@nextui-org/react';
import type { LeaderboardItem } from '../../types';

interface LeaderboardTableProps {
  data: LeaderboardItem[];
  isLoading?: boolean;
}

export function LeaderboardTable({ data, isLoading }: LeaderboardTableProps) {
  const navigate = useNavigate();

  const getSignalColor = (signalType: string) => {
    if (signalType.includes('BUY')) return 'success';
    if (signalType.includes('SELL')) return 'danger';
    return 'default';
  };

  const handleSymbolClick = (symbol: string) => {
    navigate(`/symbol/${encodeURIComponent(symbol)}`);
  };

  const formatPrice = (price: number) => {
    return `$${price.toFixed(6)}`;
  };

  const truncateText = (text: string, maxLength: number = 25) => {
    if (text.length <= maxLength) return text;
    return text.substring(0, maxLength) + '...';
  };

  if (isLoading) {
    return (
      <div className="space-y-4">
        {/* 加载状态的表格骨架 */}
        <Table
          aria-label="加载中的榜单"
          className="min-h-[400px]"
          classNames={{
            wrapper: 'shadow-none rounded-none bg-transparent',
            table: 'rounded-none',
            thead: 'bg-transparent',
            tbody: 'bg-transparent',
          }}
        >
          <TableHeader>
            <TableColumn>排名</TableColumn>
            <TableColumn>交易对</TableColumn>
            <TableColumn>信号类型</TableColumn>
            <TableColumn>信号强度</TableColumn>
            <TableColumn>当前价格</TableColumn>
            <TableColumn>变化率</TableColumn>
            <TableColumn>时间</TableColumn>
            <TableColumn>操作</TableColumn>
          </TableHeader>
          <TableBody>
            {Array.from({ length: 5 }).map((_, index) => (
              <TableRow key={index}>
                <TableCell>
                  <div className="animate-pulse bg-gray-200 h-4 w-8 rounded"></div>
                </TableCell>
                <TableCell>
                  <div className="animate-pulse bg-gray-200 h-4 w-20 rounded"></div>
                </TableCell>
                <TableCell>
                  <div className="animate-pulse bg-gray-200 h-6 w-16 rounded-full"></div>
                </TableCell>
                <TableCell>
                  <div className="animate-pulse bg-gray-200 h-4 w-12 rounded"></div>
                </TableCell>
                <TableCell>
                  <div className="animate-pulse bg-gray-200 h-4 w-16 rounded"></div>
                </TableCell>
                <TableCell>
                  <div className="animate-pulse bg-gray-200 h-4 w-12 rounded"></div>
                </TableCell>
                <TableCell>
                  <div className="animate-pulse bg-gray-200 h-4 w-20 rounded"></div>
                </TableCell>
                <TableCell>
                  <div className="animate-pulse bg-gray-200 h-8 w-12 rounded"></div>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>

        <div className="text-center">
          <div className="animate-pulse text-gray-500">正在加载信号数据...</div>
        </div>
      </div>
    );
  }

  if (data.length === 0) {
    return (
      <div className="text-center p-8 text-gray-500">
        暂无数据
      </div>
    );
  }

  return (
    <Table
      aria-label="信号榜单"
      classNames={{
        wrapper: 'shadow-none rounded-none bg-transparent',
        table: 'rounded-none',
        thead: 'bg-transparent',
        tbody: 'bg-transparent',
      }}
    >
      <TableHeader>
        <TableColumn>排名</TableColumn>
        <TableColumn>交易对</TableColumn>
        <TableColumn>时机指标</TableColumn>
        <TableColumn>锚定趋势</TableColumn>
        <TableColumn>情绪指数</TableColumn>
        <TableColumn>信号类型</TableColumn>
        <TableColumn>价格</TableColumn>
        <TableColumn>说明</TableColumn>
      </TableHeader>
      <TableBody>
        {data.map((item) => (
          <TableRow key={`${item.symbol}-${item.rank}`}>
            <TableCell>
              <span className="rank-gradient text-lg font-bold">
                #{item.rank}
              </span>
            </TableCell>
            <TableCell>
              <Button
                variant="light"
                color="primary"
                size="sm"
                className="font-bold text-gray-800 hover:text-blue-600 min-w-0 h-auto p-1"
                onPress={() => handleSymbolClick(item.symbol)}
              >
                {item.symbol} <i className="material-icons-outlined align-middle text-gray-500">stacked_line_chart</i>
              </Button>
            </TableCell>
            <TableCell>
              <span className="tet-timing font-mono">
                {(item.timing_indicator || item.score).toFixed(3)}
              </span>
            </TableCell>
            <TableCell>
              <span className="tet-trend font-mono">
                {item.anchored_trend.toFixed(3)}
              </span>
            </TableCell>
            <TableCell>
              <span className="tet-emotion font-mono">
                {item.emotion_index.toFixed(3)}
              </span>
            </TableCell>
            <TableCell>
              <Chip
                color={getSignalColor(item.signal_type)}
                variant="solid"
                size="sm"
              >
                {item.signal_type}
              </Chip>
            </TableCell>
            <TableCell>
              <span className="font-mono">
                {formatPrice(item.price)}
              </span>
            </TableCell>
            <TableCell>
              {item.explanation ? (
                <Tooltip
                  content={item.explanation}
                  className="max-w-md"
                >
                  <span className="cursor-help text-blue-600 hover:text-blue-800">
                    {truncateText(item.explanation)}
                  </span>
                </Tooltip>
              ) : (
                <span className="text-gray-400">无说明</span>
              )}
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
