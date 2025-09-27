import React from 'react';
import {
  Card,
  CardBody,
  Button,
  Chip
} from '@nextui-org/react';
import { useHealthCheck, useClearLeaderboards } from '../../hooks/useApi';

export function HealthStatus() {
  const { data: isHealthy, isLoading: isHealthLoading, error } = useHealthCheck();
  const clearMutation = useClearLeaderboards();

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

          {/* 清除榜单按钮 */}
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
      </CardBody>
    </Card>
  );
}