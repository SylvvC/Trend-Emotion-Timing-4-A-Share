import React from 'react';
import {
  Table,
  TableHeader,
  TableBody,
  TableColumn,
  TableRow,
  TableCell,
  Chip,
} from '@nextui-org/react';
import { CollapsibleSection } from '../UI/CollapsibleSection';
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
      <CollapsibleSection
        title={<h2 className="text-xl font-semibold text-gray-700">📊 持仓量排行榜</h2>}
        headerClassName="bg-gradient-to-r from-blue-50 to-cyan-50"
        bodyClassName="p-6"
      >
        <div className="space-y-4">
          <Table aria-label="加载中的持仓量排行榜">
            <TableHeader>
              <TableColumn>排名</TableColumn>
              <TableColumn>交易对</TableColumn>
              <TableColumn>持仓量</TableColumn>
              <TableColumn>换手率</TableColumn>
              <TableColumn>15m</TableColumn>
              <TableColumn>1h</TableColumn>
              <TableColumn>4h</TableColumn>
              <TableColumn>24h</TableColumn>
              <TableColumn>价格</TableColumn>
            </TableHeader>
            <TableBody>
              {Array.from({ length: 6 }).map((_, index) => (
                <TableRow key={index}>
                  <TableCell>
                    <div className="animate-pulse bg-gray-200 h-4 w-8 rounded" />
                  </TableCell>
                  <TableCell>
                    <div className="animate-pulse bg-gray-200 h-4 w-20 rounded" />
                  </TableCell>
                  <TableCell>
                    <div className="animate-pulse bg-gray-200 h-4 w-20 rounded" />
                  </TableCell>
                  <TableCell>
                    <div className="animate-pulse bg-gray-200 h-6 w-16 rounded-full" />
                  </TableCell>
                  <TableCell>
                    <div className="animate-pulse bg-gray-200 h-4 w-12 rounded" />
                  </TableCell>
                  <TableCell>
                    <div className="animate-pulse bg-gray-200 h-4 w-12 rounded" />
                  </TableCell>
                  <TableCell>
                    <div className="animate-pulse bg-gray-200 h-4 w-12 rounded" />
                  </TableCell>
                  <TableCell>
                    <div className="animate-pulse bg-gray-200 h-4 w-12 rounded" />
                  </TableCell>
                  <TableCell>
                    <div className="animate-pulse bg-gray-200 h-4 w-16 rounded" />
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>

          <div className="text-center">
            <div className="animate-pulse text-gray-500">正在加载持仓量数据...</div>
          </div>
        </div>
      </CollapsibleSection>
    );
  }

  return (
    <CollapsibleSection
      title={
        <h2 className="text-xl font-semibold flex items-center gap-2">
          📊 持仓量排行榜 - IO变化详情
        </h2>
      }
      headerClassName="bg-gradient-to-r from-blue-50 to-blue-100 text-blue-700 rounded-t-2xl"
      bodyClassName="p-0"
    >
      <div className="overflow-x-auto">
        <Table
          aria-label="持仓量与IO变化率榜单"
          className="min-h-[400px]"
          classNames={{
            wrapper: 'rounded-none shadow-none',
            th: 'bg-gray-100 text-gray-700 font-semibold text-xs',
            td: 'border-b border-gray-100 text-sm',
          }}
        >
          <TableHeader>
            <TableColumn className="min-w-[60px]">排名</TableColumn>
            <TableColumn className="min-w-[120px]">交易对</TableColumn>
            <TableColumn className="min-w-[120px]">持仓量</TableColumn>
            <TableColumn className="min-w-[100px]">换手率(24h)</TableColumn>
            <TableColumn className="min-w-[90px]">
              <div className="flex flex-col gap-0.5">
                <span>IO涨跌</span>
                <span className="text-xs text-gray-500">(15m)</span>
              </div>
            </TableColumn>
            <TableColumn className="min-w-[90px]">
              <div className="flex flex-col gap-0.5">
                <span>IO涨跌</span>
                <span className="text-xs text-gray-500">(1h)</span>
              </div>
            </TableColumn>
            <TableColumn className="min-w-[90px]">
              <div className="flex flex-col gap-0.5">
                <span>IO涨跌</span>
                <span className="text-xs text-gray-500">(4h)</span>
              </div>
            </TableColumn>
            <TableColumn className="min-w-[90px]">
              <div className="flex flex-col gap-0.5">
                <span>IO涨跌</span>
                <span className="text-xs text-gray-500">(24h)</span>
              </div>
            </TableColumn>
            <TableColumn className="min-w-[120px]">当前价格</TableColumn>
          </TableHeader>
          <TableBody>
            {openInterestData.map((item: OpenInterestRankingItem) => (
              <TableRow key={item.symbol} className="hover:bg-gray-50">
                <TableCell>
                  <div className="flex items-center gap-2">
                    <div
                      className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold text-white ${
                        item.rank <= 3
                          ? 'bg-gradient-to-r from-yellow-400 to-yellow-600'
                          : item.rank <= 10
                          ? 'bg-gradient-to-r from-gray-400 to-gray-600'
                          : 'bg-gradient-to-r from-blue-400 to-blue-600'
                      }`}
                    >
                      {item.rank}
                    </div>
                  </div>
                </TableCell>
                <TableCell>
                  <div className="font-mono font-semibold text-gray-900">{item.symbol}</div>
                </TableCell>
                <TableCell>
                  <div className="text-blue-600 font-semibold">${formatVolume(item.open_interest)}</div>
                </TableCell>
                <TableCell>
                  <Chip
                    color={item.turnover_24h >= 3 ? 'danger' : item.turnover_24h >= 2 ? 'warning' : 'success'}
                    variant="flat"
                    size="sm"
                  >
                    {formatNumber(item.turnover_24h, 2)}x
                  </Chip>
                </TableCell>
                <TableCell>
                  <Chip
                    color={item.io_15m > 0 ? 'success' : item.io_15m < 0 ? 'danger' : 'default'}
                    variant="dot"
                    size="sm"
                    className="font-semibold"
                  >
                    {item.io_15m > 0 ? '+' : ''}
                    {formatNumber(item.io_15m, 2)}%
                  </Chip>
                </TableCell>
                <TableCell>
                  <Chip
                    color={item.io_1h > 0 ? 'success' : item.io_1h < 0 ? 'danger' : 'default'}
                    variant="dot"
                    size="sm"
                    className="font-semibold"
                  >
                    {item.io_1h > 0 ? '+' : ''}
                    {formatNumber(item.io_1h, 2)}%
                  </Chip>
                </TableCell>
                <TableCell>
                  <Chip
                    color={item.io_4h > 0 ? 'success' : item.io_4h < 0 ? 'danger' : 'default'}
                    variant="dot"
                    size="sm"
                    className="font-semibold"
                  >
                    {item.io_4h > 0 ? '+' : ''}
                    {formatNumber(item.io_4h, 2)}%
                  </Chip>
                </TableCell>
                <TableCell>
                  <Chip
                    color={item.io_24h > 0 ? 'success' : item.io_24h < 0 ? 'danger' : 'default'}
                    variant="dot"
                    size="sm"
                    className="font-semibold"
                  >
                    {item.io_24h > 0 ? '+' : ''}
                    {formatNumber(item.io_24h, 2)}%
                  </Chip>
                </TableCell>
                <TableCell>
                  <div className="text-gray-700 font-mono text-sm">
                    ${formatNumber(item.current_price, 6)}
                  </div>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>

      {openInterestData.length === 0 && (
        <div className="text-center p-8 text-gray-500">暂无持仓量数据</div>
      )}

      {openInterestData.length > 0 && (
        <div className="p-4 bg-gray-50 border-t border-gray-200">
          <div className="flex items-center justify-between text-sm text-gray-600">
            <div className="flex items-center gap-4">
              <span>显示 {openInterestData.length} 个交易对</span>
              <span className="text-gray-400">|</span>
              <span className="text-xs">
                <span className="text-green-600">●</span> 上涨
                <span className="mx-2">·</span>
                <span className="text-red-600">●</span> 下跌
              </span>
            </div>
            <div className="text-xs text-gray-500">
              数据来源: volatility_monitor.py | 更新周期: 5分钟
            </div>
          </div>
        </div>
      )}
    </CollapsibleSection>
  );
}
