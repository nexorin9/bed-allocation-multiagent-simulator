# Multi-Agent Hospital Bed Allocation Simulation & Conflict Early Warning System

## Project Overview

This project is a **multi-agent simulation system** that simulates how head nurses from various hospital departments compete for mobile beds, predicts high-conflict time periods, and helps the inpatient management department allocate resources in advance.

### Core Features

- **Environment Modeling**: Bed resource pool management with support for multiple departments and bed types
- **Agent Strategy Engine**: Implements multiple negotiation strategies for head nurses (aggressive/conservative/fair)
- **Simulation Runner**: Configurable steps, parameters, and random seeds
- **Conflict Detection & Early Warning**: Identifies bed competition, priority conflicts, and other anomalies
- **Visualization Reports**: Text reports, HTML visualization, statistical charts

### Tech Stack

- Python 3.8+ (core engine)
- PyYAML (configuration management)
- Matplotlib + Seaborn (visualization)
- Click (CLI interface)

### Use Cases

- Inpatient Management Department: Predict bed shortage periods and allocate resources in advance
- Medical Affairs Department: Evaluate inter-departmental bed coordination efficiency
- Hospital Operations Analysis: Optimize bed resource allocation

## Quick Start

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Run Simulation

```bash
python main.py run --config data/config_default.yaml
```

### Generate Report

```bash
python main.py report --output output/report.html
```

## Project Structure

```
bed-allocation-multiagent-simulator/
├── README.md           # This file
├── .gitignore         # Git ignore configuration
├── requirements.txt   # Dependencies
├── main.py           # Main program entry
├── cli.py            # CLI interface
├── config_manager.py  # Configuration manager
├── models.py         # Data models
├── agent_strategy.py  # Agent strategy engine
├── environment.py    # Simulation environment
├── simulation_engine.py # Simulation engine
├── statistics.py     # Statistics collector
├── conflict_detector.py # Conflict detection
├── report_generator.py  # Report generator
├── visualizer.py     # Visualization module
├── logger.py         # Logging module
├── exceptions.py     # Exception definitions
├── validate_config.py # Configuration validation script
├── sensitivity_analysis.py # Parameter sensitivity analysis
├── compare_runs.py   # Results comparison tool
├── quick_verify.py   # Quick verification script
├── data/             # Configuration and data directory
│   ├── config_default.yaml
│   └── ...
├── docs/             # Project documentation
│   ├── ARCHITECTURE.md  # Architecture design
│   ├── ALGORITHM.md     # Algorithm documentation
│   └── STRATEGY.md      # Strategy documentation
├── logs/             # Log directory
└── tests/            # Test directory
```

## Documentation

See the `docs/` directory for detailed technical documentation:

- [ARCHITECTURE.md](docs/ARCHITECTURE.md) - System architecture design
- [ALGORITHM.md](docs/ALGORITHM.md) - Core algorithm documentation
- [STRATEGY.md](docs/STRATEGY.md) - Agent strategy details

## Configuration

Configuration files use YAML format with main parameters including:

- `departments`: Department list and bed requirements
- `agents`: Head nurse Agent configuration (strategy type, priority)
- `simulation`: Simulation parameters (steps, random seed)
- `resources`: Bed resource pool configuration

See `data/config_default.yaml` for details.

## Usage Examples

### 1. Initialize Example Configuration

```bash
python main.py init
```

### 2. Run Simulation

```bash
# Use default configuration
python main.py run

# Use custom configuration
python main.py run --config my_config.yaml --steps 100

# Pause/resume
python main.py run --pause-after 50
```

### 3. Generate Report

```bash
# Text report
python main.py report --format text

# HTML report
python main.py report --format html --output report.html
```

### 4. Visualization

```bash
python main.py visualize --type timeline
python main.py visualize --type heatmap
```

## Strategy Documentation

The system supports three Agent strategies:

1. **Aggressive Strategy**: Multiple requests, high priority, preemptive occupation
2. **Conservative Strategy**: Low priority, delayed requests, waiting for idle beds
3. **Fairness Strategy**: Round-robin allocation, considering needs of other departments

## Output Documentation

After simulation completes, the system outputs:

- **Conflict Report**: Conflict timeline, departments involved, conflict types
- **Statistical Summary**: Bed utilization rate, department satisfaction rate, waiting queue length
- **Visualization Charts**: Conflict heatmap, department comparison chart, timeline chart

## Development Guide

### Run Tests

```bash
pytest tests/ -v
```

### Run Quick Verification

```bash
python quick_verify.py
```

## Appendix

### Interactive HTML Report Features

Generated HTML reports support the following interactive features:

- **Collapsible Panels**: Click card headers to expand/collapse content
- **Hover Tips**: Hover over statistical values to view detailed explanations
- **Department Filter**: Department summary tables support filtering by department
- **Time Range Selector**: Can select time ranges in global statistics

### Report Output Examples

Text report example:
```
==============================================================
Multi-Agent Hospital Bed Allocation Simulation Report
==============================================================
Generated at: 2026-04-27 12:00:00

【Global Statistics】
----------------------------------------
  Total time steps:        100
  Total requests:          52
  Satisfied requests:      45
  ...
```

HTML Report: Open `report.html` in a browser to view the interactive visualization report.

## License

MIT License

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
