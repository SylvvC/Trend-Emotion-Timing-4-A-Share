import React, { useState } from 'react';
import { CardBody, Table, TableHeader, TableColumn, TableBody, TableRow, TableCell, Chip, Button } from '@nextui-org/react';
import Icon from '../UI/Icon';
import { CollapsibleSection } from '../UI/CollapsibleSection';
import { useNavigate } from 'react-router-dom';
import { useVolatilityRanking } from '../../hooks/useApi';
import type { VolatilityItem } from '../../types';

interface VolatilityRankingProps {
  limit?: number;
}

export function VolatilityRanking({ limit = 50 }: VolatilityRankingProps) {
  const navigate = useNavigate();
  const [isExpanded, setIsExpanded] = useState(false);
  const { data: volatilityData = [], isLoading } = useVolatilityRanking(limit);

  const displayLimit = isExpanded ? volatilityData.length : 20;

  const getLevelColor = (level: string) => {
    const colors = {
      'EXTREME': 'danger',
      'HIGH': 'warning',
      'MEDIUM': 'primary',
      'LOW': 'success',
      'MINIMAL': 'default'
    } as const;

    return colors[level as keyof typeof colors] || 'default';
  };

  const formatTurnover = (turnover: number) => {
    if (turnover > 0) {
      return `${turnover.toFixed(2)}x`;
    }
    return 'N/A';
  };

  const formatPrice = (price: number) => {
    return `$${price.toFixed(6)}`;
  };

  if (isLoading) {
    return (
      <CollapsibleSection
        title={<h2 className="text-xl font-semibold text-gray-800 flex items-center gap-2"><Icon library="material" name="show_chart" className="text-blue-600" /> 波动率排行榜</h2>}
        headerClassName="border-b border-gray-200 bg-transparent"
        bodyClassName="p-6"
      >
          <div className="space-y-4">
            {/* 加载状态的表格骨架 */}
            <Table
              aria-label="加载中的波动率排行榜"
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
                <TableColumn>波动等级</TableColumn>
                <TableColumn>ATR 24h%</TableColumn>
                <TableColumn>IO 24h%</TableColumn>
                <TableColumn>IO 4h%</TableColumn>
                <TableColumn>换手率</TableColumn>
                <TableColumn>当前价格</TableColumn>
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
                      <div className="animate-pulse bg-gray-200 h-4 w-12 rounded"></div>
                    </TableCell>
                    <TableCell>
                      <div className="animate-pulse bg-gray-200 h-4 w-12 rounded"></div>
                    </TableCell>
                    <TableCell>
                      <div className="animate-pulse bg-gray-200 h-4 w-16 rounded"></div>
                    </TableCell>
                    <TableCell>
                      <div className="animate-pulse bg-gray-200 h-4 w-20 rounded"></div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>

            <div className="text-center">
              <div className="animate-pulse text-gray-500">正在加载波动率数据...</div>
            </div>
          </div>
      </CollapsibleSection>
    );
  }

  return (
    <CollapsibleSection
      title={<h2 className="text-xl font-semibold text-gray-800 flex items-center gap-2"><Icon library="material" name="show_chart" className="text-blue-600" /> 波动率排行榜（TOP {Math.min(displayLimit, volatilityData.length)}）</h2>}
      headerClassName="border-b border-gray-200 bg-transparent"
      bodyClassName="p-6"
    >
      {volatilityData.length > 0 ? (
        <>
          <Table
              aria-label="波动率排行榜"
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
                <TableColumn>波动等级</TableColumn>
                <TableColumn>ATR 24h%</TableColumn>
                <TableColumn>IO 24h%</TableColumn>
                <TableColumn>IO 4h%</TableColumn>
                <TableColumn>换手率</TableColumn>
                <TableColumn>当前价格</TableColumn>
              </TableHeader>
              <TableBody>
                {volatilityData.slice(0, displayLimit).map((item: VolatilityItem) => (
                  <TableRow key={`${item.symbol}-${item.rank}`}>
                    <TableCell>
                      <span className="rank-gradient text-lg font-bold">
                        #{item.rank}
                      </span>
                    </TableCell>
                    <TableCell>
                      <span className="font-bold text-gray-800">
                        {item.symbol}
                      </span>
                    </TableCell>
                    <TableCell>
                      <Chip
                        color={getLevelColor(item.level)}
                        variant="solid"
                        size="sm"
                      >
                        {item.level}
                      </Chip>
                    </TableCell>
                    <TableCell>
                      <span className="font-mono">
                        {item.atr_24h_pct.toFixed(2)}%
                      </span>
                    </TableCell>
                    <TableCell>
                      <span className={`font-mono ${
                        item.io_24h >= 0 ? 'text-green-600' : 'text-red-600'
                      }`}>
                        {item.io_24h >= 0 ? '+' : ''}{item.io_24h.toFixed(2)}%
                      </span>
                    </TableCell>
                    <TableCell>
                      <span className={`font-mono ${
                        (item.io_4h ?? 0) >= 0 ? 'text-green-600' : 'text-red-600'
                      }`}>
                        {(item.io_4h ?? 0) >= 0 ? '+' : ''}{(item.io_4h ?? 0).toFixed(2)}%
                      </span>
                    </TableCell>
                    <TableCell>
                      <span className="font-mono">
                        {formatTurnover(item.turnover_24h_raw)}
                      </span>
                    </TableCell>
                    <TableCell>
                      <span className="font-mono">
                        {formatPrice(item.current_price)}
                      </span>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>

            {/* 数据统计信息和查看更多按钮 */}
            <div className="mt-4 text-center space-y-3">
              <div className="text-sm text-gray-500">
                显示 {Math.min(displayLimit, volatilityData.length)} / {volatilityData.length} 条波动率记录
              </div>
              {!isExpanded && volatilityData.length > 20 && (
                <Button
                  color="primary"
                  variant="bordered"
                  size="sm"
                  onPress={() => setIsExpanded(true)}
                  startContent="📊"
                >
                  查看更多
                </Button>
              )}
              {isExpanded && (
                <Button
                  color="primary"
                  variant="bordered"
                  size="sm"
                  onPress={() => setIsExpanded(false)}
                  startContent="📊"
                >
                  收起
                </Button>
              )}
            </div>
          </>
        ) : (
          <div className="text-center p-8 text-gray-500">
            暂无波动率数据
          </div>
        )}
    </CollapsibleSection>
  );
}
