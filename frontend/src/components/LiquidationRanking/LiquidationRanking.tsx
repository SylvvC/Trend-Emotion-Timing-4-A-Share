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
import { useLiquidationRanking } from '../../hooks/useApi';
import type { LiquidationRankingItem } from '../../types';

interface LiquidationRankingProps {
  limit?: number;
}

export function LiquidationRanking({ limit = 50 }: LiquidationRankingProps) {
  const { data: liquidationData = [], isLoading } = useLiquidationRanking(limit);

  const getLiquidationTypeColor = (type: string) => {
    switch (type) {
      case 'long': return 'danger';
      case 'short': return 'success';
      case 'both': return 'warning';
      default: return 'default';
    }
  };

  const formatNumber = (num: number, decimals: number = 2) => {
    return new Intl.NumberFormat('zh-CN', {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    }).format(num);
  };

  const formatVolume = (volume: number) => {
    if (volume >= 1e6) {
      return `${(volume / 1e6).toFixed(2)}M`;
    } else if (volume >= 1e3) {
      return `${(volume / 1e3).toFixed(2)}K`;
    }
    return volume.toString();
  };

  if (isLoading) {
    return (
      <Card className="tet-card">
        <CardHeader className="bg-gradient-to-r from-red-50 to-orange-50">
          <h2 className="text-xl font-semibold text-gray-700">
            💥 爆仓排行榜
          </h2>
        </CardHeader>
        <CardBody className="p-6">
          <div className="space-y-4">
            {/* 加载状态的表格骨架 */}
            <Table aria-label="加载中的爆仓排行榜" className="min-h-[400px]">
              <TableHeader>
                <TableColumn>排名</TableColumn>
                <TableColumn>交易对</TableColumn>
                <TableColumn>爆仓类型</TableColumn>
                <TableColumn>爆仓金额(USDT)</TableColumn>
                <TableColumn>爆仓价格</TableColumn>
                <TableColumn>24h爆仓量</TableColumn>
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
                      <div className="animate-pulse bg-gray-200 h-6 w-16 rounded-full"></div>
                    </TableCell>
                    <TableCell>
                      <div className="animate-pulse bg-gray-200 h-4 w-16 rounded"></div>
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
                  </TableRow>
                ))}
              </TableBody>
            </Table>

            <div className="text-center">
              <div className="animate-pulse text-gray-500">正在加载爆仓数据...</div>
            </div>
          </div>
        </CardBody>
      </Card>
    );
  }

  return (
    <Card className="tet-card">
      <CardHeader className="bg-gradient-to-r from-red-50 to-red-100 text-red-700 rounded-t-2xl">
        <h2 className="text-xl font-semibold flex items-center gap-2">
          💥 爆仓榜单 (24H)
        </h2>
      </CardHeader>
      <CardBody className="p-0">
        <Table
          aria-label="爆仓数据榜单"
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
            <TableColumn>爆仓量(24H)</TableColumn>
            <TableColumn>爆仓次数</TableColumn>
            <TableColumn>平均金额</TableColumn>
            <TableColumn>类型</TableColumn>
            <TableColumn>价格影响</TableColumn>
          </TableHeader>
          <TableBody>
            {liquidationData.map((item: LiquidationRankingItem) => (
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
                  <div className="text-red-600 font-semibold">
                    ${formatVolume(item.liquidation_volume_24h)}
                  </div>
                </TableCell>
                <TableCell>
                  <div className="text-gray-700">
                    {item.liquidation_count_24h}
                  </div>
                </TableCell>
                <TableCell>
                  <div className="text-gray-700">
                    ${formatNumber(item.avg_liquidation_amount)}
                  </div>
                </TableCell>
                <TableCell>
                  <Chip
                    color={getLiquidationTypeColor(item.liquidation_type)}
                    variant="flat"
                    size="sm"
                  >
                    {item.liquidation_type}
                  </Chip>
                </TableCell>
                <TableCell>
                  <div className={`font-semibold ${
                    item.price_impact > 0 ? 'text-red-500' : 'text-green-500'
                  }`}>
                    {item.price_impact > 0 ? '+' : ''}{formatNumber(item.price_impact * 100, 2)}%
                  </div>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>

        {liquidationData.length === 0 && (
          <div className="text-center p-8 text-gray-500">
            暂无爆仓数据
          </div>
        )}

        {liquidationData.length > 0 && (
          <div className="p-4 bg-gray-50 text-center text-sm text-gray-600">
            显示前 {liquidationData.length} 个交易对的24小时爆仓数据
          </div>
        )}
      </CardBody>
    </Card>
  );
}
