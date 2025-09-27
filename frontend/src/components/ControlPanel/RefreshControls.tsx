import React from 'react';
import {
  Card,
  CardBody,
  Button,
  Select,
  SelectItem,
  Chip
} from '@nextui-org/react';
import { useAppStore } from '../../stores/useAppStore';
import { useAutoRefresh } from '../../hooks/useRefresh';
import { useHealthCheck, useClearLeaderboards } from '../../hooks/useApi';

const refreshIntervals = [
  { value: 5, label: '5秒' },
  { value: 10, label: '10秒' },
  { value: 15, label: '15秒' },
  { value: 30, label: '30秒' },
  { value: 60, label: '60秒' },
  { value: 120, label: '2分钟' },
  { value: 300, label: '5分钟' },
];

export function RefreshControls() {
  const { refreshSettings, setRefreshSettings } = useAppStore();
  const { manualRefresh, isEnabled, countdown, toggle } = useAutoRefresh();
  const { data: isHealthy, isLoading: isHealthLoading, error } = useHealthCheck();
  const clearMutation = useClearLeaderboards();

  const handleIntervalChange = (value: string) => {
    const interval = parseInt(value);
    setRefreshSettings({
      interval,
      countdown: interval
    });
  };

  const handleClearData = async () => {
    if (window.confirm('确定要清除所有榜单数据吗？')) {
      try {
        await clearMutation.mutateAsync();
        alert('榜单已清除成功！');
      } catch (error) {
        alert(`清除失败: ${error}`);
      }
    }
  };

  const getHealthStatus = () => {
    if (isHealthLoading) {
      return {
        color: 'default' as const,
        text: '检测中...',
        indicator: 'bg-gray-400'
      };
    }

    if (error || !isHealthy) {
      return {
        color: 'danger' as const,
        text: '服务异常',
        indicator: 'bg-red-500'
      };
    }

    return {
      color: 'success' as const,
      text: '服务正常',
      indicator: 'bg-green-500'
    };
  };

  const healthStatus = getHealthStatus();

  return (
    <Card className="tet-card">
      <CardBody>
        <div className="flex flex-wrap items-center justify-center gap-4 text-center">
          {/* 服务健康状态 */}
          <div className="flex items-center gap-2">
            <div className={`w-3 h-3 rounded-full ${healthStatus.indicator} shadow-lg animate-pulse`} />
            <span className="text-sm font-medium text-gray-700">
              后端服务:
            </span>
            <Chip
              color={healthStatus.color}
              variant="flat"
              size="sm"
              className="font-semibold"
            >
              {healthStatus.text}
            </Chip>
          </div>

          {/* 自动刷新状态指示器 */}
          <div className="flex items-center gap-2">
            <div className={`w-3 h-3 rounded-full ${
              isEnabled ? 'bg-green-500' : 'bg-orange-500'
            } shadow-lg`} />
            <span className="text-sm font-medium text-gray-700">
              自动刷新: {isEnabled ? '激活' : '已暂停'}
            </span>
          </div>

          {/* 倒计时 */}
          {isEnabled && (
            <Chip
              color="primary"
              variant="flat"
              className="font-mono font-semibold"
            >
              下次刷新: {countdown}秒
            </Chip>
          )}

          {/* 刷新间隔选择 */}
          <div className="flex items-center gap-2">
            <span className="text-sm font-medium text-gray-700">刷新间隔:</span>
            <Select
              size="sm"
              selectedKeys={[refreshSettings.interval.toString()]}
              onSelectionChange={(keys) => {
                const value = Array.from(keys)[0] as string;
                handleIntervalChange(value);
              }}
              className="w-24"
              aria-label="选择刷新间隔"
            >
              {refreshIntervals.map((item) => (
                <SelectItem key={item.value.toString()} value={item.value.toString()}>
                  {item.label}
                </SelectItem>
              ))}
            </Select>
          </div>

          {/* 控制按钮 */}
          <div className="flex gap-2">
            <Button
              color={isEnabled ? 'warning' : 'success'}
              variant="solid"
              size="sm"
              onPress={toggle}
              startContent={isEnabled ? '⏸️' : '▶️'}
            >
              {isEnabled ? '暂停' : '恢复'}
            </Button>

            <Button
              color="primary"
              variant="solid"
              size="sm"
              onPress={manualRefresh}
              startContent="🔄"
            >
              立即刷新
            </Button>

            <Button
              color="danger"
              variant="solid"
              size="sm"
              onPress={handleClearData}
              startContent="🗑️"
              isLoading={clearMutation.isPending}
              isDisabled={!isHealthy}
            >
              清除榜单
            </Button>
          </div>
        </div>
      </CardBody>
    </Card>
  );
}