# TET Frontend - React Dashboard

基于HeroUI+React的TET框架分析仪表板，重现leaderboard_api.py中HTML页面的所有功能。

## 🚀 快速开始

### 前端启动

```bash
# 进入前端目录
cd frontend

# 安装依赖 (如果还未安装)
npm install

# 启动开发服务器
npm run dev
```

### 后端API启动

```bash
# 启动专门的前端API服务
python services/frontend_api.py --host 0.0.0.0 --port 8000

# 或者使用原有的leaderboard API (可选)
python services/leaderboard_api.py --host 0.0.0.0 --port 8080
```

### 访问地址

- 前端页面: http://localhost:5173
- 后端API: http://localhost:8000
- API文档: http://localhost:8000/docs

## 📋 主要功能

### 🌍 TET市场制度看板
- **主导制度卡片** - 显示当前市场主导状态
- **市场健康度卡片** - 整体市场健康状况
- **情绪状态卡片** - 情绪偏向和波动水平
- **时机指标卡片** - TET理论时机计算

### 📊 多时间框架分析
- 支持15m、1h、4h、1d等时间框架
- 时间框架切换保持状态
- 实时数据更新和健康检查

### 📈 信号榜单系统
- **买入信号榜单** - 按买入信号强度排序
- **卖出信号榜单** - 按卖出信号强度排序
- **全部信号榜单** - 按整体信号强度排序
- 每个榜单都支持多时间框架切换

### 📉 波动率排行榜
- TOP 20 波动率排名
- 包含ATR、IO、换手率等指标
- 波动等级可视化展示

### ⚙️ 控制功能
- **自动刷新** - 可配置刷新间隔(5秒到5分钟)
- **手动刷新** - 立即刷新所有数据
- **暂停/恢复** - 控制自动刷新状态
- **清除榜单** - 清除Redis中的榜单数据

## 🛠️ 技术栈

### 前端
- **React 18** + TypeScript
- **NextUI** - 现代化UI组件库
- **Tailwind CSS** - 样式系统
- **TanStack Query** - 数据获取和缓存
- **Zustand** - 状态管理
- **Axios** - HTTP客户端
- **Vite** - 构建工具

### 后端
- **FastAPI** - 高性能API框架
- **Redis** - 数据缓存和存储
- **异步处理** - 高并发数据处理

## 📁 项目结构

```
frontend/
├── src/
│   ├── components/           # UI组件
│   │   ├── Layout/          # 布局组件
│   │   ├── ControlPanel/    # 控制面板
│   │   ├── MarketOverview/  # 市场概览
│   │   ├── Leaderboard/     # 榜单组件
│   │   └── VolatilityRanking/ # 波动率排行
│   ├── hooks/              # 自定义hooks
│   │   ├── useApi.ts       # API查询hooks
│   │   └── useRefresh.ts   # 自动刷新hooks
│   ├── services/           # API服务
│   │   └── api.ts          # API客户端
│   ├── stores/             # 状态管理
│   │   └── useAppStore.ts  # 应用状态
│   ├── types/              # TypeScript类型
│   │   └── index.ts        # 类型定义
│   └── App.tsx             # 主应用组件
├── .env                    # 环境配置
├── package.json
└── tailwind.config.js      # Tailwind配置

services/
├── frontend_api.py         # 专门的前端API
└── leaderboard_api.py     # 原有HTML API
```

## 🎨 设计特色

### 视觉风格
- **渐变背景** - 保持原HTML页面的视觉风格
- **卡片式布局** - 现代化的组件设计
- **响应式设计** - 支持桌面和移动设备
- **TET主题色** - 专门的颜色系统

### 交互体验
- **流畅动画** - 悬停效果和过渡动画
- **实时反馈** - 加载状态和错误处理
- **状态保持** - 用户选择的时间框架等状态保持
- **快捷操作** - 一键刷新、暂停等功能

## 🔄 数据流

### 实时刷新机制
1. **TanStack Query** 管理API查询和缓存
2. **自定义定时器** 实现倒计时和自动刷新
3. **页面可见性检测** - 页面隐藏时暂停刷新
4. **错误处理** - 网络异常的优雅降级

### 状态管理
1. **Zustand Store** - 全局状态管理
2. **LocalStorage** - 用户偏好设置持久化
3. **查询缓存** - 减少不必要的API调用

## 🔧 配置选项

### 环境变量
```env
# API配置
VITE_API_BASE_URL=http://localhost:8000

# 开发模式
VITE_DEV_MODE=true
```

### 刷新设置
- 刷新间隔：5秒 - 5分钟可选
- 自动暂停：页面隐藏时自动暂停
- 手动控制：支持暂停/恢复切换

## 🚀 部署

### 开发环境
```bash
# 启动前端开发服务器
npm run dev

# 启动后端API服务
python services/frontend_api.py
```

### 生产环境
```bash
# 构建前端
npm run build

# 部署静态文件到CDN或Web服务器
# 部署后端API服务到生产服务器
```

## 🎯 特色功能

### 1. TET框架集成
- 完整的Trend-Emotion-Timing分析展示
- 理论时机指标计算和可视化
- 多维度市场状态分析

### 2. 现代化UI/UX
- NextUI组件库的专业外观
- 流畅的用户交互体验
- 响应式和无障碍设计

### 3. 高性能数据处理
- TanStack Query的智能缓存
- 增量数据更新
- 错误边界和重试机制

### 4. 开发者友好
- 完整的TypeScript类型安全
- 模块化的组件架构
- 易于扩展和维护

这个React前端完全重现了原HTML页面的所有功能，同时提供了更好的用户体验和现代化的技术架构。