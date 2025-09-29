import React, { useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Card,
  CardBody,
  CardHeader,
  Button,
  Chip,
  Select,
  SelectItem,
  Divider,
  Spinner,
  Tabs,
  Tab,
} from '@nextui-org/react';
import {
  useSymbolOverview,
  useSymbolPriceHistory,
  useSymbolSignalHistory,
  useSymbolEmotionHistory,
  useSymbolOpenInterest,
  useSymbolLiquidation,
  useSymbolScanHistory,
  useSymbolOrderbook,
  useSymbolTimingHistory,
} from '../hooks/useSymbolApi';
import { PriceChart } from '../components/Charts/PriceChart';
import { LineChart } from '../components/Charts/LineChart';

import Icon from '../components/UI/Icon';
import type { Timeframe } from '../types';

function SymbolDetailPage() {
  const { symbol } = useParams<{ symbol: string }>();
  const navigate = useNavigate();
  const [selectedTimeframe, setSelectedTimeframe] = useState<Timeframe>('15m');
  const [visibleSignals, setVisibleSignals] = useState<number>(10);

  if (!symbol) {
    return (
      <Card className="tet-card">
        <CardBody className="text-center p-8">
          <div className="text-red-500 text-lg font-semibold">⚠️ 无效的交易对</div>
        </CardBody>
      </Card>
    );
  }

  const decodedSymbol = decodeURIComponent(symbol);

  // 获取各种数据
  const { data: overview, isLoading: overviewLoading, error: overviewError } = useSymbolOverview(
    decodedSymbol,
    selectedTimeframe,
  );
  const { data: priceHistory, isLoading: priceLoading } = useSymbolPriceHistory(
    decodedSymbol,
    selectedTimeframe,
  );
  const { data: signalHistory } = useSymbolSignalHistory(decodedSymbol, selectedTimeframe);
  const { data: emotionHistory, isLoading: emotionLoading } = useSymbolEmotionHistory(
    decodedSymbol,
    selectedTimeframe,
  );
  const { data: openInterest, isLoading: oiLoading } = useSymbolOpenInterest(decodedSymbol);
  const { data: liquidation, isLoading: liquidationLoading } = useSymbolLiquidation(decodedSymbol);
  const { data: scanHistory, isLoading: scanLoading } = useSymbolScanHistory(
    decodedSymbol,
    selectedTimeframe,
  );
  const { data: orderbook, isLoading: orderbookLoading } = useSymbolOrderbook(decodedSymbol);
  const { data: timingHistory, isLoading: timingLoading } = useSymbolTimingHistory(
    decodedSymbol,
    selectedTimeframe,
  );

  const getSignalColor = (signalType: string) => {
    if (signalType?.includes('BUY')) return 'success';
    if (signalType?.includes('SELL')) return 'danger';
    return 'default';
  };

  const formatPrice = (price: number | undefined) => price !== undefined ? `$${price.toFixed(6)}` : 'N/A';
  const timeframes: Timeframe[] = ['15m', '1h', '4h', '1d'];

  // 局部加载处理：禁用整页阻塞加载，改为区块骨架
  if (false && overviewLoading) {
    return (
      <div className="flex justify-center items-center min-h-[400px]">
        <Spinner size="lg" label="正在加载币种详情..." />
      </div>
    );
  }

  if (overviewError) {
    return (
      <Card className="tet-card">
        <CardBody className="text-center p-8">
          <div className="text-red-500 text-lg font-semibold mb-2">⚠️ 数据加载失败</div>
          <p className="text-gray-600 mb-4">无法获取 {decodedSymbol} 的行情数据</p>
          <Button color="primary" variant="bordered" onPress={() => navigate(-1)}>
            返回
          </Button>
        </CardBody>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      {/* 页面头部 */}
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-4">
          <Button color="default" variant="light" size="sm" onPress={() => navigate(-1)}>
            返回
          </Button>
          <h1 className="text-3xl font-bold text-gray-800">📊 {decodedSymbol} 详情分析</h1>
        </div>

        <div className="flex items-center space-x-4">
          <Select
            placeholder="选择时间框架"
            selectedKeys={new Set([selectedTimeframe])}
            onSelectionChange={(keys) => {
              const k = keys === 'all' ? selectedTimeframe : (Array.from(keys as Set<string>)[0] as Timeframe);
              if (k) setSelectedTimeframe(k);
            }}
            className="w-32"
            size="sm"
          >
            {timeframes.map((tf) => (
              <SelectItem key={tf} value={tf}>
                {tf}
              </SelectItem>
            ))}
          </Select>
        </div>
      </div>

      {/* 概览信息卡片 */}
      {overviewLoading && (
        <CollapsibleSection
          title={<div className="animate-pulse h-6 w-40 bg-blue-200/60 rounded" />}
          headerClassName="bg-gradient-to-r from-blue-50 to-blue-100 text-blue-700 rounded-t-2xl"
          bodyClassName="p-6"
        >
          <div className="space-y-6">
            <div className="bg-gradient-to-r from-gray-50 to-blue-50 rounded-xl p-6 mb-6">
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
                {Array.from({ length: 5 }).map((_, i) => (
                  <div key={i} className="bg-white rounded-lg p-4 shadow-sm">
                    <div className="animate-pulse space-y-3">
                      <div className="h-3 w-24 bg-gray-200 rounded"></div>
                      <div className="h-6 w-32 bg-gray-200 rounded"></div>
                      <div className="h-4 w-16 bg-gray-200 rounded"></div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
            <div className="bg-gradient-to-r from-green-50 to-teal-50 rounded-xl p-6">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                {Array.from({ length: 3 }).map((_, i) => (
                  <div key={i} className="bg-white rounded-2xl p-6 shadow-xl">
                    <div className="animate-pulse space-y-3">
                      <div className="h-3 w-20 bg-gray-200 rounded"></div>
                      <div className="h-8 w-28 bg-gray-200 rounded"></div>
                      <div className="h-4 w-24 bg-gray-200 rounded"></div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </CollapsibleSection>
      )}
      {overview && (
        <CollapsibleSection
          title={(
            <h3 className="text-xl font-semibold flex items-center gap-2">
              🎯 信号概览
              <Chip size="sm" variant="flat" color="primary">
                {selectedTimeframe}
              </Chip>
            </h3>
          )}
          headerClassName="bg-gradient-to-r from-blue-50 to-blue-100 text-blue-700 rounded-t-2xl"
          bodyClassName=""
        >
            {/* 核心信息区域 */}
            <div className="bg-gradient-to-r from-gray-50 to-blue-50 rounded-xl p-6 mb-6 overview-metrics">
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
                <div className="bg-white rounded-lg p-4 shadow-sm">
                  <div className="text-xs uppercase tracking-wider text-gray-500 mb-2 font-medium">信号类型</div>
                  <Chip color={getSignalColor(overview.signal_type)} variant="solid" size="lg" className="w-full justify-center">
                    {overview.signal_type}
                  </Chip>
                </div>
                <div className="bg-white rounded-lg p-4 shadow-sm">
                  <div className="text-xs uppercase tracking-wider text-gray-500 mb-2 font-medium">当前价格</div>
                  <div className="text-xl font-bold font-mono text-gray-900">{formatPrice(overview.price)}</div>
                </div>
                <div className="bg-white rounded-lg p-4 shadow-sm">
                  <div className="text-xs uppercase tracking-wider text-gray-500 mb-2 font-medium">24h ATR变化率</div>
                  <div className="text-xl font-bold font-mono text-orange-600 mb-2">
                    {overview.volatility?.atr_24h_pct !== undefined ?
                      `${overview.volatility.atr_24h_pct.toFixed(2)}%` :
                      'N/A'
                    }
                  </div>
                  <Chip
                    color={overview.volatility?.level === 'HIGH' ? 'danger' : overview.volatility?.level === 'MEDIUM' ? 'warning' : 'success'}
                    variant="flat"
                    size="sm"
                  >
                    {overview.volatility?.level || '等待数据'}
                  </Chip>
                </div>

                {/* IO变化率 */}
                <div className="bg-white rounded-lg p-4 shadow-sm">
                  <div className="text-xs uppercase tracking-wider text-gray-500 mb-2 font-medium">IO变化率</div>
                  <div className="text-xl font-bold font-mono text-amber-600">
                    {overview.volatility?.io_24h !== undefined ?
                      `${overview.volatility.io_24h.toFixed(2)}%` :
                      'N/A'
                    }
                  </div>
                  <div className="text-xs text-gray-500 mt-1">
                    24h持仓量变化
                  </div>
                </div>

                {/* 换手率 */}
                <div className="bg-white rounded-lg p-4 shadow-sm">
                  <div className="text-xs uppercase tracking-wider text-gray-500 mb-2 font-medium">24h换手率</div>
                  <div className="text-xl font-bold font-mono text-teal-600">
                    {overview.volatility?.turnover_24h ?
                      `${overview.volatility.turnover_24h.toFixed(2)}%` :
                      'N/A'
                    }
                  </div>
                  <div className="text-xs text-gray-500 mt-1">
                    流动性指标
                  </div>
                </div>
              </div>
            </div>

            {/* 技术指标区域 */}
            <div className="bg-gradient-to-r from-green-50 to-teal-50 rounded-xl p-6">
              <h4 className="text-sm uppercase tracking-wider text-gray-700 font-semibold mb-4">技术指标</h4>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div className="bg-white rounded-2xl p-6 shadow-xl border-l-4 border-emerald-500 hover:shadow-2xl transition-all duration-300">
                  <div className="text-xs uppercase tracking-wider text-slate-600 mb-3 font-bold flex items-center gap-2">
                    <div className="w-2 h-2 bg-emerald-500 rounded-full"></div>
                    锚定趋势
                  </div>
                  <div className="text-3xl font-bold font-mono tet-trend mb-2">
                    {overview.anchored_trend.toFixed(4)}
                  </div>
                  <div className="flex items-center gap-2">
                    <div className={`w-2 h-2 rounded-full ${overview.anchored_trend > 0 ? 'bg-green-500' : 'bg-red-500'}`}></div>
                    <div className="text-sm font-medium text-slate-600">
                      {overview.anchored_trend > 0 ? '📈 上升趋势' : '📉 下降趋势'}
                    </div>
                  </div>
                </div>
                <div className="bg-white rounded-2xl p-6 shadow-xl border-l-4 border-blue-500 hover:shadow-2xl transition-all duration-300">
                  <div className="text-xs uppercase tracking-wider text-slate-600 mb-3 font-bold flex items-center gap-2">
                    <div className="w-2 h-2 bg-blue-500 rounded-full"></div>
                    情绪指数
                  </div>
                  <div className="text-3xl font-bold font-mono tet-emotion mb-2">
                    {overview.emotion_index.toFixed(4)}
                  </div>
                  <div className="flex items-center gap-2">
                    <div className={`w-2 h-2 rounded-full ${
                      overview.emotion_index > 0.5 ? 'bg-green-500' :
                      overview.emotion_index > 0 ? 'bg-yellow-500' : 'bg-red-500'
                    }`}></div>
                    <div className="text-sm font-medium text-slate-600">
                      {overview.emotion_index > 0.5 ? '😊 积极情绪' : overview.emotion_index > 0 ? '😐 中性情绪' : '😦 消极情绪'}
                    </div>
                  </div>
                </div>
                <div className="bg-white rounded-2xl p-6 shadow-xl border-l-4 border-purple-500 hover:shadow-2xl transition-all duration-300">
                  <div className="text-xs uppercase tracking-wider text-slate-600 mb-3 font-bold flex items-center gap-2">
                    <div className="w-2 h-2 bg-purple-500 rounded-full"></div>
                    时机指标
                  </div>
                  <div className="text-3xl font-bold font-mono tet-timing mb-2">
                    {overview.timing_indicator.toFixed(4)}
                  </div>
                  <div className="flex items-center gap-2">
                    <div className={`w-2 h-2 rounded-full ${
                      overview.timing_indicator > 0.6 ? 'bg-green-500' :
                      overview.timing_indicator > 0.3 ? 'bg-yellow-500' : 'bg-red-500'
                    }`}></div>
                    <div className="text-sm font-medium text-slate-600">
                      {overview.timing_indicator > 0.6 ? '🎯 最佳时机' : overview.timing_indicator > 0.3 ? '⚠️ 适中时机' : '🔴 等待时机'}
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {overview.explanation && (
              <div className="mt-6">
                <div className="bg-gradient-to-r from-amber-50 to-orange-50 rounded-xl p-6 border border-amber-200">
                  <div className="flex items-center space-x-2 mb-3">
                    <div className="w-2 h-2 bg-amber-400 rounded-full"></div>
                    <h4 className="text-sm uppercase tracking-wider text-amber-700 font-semibold">信号说明</h4>
                  </div>
                  <div className="bg-white rounded-lg p-4 shadow-sm">
                    <p className="text-gray-800 leading-relaxed">{overview.explanation}</p>
                  </div>
                </div>
              </div>
            )}
        </CollapsibleSection>
      )}

      {/* 图表区域（可收缩）*/}
      <CollapsibleSection
        title={<h3 className="text-lg font-semibold">📊 指标图表</h3>}
        headerClassName=""
        bodyClassName=""
      >
          <Tabs aria-label="charts" size="md" color="primary" variant="underlined" className="w-full">
            {/* 指标 Tab */}
            <Tab key="indicators" title="🎯 指标">
              <div className="space-y-6">
                {/* 价格走势 */}
                <Card className="tet-card">
                  <CardHeader>
                    <h3 className="text-lg font-semibold">📈 价格走势</h3>
                  </CardHeader>
                  <CardBody>
                    {priceLoading ? (
                      <div className="animate-pulse h-64 bg-gray-200 rounded" />
                    ) : priceHistory && priceHistory.length > 0 ? (
                      <PriceChart data={priceHistory} />
                    ) : (
                      <div className="text-center text-gray-500 h-64 flex items-center justify-center">
                        暂无价格数据
                      </div>
                    )}
                  </CardBody>
                </Card>

                {/* 核心指标对比区域 - 情绪、时机、趋势 */}
                <div className="bg-gradient-to-r from-blue-50 to-purple-50 rounded-xl p-6">
                  <h4 className="text-lg font-semibold text-gray-800 mb-4 flex items-center gap-2">
                    <span className="w-2 h-2 bg-blue-500 rounded-full"></span>
                    核心指标对比分析
                  </h4>
                  <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                    {/* 情绪指数图表 */}
                    <Card className="tet-card border-2 border-green-200">
                      <CardHeader className="bg-green-50">
                        <h3 className="text-lg font-semibold text-green-700">😊 情绪指数</h3>
                      </CardHeader>
                      <CardBody>
                        {emotionLoading ? (
                          <div className="flex justify-center items-center h-64">
                            <Spinner size="md" />
                          </div>
                        ) : emotionHistory && emotionHistory.length > 0 ? (
                          <LineChart data={emotionHistory} dataKey="emotion_index" color="#10b981" label="情绪指数" />
                        ) : (
                          <div className="text-center text-gray-500 h-64 flex items-center justify-center">
                            暂无情绪数据
                          </div>
                        )}
                      </CardBody>
                    </Card>

                    {/* 趋势指标（扫描历史）*/}
                    <Card className="tet-card border-2 border-blue-200">
                      <CardHeader className="bg-blue-50">
                        <h3 className="text-lg font-semibold text-blue-700">📊 趋势指标</h3>
                      </CardHeader>
                      <CardBody>
                        {scanLoading ? (
                          <div className="flex justify-center items-center h-64">
                            <Spinner size="md" />
                          </div>
                        ) : scanHistory && scanHistory.length > 0 ? (
                          <LineChart data={scanHistory} dataKey="scan_score" color="#3b82f6" label="趋势评分" />
                        ) : (
                          <div className="text-center text-gray-500 h-64 flex items-center justify-center">
                            暂无趋势数据
                          </div>
                        )}
                      </CardBody>
                    </Card>

                    {/* 时机指标 */}
                    <Card className="tet-card border-2 border-purple-200">
                      <CardHeader className="bg-purple-50">
                        <h3 className="text-lg font-semibold text-purple-700">⏰ 时机指标</h3>
                      </CardHeader>
                      <CardBody>
                        {timingLoading ? (
                          <div className="flex justify-center items-center h-64">
                            <Spinner size="md" />
                          </div>
                        ) : timingHistory && timingHistory.length > 0 ? (
                          <LineChart data={timingHistory} dataKey="timing_indicator" color="#8b5cf6" label="时机指标" />
                        ) : (
                          <div className="text-center text-gray-500 h-64 flex items-center justify-center">
                            暂无时机数据
                          </div>
                        )}
                      </CardBody>
                    </Card>
                  </div>
                </div>
              </div>
            </Tab>

            {/* 其他 Tab */}
            <Tab key="others" title="📊 其他">
              <div className="space-y-6">
                {/* 持仓量和爆仓数据 */}
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  {/* 持仓量图表 */}
                  <Card className="tet-card">
                    <CardHeader>
                      <h3 className="text-lg font-semibold">📊 持仓量(OI)</h3>
                    </CardHeader>
                    <CardBody>
                      {oiLoading ? (
                        <div className="flex justify-center items-center h-64">
                          <Spinner size="md" />
                        </div>
                      ) : openInterest && openInterest.length > 0 ? (
                        <LineChart data={openInterest} dataKey="open_interest" color="#f59e0b" label="持仓量" />
                      ) : (
                        <div className="text-center text-gray-500 h-64 flex items-center justify-center">
                          暂无持仓量数据
                        </div>
                      )}
                    </CardBody>
                  </Card>

                  {/* 爆仓图表 */}
                  <Card className="tet-card">
                    <CardHeader>
                      <h3 className="text-lg font-semibold">💥 爆仓总额</h3>
                    </CardHeader>
                    <CardBody>
                      {liquidationLoading ? (
                        <div className="flex justify-center items-center h-64">
                          <Spinner size="md" />
                        </div>
                      ) : liquidation && liquidation.length > 0 ? (
                        <LineChart data={liquidation} dataKey="total_liquidation" color="#ef4444" label="爆仓总额" />
                      ) : (
                        <div className="text-center text-gray-500 h-64 flex items-center justify-center">
                          暂无爆仓数据
                        </div>
                      )}
                    </CardBody>
                  </Card>
                </div>

                {/* 实时扫描和订单簿信号 */}
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  {/* 实时扫描图表 */}
                  <Card className="tet-card">
                    <CardHeader>
                      <h3 className="text-lg font-semibold">🔍 实时扫描</h3>
                    </CardHeader>
                    <CardBody>
                      {scanLoading ? (
                        <div className="animate-pulse h-64 bg-gray-200 rounded" />
                      ) : scanHistory && scanHistory.length > 0 ? (
                        <LineChart data={scanHistory} dataKey="scan_score" color="#8dd1e1" label="扫描评分" />
                      ) : (
                        <div className="text-center text-gray-500 h-64 flex items-center justify-center">
                          暂无扫描数据
                        </div>
                      )}
                    </CardBody>
                  </Card>

                  {/* 订单簿信号图表 */}
                  <Card className="tet-card">
                    <CardHeader>
                      <h3 className="text-lg font-semibold">📚 订单簿信号</h3>
                    </CardHeader>
                    <CardBody>
                      {orderbookLoading ? (
                        <div className="animate-pulse h-64 bg-gray-200 rounded" />
                      ) : orderbook && orderbook.length > 0 ? (
                        <LineChart data={orderbook} dataKey="imbalance" color="#d084d0" label="订单不平衡" />
                      ) : (
                        <div className="text-center text-gray-500 h-64 flex items-center justify-center">
                          暂无订单簿数据
                        </div>
                      )}
                    </CardBody>
                  </Card>
                </div>
              </div>
            </Tab>
          </Tabs>
      </CollapsibleSection>

      {/* 信号历史表格（可收缩）*/}
      {signalHistory && signalHistory.length > 0 && (
        <CollapsibleSection
          title={<h3 className="text-lg font-semibold">📚 信号历史</h3>}
          headerClassName=""
          bodyClassName=""
        >
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b">
                    <th className="text-left p-2">时间</th>
                    <th className="text-left p-2">信号类型</th>
                    <th className="text-left p-2">价格</th>
                    <th className="text-left p-2">锚定趋势</th>
                    <th className="text-left p-2">情绪指数</th>
                    <th className="text-left p-2">时机指标</th>
                    <th className="text-left p-2">置信度</th>
                  </tr>
                </thead>
                <tbody>
                  {signalHistory.slice(0, visibleSignals).map((signal, index) => (
                    <tr key={index} className="border-b">
                      <td className="p-2 font-mono text-xs">
                        {new Date(signal.timestamp).toLocaleString('zh-CN')}
                      </td>
                      <td className="p-2">
                        <Chip color={getSignalColor(signal.signal_type)} variant="solid" size="sm">
                          {signal.signal_type}
                        </Chip>
                      </td>
                      <td className="p-2 font-mono">{formatPrice(signal.price)}</td>
                      <td className="p-2 font-mono tet-trend">{signal.anchored_trend.toFixed(3)}</td>
                      <td className="p-2 font-mono tet-emotion">{signal.emotion_index.toFixed(3)}</td>
                      <td className="p-2 font-mono tet-timing">{signal.timing_indicator.toFixed(3)}</td>
                      <td className="p-2">{(signal.confidence * 100).toFixed(1)}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {signalHistory.length > visibleSignals && (
              <div className="mt-4 text-center">
                <Button
                  color="primary"
                  variant="bordered"
                  size="sm"
                  onPress={() => setVisibleSignals((v) => Math.min(v + 20, signalHistory.length))}
                  startContent={<i className="material-icons-outlined">arrow_forward</i>}
                >
                  查看更多信号
                </Button>
              </div>
            )}
            {visibleSignals > 10 && (
              <div className="mt-2 text-center">
                <Button
                  color="default"
                  variant="light"
                  size="sm"
                  onPress={() => setVisibleSignals(10)}
                  startContent={<i className="material-icons-outlined">expand_less</i>}
                >
                  收起
                </Button>
              </div>
            )}
        </CollapsibleSection>
      )}

      {/* 页面底部信息 */}
      <div className="text-center text-sm text-gray-500 mt-8 py-4 border-t border-gray-200">
        <div>
          📮 更新时间: {new Date().toLocaleString('zh-CN')} | 🚀 TET Framework - {decodedSymbol} 详情分析
        </div>
      </div>
    </div>
  );
}

export default SymbolDetailPage;

// CollapsibleSection 组件定义
function CollapsibleSection({
  title,
  headerClassName = '',
  bodyClassName = '',
  children,
  defaultOpen = true,
}: {
  title: React.ReactNode;
  headerClassName?: string;
  bodyClassName?: string;
  children: React.ReactNode;
  defaultOpen?: boolean;
}) {
  const [isOpen, setIsOpen] = useState(defaultOpen);

  return (
    <Card className="tet-card">
      <CardHeader
        className={`cursor-pointer hover:bg-gray-50 transition-colors ${headerClassName}`}
        onClick={() => setIsOpen(!isOpen)}
      >
        <div className="flex items-center justify-between w-full">
          {title}
          <Button
            isIconOnly
            variant="light"
            size="sm"
            className="min-w-unit-8 w-8 h-8"
          >
            <i className="material-icons-outlined">
              {isOpen ? 'expand_less' : 'expand_more'}
            </i>
          </Button>
        </div>
      </CardHeader>
      {isOpen && (
        <CardBody className={bodyClassName}>
          {children}
        </CardBody>
      )}
    </Card>
  );
}