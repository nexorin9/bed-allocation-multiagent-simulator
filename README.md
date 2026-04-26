# 住院床位多智能体博弈仿真与冲突预警系统

## 项目介绍

本项目是一个**多智能体仿真系统**，用于模拟医院各科室护士长对机动床位的争夺策略，预测床位冲突高发时段，帮助住院管理部门提前调配资源。

### 核心功能

- **环境建模**：床位资源池管理，支持多科室、多类型床位
- **Agent 策略引擎**：实现多种护士长协商策略（激进/保守/公平）
- **仿真运行器**：可配置步数、参数、随机种子
- **冲突检测与预警**：识别床位争夺、优先级冲突等异常
- **可视化报告**：文本报告、HTML 可视化、统计图表

### 技术栈

- Python 3.8+（核心引擎）
- PyYAML（配置管理）
- Matplotlib + Seaborn（可视化）
- Click（CLI 接口）

### 适用场景

- 住院管理部门：预测床位紧张时段，提前调配
- 医务科：评估科室间床位协调效率
- 医院运营分析：优化床位资源配置

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 运行仿真

```bash
python main.py run --config data/config_default.yaml
```

### 生成报告

```bash
python main.py report --output output/report.html
```

## 项目结构

```
bed-allocation-multiagent-simulator/
├── README.md           # 本文件
├── .gitignore         # Git 忽略配置
├── requirements.txt   # 依赖清单
├── main.py           # 主程序入口
├── cli.py            # CLI 接口
├── config_manager.py  # 配置管理
├── models.py         # 数据模型
├── agent_strategy.py  # Agent 策略引擎
├── environment.py    # 仿真环境
├── simulation_engine.py # 仿真引擎
├── statistics.py     # 统计收集器
├── conflict_detector.py # 冲突检测
├── report_generator.py  # 报告生成器
├── visualizer.py     # 可视化模块
├── logger.py         # 日志模块
├── exceptions.py     # 异常类定义
├── validate_config.py # 配置验证脚本
├── sensitivity_analysis.py # 参数敏感度分析
├── compare_runs.py   # 结果对比工具
├── quick_verify.py   # 快速验证脚本
├── data/             # 配置和数据目录
│   ├── config_default.yaml
│   └── ...
├── docs/             # 项目文档
│   ├── ARCHITECTURE.md  # 架构设计
│   ├── ALGORITHM.md     # 算法说明
│   └── STRATEGY.md      # 策略说明
├── logs/             # 日志目录
└── tests/            # 测试目录
```

## 文档

详细技术文档请参阅 `docs/` 目录：

- [ARCHITECTURE.md](docs/ARCHITECTURE.md) - 系统架构设计
- [ALGORITHM.md](docs/ALGORITHM.md) - 核心算法说明
- [STRATEGY.md](docs/STRATEGY.md) - Agent 策略详解

## 配置说明

配置文件采用 YAML 格式，主要参数包括：

- `departments`：科室列表及床位需求
- `agents`：护士长 Agent 配置（策略类型、优先级）
- `simulation`：仿真参数（步数、随机种子）
- `resources`：床位资源池配置

详见 `data/config_default.yaml`。

## 使用示例

### 1. 初始化示例配置

```bash
python main.py init
```

### 2. 运行仿真

```bash
# 使用默认配置
python main.py run

# 使用自定义配置
python main.py run --config my_config.yaml --steps 100

# 暂停/恢复
python main.py run --pause-after 50
```

### 3. 生成报告

```bash
# 文本报告
python main.py report --format text

# HTML 报告
python main.py report --format html --output report.html
```

### 4. 可视化

```bash
python main.py visualize --type timeline
python main.py visualize --type heatmap
```

## 策略说明

系统支持三种 Agent 策略：

1. **激进策略 (Aggressive)**：多次请求、高优先级、优先抢占
2. **保守策略 (Conservative)**：低优先级、延迟请求、等待空闲
3. **公平策略 (Fairness)**：轮询分配、考虑其他科室需求

## 输出说明

仿真结束后，系统输出：

- **冲突报告**：冲突时间线、涉及科室、冲突类型
- **统计摘要**：床位利用率、各科室满足率、等待队列长度
- **可视化图表**：冲突热力图、科室对比图、时间线图

## 开发指南

### 运行测试

```bash
pytest tests/ -v
```

### 运行快速验证

```bash
python quick_verify.py
```

## 附录

### 交互式 HTML 报告功能

生成的 HTML 报告支持以下交互功能：

- **折叠面板**：点击卡片标题栏可展开/折叠内容
- **悬浮提示**：鼠标悬停在统计数值上可查看详细说明
- **科室筛选**：科室汇总表格支持按科室筛选显示
- **时间范围选择器**：可在全局统计中选择时间范围

### 报告输出示例

文本报告示例：
```
==============================================================
住院床位多智能体博弈仿真报告
==============================================================
生成时间: 2026-04-27 12:00:00

【全局统计】
----------------------------------------
  总时间步数:        100
  总请求数:          52
  已满足请求数:      45
  ...
```

HTML 报告：在浏览器中打开 `report.html` 即可查看带交互的可视化报告。

## 许可证

MIT License

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
