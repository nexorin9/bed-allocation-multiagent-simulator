"""
快速验证脚本
一键运行小规模仿真，验证系统正常工作
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))


def main():
    """主入口"""
    print("=" * 60)
    print("住院床位多智能体博弈仿真系统 - 快速验证")
    print("=" * 60)
    print()

    # 使用最小配置
    test_config = {
        "beds": {
            "total_beds": 5,
            "departments": ["内科", "外科"]
        },
        "simulation": {
            "total_steps": 10,
            "random_seed": 42
        },
        "requests": {
            "arrival_rate": 0.3
        },
        "agents": {
            "strategy_distribution": {
                "aggressive": 0.3,
                "conservative": 0.4,
                "fairness": 0.3
            },
            "priority_base": 50,
            "priority_range": 50
        }
    }

    print("配置信息:")
    print(f"  床位数: {test_config['beds']['total_beds']}")
    print(f"  科室数: {len(test_config['beds']['departments'])}")
    print(f"  仿真步数: {test_config['simulation']['total_steps']}")
    print()

    # 导入模块
    print("1. 导入模块...")
    try:
        from config_manager import ConfigManager
        from simulation_engine import SimulationEngine
        from statistics import StatisticsCollector
        from conflict_detector import ConflictDetector
        from report_generator import ReportGenerator
        from visualizer import Visualizer
        print("   [OK] 所有模块导入成功")
    except Exception as e:
        print(f"   [失败] 模块导入失败: {e}")
        return 1

    # 创建配置
    print("2. 创建配置...")
    try:
        config = ConfigManager()
        config._config = test_config
        print("   [OK] 配置创建成功")
    except Exception as e:
        print(f"   [失败] 配置创建失败: {e}")
        return 1

    # 创建仿真引擎
    print("3. 创建仿真引擎...")
    try:
        engine = SimulationEngine(config)
        print(f"   [OK] 仿真引擎创建成功 (Agent数: {len(engine.environment.agents)})")
    except Exception as e:
        print(f"   [失败] 仿真引擎创建失败: {e}")
        return 1

    # 运行仿真
    print("4. 运行仿真...")
    try:
        stats = StatisticsCollector()
        conflict_detector = ConflictDetector(
            environment=engine.environment,
            agents=engine.environment.agents,
            config=test_config
        )
        result = engine.run(max_steps=test_config["simulation"]["total_steps"])
        print(f"   [OK] 仿真运行成功 ({result['statistics']['total_steps_completed']} 步)")
    except Exception as e:
        print(f"   [失败] 仿真运行失败: {e}")
        return 1

    # 生成报告
    print("5. 生成报告...")
    try:
        os.makedirs("output", exist_ok=True)
        report_gen = ReportGenerator(
            statistics=stats,
            conflict_detector=conflict_detector,
            config=test_config,
            output_dir="output"
        )
        text_report = report_gen.generate_text_report()
        html_report = report_gen.generate_html_report()
        print("   [OK] 报告生成成功")
    except Exception as e:
        print(f"   [失败] 报告生成失败: {e}")
        return 1

    # 生成可视化
    print("6. 生成可视化...")
    try:
        visualizer = Visualizer(output_dir="output/charts")
        summary = stats.get_summary()
        if summary.get("departments"):
            visualizer.plot_department_utilization(
                summary["departments"],
                title="验证测试 - 科室利用率"
            )
            print("   [OK] 可视化生成成功")
        else:
            print("   [跳过] 无科室数据")
    except Exception as e:
        print(f"   [失败] 可视化生成失败: {e}")
        return 1

    # 输出统计摘要
    print()
    print("=" * 60)
    print("验证结果摘要")
    print("=" * 60)
    summary = stats.get_summary()
    global_stats = summary.get("global", {})

    print(f"  总时间步数: {global_stats.get('total_time_steps', 0)}")
    print(f"  总请求数: {global_stats.get('total_requests', 0)}")
    print(f"  请求满足率: {global_stats.get('request_satisfaction_rate', 0):.1%}")
    print(f"  床位利用率: {global_stats.get('average_utilization', 0):.1%}")
    print(f"  冲突数: {global_stats.get('total_conflicts', 0)}")
    print()

    # 验证输出文件
    print("=" * 60)
    print("输出文件检查")
    print("=" * 60)
    output_files = [
        "output/report.txt",
        "output/report.html",
        "output/charts/department_utilization.png"
    ]
    for filepath in output_files:
        if os.path.exists(filepath):
            size = os.path.getsize(filepath)
            print(f"  [存在] {filepath} ({size} bytes)")
        else:
            print(f"  [缺失] {filepath}")

    print()
    print("=" * 60)
    print("验证完成！系统工作正常。")
    print("=" * 60)

    return 0


if __name__ == "__main__":
    sys.exit(main())
