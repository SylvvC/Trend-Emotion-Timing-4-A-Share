import React, { useState } from 'react';
import { Card, CardBody, CardHeader, Button } from '@nextui-org/react';
import Icon from './Icon';

interface CollapsibleSectionProps {
  title: React.ReactNode;
  children: React.ReactNode;
  defaultCollapsed?: boolean;
  headerClassName?: string;
  bodyClassName?: string;
}

export function CollapsibleSection({
  title,
  children,
  defaultCollapsed = false,
  headerClassName = '',
  bodyClassName = '',
}: CollapsibleSectionProps) {
  const [collapsed, setCollapsed] = useState(defaultCollapsed);

  return (
    <Card className="tet-card">
      <CardHeader className={`flex items-center justify-between ${headerClassName}`}>
        <div className="flex items-center gap-2">
          {typeof title === 'string' ? (
            <h2 className="text-xl font-semibold text-gray-800">{title}</h2>
          ) : (
            title
          )}
        </div>
        <Button
          isIconOnly
          variant="light"
          size="sm"
          aria-label={collapsed ? '展开' : '收起'}
          onPress={() => setCollapsed(v => !v)}
          className="min-w-0"
        >
          <Icon library="material" name={collapsed ? 'expand_more' : 'expand_less'} className="text-xl" />
        </Button>
      </CardHeader>
      {!collapsed && (
        <CardBody className={bodyClassName}>
          {children}
        </CardBody>
      )}
    </Card>
  );
}

