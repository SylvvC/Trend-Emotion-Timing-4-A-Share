# 贡献指南 / Contributing Guide

感谢你有兴趣为 Trend-Emotion-Timing 项目做贡献！

*Thank you for your interest in contributing to the Trend-Emotion-Timing project!*

## 🌟 贡献方式 / Ways to Contribute

- 🐛 报告 Bug / Report bugs
- 💡 提出新功能建议 / Suggest new features
- 📝 改进文档 / Improve documentation
- 🔧 提交代码修复或新功能 / Submit code fixes or features
- 📊 分享回测结果和策略改进 / Share backtesting results and strategy improvements

## 📋 开始之前 / Before You Start

1. **确保问题尚未被报告** / *Make sure the issue hasn't been reported*
   - 查看 [Issues](https://github.com/yourusername/trend_emotion_timing/issues)

2. **了解论文原理** / *Understand the paper*
   - 阅读 `assets/2025_00F_Trend-Emotion-Timing-Dr.-Oliver-Reiss-CFTe-MFTA.pdf`
   - 理解核心算法和统计验证方法

3. **熟悉项目结构** / *Familiarize yourself with project structure*
   - 查看 README.md 中的项目结构说明

## 🔀 Pull Request 流程 / Pull Request Process

### 1. Fork 并克隆仓库 / Fork and Clone

```bash
# Fork 仓库到你的 GitHub 账户
# Fork the repository to your GitHub account

# 克隆你的 fork
# Clone your fork
git clone https://github.com/your-username/trend_emotion_timing.git
cd trend_emotion_timing

# 添加上游仓库
# Add upstream repository
git remote add upstream https://github.com/original/trend_emotion_timing.git
```

### 2. 创建分支 / Create a Branch

```bash
# 从 main 分支创建新分支
# Create a new branch from main
git checkout -b feature/your-feature-name

# 或 / or
git checkout -b fix/bug-description
```

分支命名规范 / *Branch naming conventions*:
- `feature/` - 新功能
- `fix/` - Bug 修复
- `docs/` - 文档更新
- `refactor/` - 代码重构
- `test/` - 测试相关

### 3. 开发 / Development

#### 代码风格 / Code Style

**Python**:
- 遵循 PEP 8
- 使用 type hints
- 函数和类添加 docstrings
- 最大行长度：120

```python
def calculate_trend_score(
    indicators: List[float],
    weights: Optional[Dict[str, float]] = None
) -> float:
    """
    Calculate the Trend-Score based on multiple indicators.

    Args:
        indicators: List of indicator values (-1.0 to 1.0)
        weights: Optional weights for each indicator

    Returns:
        Trend-Score value between -1.0 and 1.0

    Example:
        >>> indicators = [0.5, 0.3, 0.7]
        >>> calculate_trend_score(indicators)
        0.5
    """
    if weights is None:
        return sum(indicators) / len(indicators)
    # ... implementation
```

**TypeScript/React**:
- 使用 ESLint 配置
- 组件使用函数式写法
- Props 必须定义类型

```typescript
interface TrendScoreProps {
  value: number;
  symbol: string;
  onUpdate?: (value: number) => void;
}

export const TrendScoreDisplay: React.FC<TrendScoreProps> = ({
  value,
  symbol,
  onUpdate
}) => {
  // ... implementation
};
```

#### 测试 / Testing

```bash
# 运行 Python 测试
pytest tests/

# 运行特定测试
pytest tests/test_trend_score.py -v

# 前端测试
cd frontend
npm test
```

### 4. 提交 / Commit

提交信息格式 / *Commit message format*:

```
<type>(<scope>): <subject>

<body>

<footer>
```

**类型 / Types**:
- `feat`: 新功能
- `fix`: Bug 修复
- `docs`: 文档更新
- `style`: 代码格式（不影响功能）
- `refactor`: 重构
- `test`: 测试相关
- `chore`: 构建工具、辅助工具变动

**示例 / Examples**:

```bash
git commit -m "feat(core): implement Anchored-Trend-Score calculation

- Add anchoring mechanism based on Emotion-Index sign changes
- Add unit tests for edge cases
- Update documentation

Closes #123"
```

```bash
git commit -m "fix(scanner): resolve race condition in signal processing

The real-time scanner was occasionally missing signals due to
concurrent access to the Redis cache. Added proper locking mechanism.

Fixes #456"
```

### 5. 推送并创建 PR / Push and Create PR

```bash
# 推送到你的 fork
# Push to your fork
git push origin feature/your-feature-name
```

在 GitHub 上创建 Pull Request，请包含：

*When creating a Pull Request on GitHub, include*:

1. **清晰的标题** / *Clear title*
   - 简洁描述变更内容

2. **详细的描述** / *Detailed description*
   - 解决了什么问题？
   - 如何解决的？
   - 有什么副作用吗？

3. **测试结果** / *Test results*
   - 粘贴测试输出
   - 如果是新功能，提供使用示例

4. **截图（如果适用）** / *Screenshots (if applicable)*
   - UI 变更需要截图对比

5. **关联 Issue** / *Link related issues*
   - 使用 `Closes #123` 或 `Fixes #456`

## 🧪 代码质量要求 / Code Quality Requirements

### 必须通过的检查 / Required Checks

1. **所有测试通过** / *All tests pass*
2. **代码风格检查通过** / *Linting passes*
3. **无新增安全漏洞** / *No new security vulnerabilities*
4. **文档已更新** / *Documentation updated*

### Python 代码检查 / Python Code Checks

```bash
# 代码风格检查
flake8 core/ services/ analysis/

# 类型检查
mypy core/ services/

# 安全检查
bandit -r core/ services/
```

### 前端代码检查 / Frontend Code Checks

```bash
cd frontend

# ESLint
npm run lint

# TypeScript 类型检查
npm run type-check

# 构建测试
npm run build
```

## 📚 特别注意事项 / Special Considerations

### 1. 保持论文算法的准确性 / Maintain Paper Algorithm Accuracy

本项目的核心价值在于准确复现论文算法。任何修改核心算法的 PR 必须：

*The core value of this project is accurate paper replication. Any PR modifying core algorithms must*:

- ✅ 提供论文中对应的公式或章节引用
- ✅ 解释为什么需要偏离原始算法（如果有）
- ✅ 提供统计验证结果
- ✅ 在文档中明确标注修改内容

### 2. 性能优化 / Performance Optimization

- 大型数据集的处理应该是异步的
- 避免阻塞主线程
- 使用 Redis 缓存减少重复计算

### 3. 向后兼容性 / Backward Compatibility

- 尽量保持 API 兼容
- 如果必须破坏兼容性，需要：
  - 在 PR 中明确说明
  - 提供迁移指南
  - 增加版本号

## 🐛 Bug 报告模板 / Bug Report Template

创建 Issue 时请使用以下模板：

*Please use this template when creating an issue*:

```markdown
## Bug 描述 / Bug Description
简洁明了地描述 bug

## 复现步骤 / Steps to Reproduce
1. 启动 '...'
2. 点击 '...'
3. 滚动到 '...'
4. 看到错误

## 预期行为 / Expected Behavior
应该发生什么

## 实际行为 / Actual Behavior
实际发生了什么

## 环境信息 / Environment
- OS: [e.g. Windows 11]
- Python 版本: [e.g. 3.10.5]
- 浏览器: [e.g. Chrome 120]
- 项目版本/Commit: [e.g. abc123]

## 额外信息 / Additional Context
- 日志输出
- 截图
- 相关配置
```

## 💡 功能请求模板 / Feature Request Template

```markdown
## 功能描述 / Feature Description
清晰简洁地描述你希望添加的功能

## 动机 / Motivation
为什么需要这个功能？它解决了什么问题？

## 建议的实现方案 / Proposed Solution
你认为应该如何实现？

## 替代方案 / Alternatives
考虑过其他方案吗？

## 与论文的关系 / Relation to Paper
这个功能是否基于论文中的内容？如果是，请引用相关章节。
```

## 🎓 学习资源 / Learning Resources

### 理解论文 / Understanding the Paper
- 阅读 README.md 中的论文核心思想
- 查看 `analysis/` 目录中的统计验证代码
- 运行回测以理解指标行为

### 技术栈学习 / Tech Stack Learning
- [Python Async/Await](https://docs.python.org/3/library/asyncio.html)
- [CCXT Documentation](https://docs.ccxt.com/)
- [React 19 Documentation](https://react.dev/)
- [TailwindCSS](https://tailwindcss.com/docs)

## 📞 获得帮助 / Getting Help

- 💬 **讨论** / *Discussions*: 使用 GitHub Discussions
- 📧 **私密问题** / *Private issues*: your.email@example.com
- 📖 **文档** / *Documentation*: 查看 `docs/` 目录

## 🙏 感谢 / Thank You

每一个贡献都让这个项目变得更好！

*Every contribution makes this project better!*

---

**快乐编码！/ Happy Coding! 🚀**
