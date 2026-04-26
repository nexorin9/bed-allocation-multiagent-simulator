# 住院床位多智能体博弈仿真系统 - 架构设计

## 1. 系统概述

本系统是一个多智能体仿真平台，用于模拟医院各科室护士长对机动床位的争夺策略，预测床位冲突高发时段，帮助住院管理部门提前调配资源。

## 2. 核心模块

### 2.1 配置管理 (config_manager.py)

**职责**：统一管理系统配置

- `ConfigManager`：配置管理器，支持 YAML/JSON 格式配置
- 配置覆盖机制：命令行参数可覆盖配置文件
- 配置验证：检查床位数、科室数等关键参数

### 2.2 数据模型 (models.py)

**职责**：定义核心数据结构

- `Bed`：单张床位数据模型（ID、科室、状态、占用者）
- `BedPool`：床位资源池（分配、释放、查询）
- `Agent`：科室护士长智能体（请求生成、优先级计算）
- `Request`：床位请求数据模型

### 2.3 策略引擎 (agent_strategy.py)

**职责**：实现 Agent 决策策略

- `Strategy`：策略基类
- `AggressiveStrategy`：激进策略（高优先级、多次请求）
- `ConservativeStrategy`：保守策略（低优先级、等待空闲）
- `FairnessStrategy`：公平策略（轮询分配）
- `StrategyManager`：策略管理器

### 2.4 仿真环境 (environment.py)

**职责**：管理仿真环境和资源分配

- `Environment`：仿真环境（床位池、Agent 注册、事件调度）
- `receive_request()`：接收床位请求
- `allocate_beds()`：床位分配逻辑
- `advance_time()`：时间步推进

### 2.5 仿真引擎 (simulation_engine.py)

**职责**：管理仿真主循环

- `SimulationEngine`：仿真引擎（协调环境、Agent、策略管理器）
- `run()`：仿真主循环
- `step()`：单步执行
- 事件回调机制（on_step_start/end, on_allocation, on_conflict）

### 2.6 统计收集 (statistics.py)

**职责**：收集和分析仿真数据

- `StatisticsCollector`：统计收集器
- 跟踪请求、分配、冲突、等待时间等指标
- 生成冲突时间线、科室统计

### 2.7 冲突检测 (conflict_detector.py)

**职责**：检测床位分配冲突

- `ConflictDetector`：冲突检测器
- 重床检测、优先级冲突、公平性违规检测
- 生成冲突报告和建议

### 2.8 报告生成 (report_generator.py)

**职责**：生成多种格式报告

- `ReportGenerator`：报告生成器
- 文本报告、HTML 报告（支持交互）
- 冲突时间线、科室汇总

### 2.9 可视化 (visualizer.py)

**职责**：生成图表

- `Visualizer`：可视化器
- 冲突时间线、科室利用率柱状图、热力图、等待队列趋势图
- 支持中文字体和医院场景配色

## 3. 数据流

```
配置加载
    ↓
Agent 初始化 (注册到 Environment)
    ↓
仿真循环 (run)
    ↓
┌──────────────────────────────────────┐
│  step()                               │
│  1. Agent 生成床位请求                │
│  2. Environment 处理床位分配          │
│  3. 模拟患者出院（床位释放）           │
│  4. 记录事件历史                       │
│  5. 推进时间步                        │
└──────────────────────────────────────┘
    ↓
统计收集 (StatisticsCollector)
    ↓
冲突检测 (ConflictDetector)
    ↓
报告生成 + 可视化
```

## 4. 扩展点

### 4.1 新增 Agent 策略

1. 在 `agent_strategy.py` 中继承 `Strategy` 基类
2. 实现 `should_request()` 方法
3. 在 `StrategyFactory` 中注册新策略

### 4.2 新增冲突检测类型

1. 在 `conflict_detector.py` 中添加检测方法
2. 更新 `generate_conflict_report()` 方法

### 4.3 新增报告格式

1. 在 `report_generator.py` 中添加生成方法
2. 支持 JSON/CSV 等格式导出

## 5. 目录结构

```
bed-allocation-multiagent-simulator/
├── config_manager.py  # 配置管理
├── models.py         # 数据模型
├── agent_strategy.py  # 策略引擎
├── environment.py    # 仿真环境
├── simulation_engine.py # 仿真引擎
├── statistics.py     # 统计收集
├── conflict_detector.py # 冲突检测
├── report_generator.py  # 报告生成
├── visualizer.py     # 可视化
├── cli.py            # CLI 接口
├── main.py          # 主入口
├── data/            # 配置和数据
├── docs/            # 项目文档
└── tests/           # 测试
```
