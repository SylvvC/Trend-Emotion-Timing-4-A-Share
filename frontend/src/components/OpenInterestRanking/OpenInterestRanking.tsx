import React from 'react';
import {
  Card,
  CardBody,
  CardHeader,
  Table,
  TableHeader,
  TableBody,
  TableColumn,
  TableRow,
  TableCell,
  Chip,
  Spinner
} from '@nextui-org/react';
import { useOpenInterestRanking } from '../../hooks/useApi';
import type { OpenInterestRankingItem } from '../../types';

interface OpenInterestRankingProps {
  limit?: number;
}

export function OpenInterestRanking({ limit = 50 }: OpenInterestRankingProps) {
  const { data: openInterestData = [], isLoading } = useOpenInterestRanking(limit);

  const getChangeColor = (change: number) => {
    if (change > 0) return 'text-green-600';
    if (change < 0) return 'text-red-600';
    return 'text-gray-600';
  };

  const getChangeChipColor = (change: number) => {
    if (change > 0) return 'success';
    if (change < 0) return 'danger';
    return 'default';
  };

  const formatNumber = (num: number, decimals: number = 2) => {
    return new Intl.NumberFormat('zh-CN', {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    }).format(num);
  };

  const formatVolume = (volume: number) => {
    if (volume >= 1e9) {
      return `${(volume / 1e9).toFixed(2)}B`;
    } else if (volume >= 1e6) {
      return `${(volume / 1e6).toFixed(2)}M`;
    } else if (volume >= 1e3) {
      return `${(volume / 1e3).toFixed(2)}K`;
    }
    return volume.toString();
  };

  if (isLoading) {
    return (
      <Card className="tet-card">
        <CardHeader className="bg-gradient-to-r from-blue-50 to-cyan-50">
          <h2 className="text-xl font-semibold text-gray-700">
            📊 持仓量排行榜
          </h2>
        </CardHeader>
        <CardBody className="p-6">
          <div className="space-y-4">
            {/* 加载状态的表格骨架 */}
            <Table aria-label="加载中的持仓量排行榜" className="min-h-[400px]">
              <TableHeader>
                <TableColumn>排名</TableColumn>
                <TableColumn>交易对</TableColumn>
                <TableColumn>持仓量(USDT)</TableColumn>
                <TableColumn>24h变化</TableColumn>
                <TableColumn>变化率</TableColumn>
                <TableColumn>市场份额</TableColumn>
                <TableColumn>更新时间</TableColumn>
              </TableHeader>
              <TableBody>
                {Array.from({ length: 6 }).map((_, index) => (
                  <TableRow key={index}>
                    <TableCell>
                      <div className="animate-pulse bg-gray-200 h-4 w-8 rounded"></div>
                    </TableCell>
                    <TableCell>
                      <div className="animate-pulse bg-gray-200 h-4 w-20 rounded"></div>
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
                      <div className="animate-pulse bg-gray-200 h-4 w-12 rounded"></div>
                    </TableCell>
                    <TableCell>
                      <div className="animate-pulse bg-gray-200 h-4 w-20 rounded"></div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>

            <div className="text-center">
              <div className="animate-pulse text-gray-500">正在加载持仓量数据...</div>
            </div>
          </div>
        </CardBody>
      </Card>
    );
  }

  return (
    <Card className="tet-card">
      <CardHeader className="bg-gradient-to-r from-blue-50 to-blue-100 text-blue-700 rounded-t-2xl">
        <h2 className="text-xl font-semibold flex items-center gap-2">
          📊 持仓量排行榜
        </h2>
      </CardHeader>
      <CardBody className="p-0">
        <Table
          aria-label="持仓量数据榜单"
          className="min-h-[400px]"
          classNames={{
            wrapper: "rounded-none shadow-none",
            th: "bg-gray-100 text-gray-700 font-semibold",
            td: "border-b border-gray-100"
          }}
        >
          <TableHeader>
            <TableColumn>排名</TableColumn>
            <TableColumn>交易对</TableColumn>
            <TableColumn>当前持仓量</TableColumn>
            <TableColumn>24H变化</TableColumn>
            <TableColumn>7D变化%</TableColumn>
            <TableColumn>资金费率</TableColumn>
            <TableColumn>多空比</TableColumn>
          </TableHeader>
          <TableBody>
            {openInterestData.map((item: OpenInterestItem) => (
              <TableRow key={item.symbol}>
                <TableCell>
                  <div className="flex items-center gap-2">
                    <div className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold text-white ${
                      item.rank <= 3 ? 'bg-gradient-to-r from-yellow-400 to-yellow-600' :
                      item.rank <= 10 ? 'bg-gradient-to-r from-gray-400 to-gray-600' :
                      'bg-gradient-to-r from-blue-400 to-blue-600'
                    }`}>
                      {item.rank}
                    </div>
                  </div>
                </TableCell>
                <TableCell>
                  <div className="font-mono font-semibold text-gray-900">
                    {item.symbol}
                  </div>
                </TableCell>
                <TableCell>
                  <div className="text-blue-600 font-semibold">
                    ${formatVolume(item.open_interest_current)}
                  </div>
                </TableCell>
                <TableCell>
                  <div className="flex flex-col gap-1">
                    <div className={`font-semibold ${getChangeColor(item.open_interest_24h_change_pct)}`}>
                      {item.open_interest_24h_change_pct > 0 ? '+' : ''}
                      {formatNumber(item.open_interest_24h_change_pct, 2)}%
                    </div>
                    <div className="text-xs text-gray-500">
                      ${formatVolume(Math.abs(item.open_interest_24h_change))}
                    </div>
                  </div>
                </TableCell>
                <TableCell>
                  <Chip
                    color={getChangeChipColor(item.open_interest_7d_change_pct)}
                    variant="flat"
                    size="sm"
                  >
                    {item.open_interest_7d_change_pct > 0 ? '+' : ''}
                    {formatNumber(item.open_interest_7d_change_pct, 2)}%
                  </Chip>
                </TableCell>
                <TableCell>
                  <div className={`font-semibold ${getChangeColor(item.funding_rate)}`}>
                    {item.funding_rate > 0 ? '+' : ''}{formatNumber(item.funding_rate * 100, 4)}%
                  </div>
                </TableCell>
                <TableCell>
                  <div className="flex items-center gap-2">
                    <div className="text-gray-700 font-semibold">
                      {formatNumber(item.long_short_ratio, 2)}
                    </div>
                    <div className="text-xs text-gray-500">
                      {item.long_short_ratio > 1 ? '多头' : '空头'}优势
                    </div>
                  </div>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>

        {openInterestData.length === 0 && (
          <div className="text-center p-8 text-gray-500">
            暂无持仓量数据
          </div>
        )}

        {openInterestData.length > 0 && (
          <div className="p-4 bg-gray-50 text-center text-sm text-gray-600">
            显示前 {openInterestData.length} 个交易对的持仓量数据
          </div>
        )}
      </CardBody>
    </Card>
  );
}