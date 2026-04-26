# 住院床位多智能体博弈仿真系统 - 策略说明

## 1. 概述

系统内置三种 Agent 协商策略，代表不同风格的科室护士长：

- **激进策略 (Aggressive)**：争抢型，主动竞争床位资源
- **保守策略 (Conservative)**：稳妥型，等待空闲资源
- **公平策略 (Fairness)**：协调型，轮询分配考虑整体效率

## 2. 策略详解

### 2.1 激进策略 (Aggressive)

**角色比喻**：急诊科护士长，面对患者急需床位时会积极争取

**行为特征**：
- 优先级提升 +0.2（临时加成）
- 请求频率高，几乎每步都尝试发起请求
- 触发条件宽松，只要有可用床位就请求
- 容易触发床位冲突

**适用场景**：
- 需要快速响应的科室（急诊、ICU）
- 床位相对充裕的环境
- 优先级较高的患者请求

**配置参数**：
```yaml
agents:
  strategy_distribution:
    aggressive: 0.3  # 30% Agent 使用激进策略
```

### 2.2 保守策略 (Conservative)

**角色比喻**：择期手术科护士长，习惯等待床位空闲

**行为特征**：
- 优先级降低 -0.1（临时惩罚）
- 请求频率低，只有等待超时或有紧急需求才请求
- 触发条件严格，等待超过 5 步才发起请求
- 减少冲突但可能错失床位机会

**适用场景**：
- 非紧急科室（康复科、慢病科）
- 床位紧张的环境
- 资源竞争激烈的场景

**配置参数**：
```yaml
agents:
  strategy_distribution:
    conservative: 0.4  # 40% Agent 使用保守策略
```

### 2.3 公平策略 (Fairness)

**角色比喻**：住院处协调员，关注整体床位使用效率

**行为特征**：
- 轮询机制：跟踪上次请求时间步，避免连续抢占
- 公平性权重：考虑本 Agent 历史请求次数
- 动态优先级：随等待时间逐渐提升
- 综合判断是否发起请求

**计算公式**：
```
轮询权重 = 1.0 / (当前时间步 - 上次请求时间步 + 1)
公平性权重 = 1.0 / (Agent历史请求总数 + 1)
综合权重 = 轮询权重 × 公平性权重 × 基础优先级

是否请求 = 综合权重 > 最小阈值 AND 待处理需求 > 0
```

**适用场景**：
- 需要平衡各科室需求的场景
- 医院整体床位管理
- 多科室协作环境

**配置参数**：
```yaml
agents:
  strategy_distribution:
    fairness: 0.3  # 30% Agent 使用公平策略
```

## 3. 策略选择建议

### 3.1 根据科室特点选择

| 科室类型 | 推荐策略 | 理由 |
|---------|---------|------|
| 急诊/ICU | 激进 | 需要快速响应 |
| 手术科室 | 激进/公平 | 有明确手术排程 |
| 内科普通病房 | 公平 | 需求稳定可预期 |
| 康复/慢病 | 保守 | 可择期安排 |

### 3.2 根据医院规模选择

| 医院规模 | 推荐分布 |
|---------|---------|
| 大型综合医院 | 激进30% / 保守40% / 公平30% |
| 小型医院 | 激进20% / 保守50% / 公平30% |
| 专科医院 | 激进40% / 保守30% / 公平30% |

### 3.3 根据仿真目标选择

| 仿真目标 | 推荐分布 |
|---------|---------|
| 预测峰值冲突 | 激进60% / 保守20% / 公平20% |
| 评估公平性 | 激进20% / 保守20% / 公平60% |
| 优化资源配置 | 激进30% / 保守30% / 公平40% |

## 4. 扩展自定义策略

### 4.1 创建新策略

在 `agent_strategy.py` 中添加：

```python
class CustomStrategy(Strategy):
    def __init__(self, agent, config):
        super().__init__(agent, config)
        # 初始化自定义参数

    def should_request(self, current_step, pending_demand,
                      available_beds, all_agents) -> bool:
        # 自定义决策逻辑
        return custom_condition
```

### 4.2 注册新策略

在 `StrategyFactory` 中添加：

```python
def create_strategy(agent, config, strategy_type):
    strategies = {
        # ... 现有策略
        "custom": lambda: CustomStrategy(agent, config),
    }
    return strategies.get(strategy_type, FairnessStrategy)()
```

### 4.3 配置文件使用

```yaml
agents:
  strategy_distribution:
    custom: 0.2  # 添加自定义策略
```
