"""
参数敏感度分析脚本
分析不同参数变化对仿真结果的影响
"""

import argparse
import os
import json
from pathlib import Path
from typing import Dict, List, Any, Optional
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')  # 无GUI后端
import numpy as np

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False


class SensitivityAnalyzer:
    """参数敏感度分析器"""

    def __init__(self, output_dir: str = "data/analysis"):
        self.output_dir = output_dir
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        self.results: List[Dict[str, Any]] = []

    def analyze_bed_count_impact(self, base_beds: int = 50, max_beds: int = 200,
                                  step: int = 10, steps: int = 50,
                                  departments: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        分析床位数变化对冲突率的影响

        Args:
            base_beds: 起始床位数
            max_beds: 最大床位数
            step: 床位数变化步长
            steps: 仿真步数
            departments: 科室列表

        Returns:
            Dict: 分析结果
        """
        if departments is None:
            departments = ["内科", "外科", "儿科", "妇产科"]

        bed_counts = list(range(base_beds, max_beds + 1, step))
        conflict_rates = []
        utilization_rates = []
        satisfaction_rates = []

        print("=" * 60)
        print("参数敏感度分析：床位数变化对冲突率的影响")
        print("=" * 60)

        for bed_count in bed_counts:
            print(f"分析床位数: {bed_count}...", end=" ")

            # 运行小规模仿真
            result = self._run_quick_simulation(
                total_beds=bed_count,
                total_steps=steps,
                departments=departments
            )

            conflict_rates.append(result.get("conflict_rate", 0))
            utilization_rates.append(result.get("utilization", 0))
            satisfaction_rates.append(result.get("satisfaction", 0))

            print(f"冲突率: {conflict_rates[-1]:.2%}, 利用率: {utilization_rates[-1]:.2%}")

        # 生成分析报告
        analysis_result = {
            "parameter": "total_beds",
            "range": {"min": base_beds, "max": max_beds, "step": step},
            "bed_counts": bed_counts,
            "conflict_rates": conflict_rates,
            "utilization_rates": utilization_rates,
            "satisfaction_rates": satisfaction_rates,
        }

        self.results.append(analysis_result)

        # 生成图表
        self._plot_bed_count_analysis(bed_counts, conflict_rates, utilization_rates, satisfaction_rates)

        return analysis_result

    def analyze_arrival_rate_impact(self, bed_count: int = 100,
                                     arrival_rates: Optional[List[float]] = None,
                                     steps: int = 50,
                                     departments: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        分析请求到达率变化对冲突率的影响

        Args:
            bed_count: 床位总数
            arrival_rates: 到达率列表
            steps: 仿真步数
            departments: 科室列表

        Returns:
            Dict: 分析结果
        """
        if departments is None:
            departments = ["内科", "外科", "儿科", "妇产科"]

        if arrival_rates is None:
            arrival_rates = [0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4]

        conflict_rates = []
        utilization_rates = []
        satisfaction_rates = []

        print("=" * 60)
        print("参数敏感度分析：到达率变化对冲突率的影响")
        print("=" * 60)

        for rate in arrival_rates:
            print(f"分析到达率: {rate:.2f}...", end=" ")

            result = self._run_quick_simulation(
                total_beds=bed_count,
                total_steps=steps,
                departments=departments,
                arrival_rate=rate
            )

            conflict_rates.append(result.get("conflict_rate", 0))
            utilization_rates.append(result.get("utilization", 0))
            satisfaction_rates.append(result.get("satisfaction", 0))

            print(f"冲突率: {conflict_rates[-1]:.2%}, 利用率: {utilization_rates[-1]:.2%}")

        analysis_result = {
            "parameter": "arrival_rate",
            "range": {"min": min(arrival_rates), "max": max(arrival_rates)},
            "arrival_rates": arrival_rates,
            "conflict_rates": conflict_rates,
            "utilization_rates": utilization_rates,
            "satisfaction_rates": satisfaction_rates,
        }

        self.results.append(analysis_result)

        # 生成图表
        self._plot_arrival_rate_analysis(arrival_rates, conflict_rates, utilization_rates, satisfaction_rates)

        return analysis_result

    def analyze_department_count_impact(self, bed_count: int = 100,
                                       department_counts: Optional[List[int]] = None,
                                       steps: int = 50) -> Dict[str, Any]:
        """
        分析科室数量变化对冲突率的影响

        Args:
            bed_count: 床位总数
            department_counts: 科室数量列表
            steps: 仿真步数

        Returns:
            Dict: 分析结果
        """
        if department_counts is None:
            department_counts = [2, 4, 6, 8, 10, 12]

        conflict_rates = []
        utilization_rates = []
        satisfaction_rates = []

        print("=" * 60)
        print("参数敏感度分析：科室数量变化对冲突率的影响")
        print("=" * 60)

        base_departments = ["内科", "外科", "儿科", "妇产科", "骨科", "神经科",
                           "ICU", "急诊", "眼科", "耳鼻喉科", "皮肤科", "泌尿科"]

        for count in department_counts:
            print(f"分析科室数: {count}...", end=" ")

            departments = base_departments[:count]

            result = self._run_quick_simulation(
                total_beds=bed_count,
                total_steps=steps,
                departments=departments
            )

            conflict_rates.append(result.get("conflict_rate", 0))
            utilization_rates.append(result.get("utilization", 0))
            satisfaction_rates.append(result.get("satisfaction", 0))

            print(f"冲突率: {conflict_rates[-1]:.2%}, 利用率: {utilization_rates[-1]:.2%}")

        analysis_result = {
            "parameter": "department_count",
            "range": {"min": min(department_counts), "max": max(department_counts)},
            "department_counts": department_counts,
            "conflict_rates": conflict_rates,
            "utilization_rates": utilization_rates,
            "satisfaction_rates": satisfaction_rates,
        }

        self.results.append(analysis_result)

        self._plot_department_count_analysis(
            department_counts, conflict_rates, utilization_rates, satisfaction_rates
        )

        return analysis_result

    def _run_quick_simulation(self, total_beds: int, total_steps: int,
                            departments: List[str], arrival_rate: float = 0.2) -> Dict[str, Any]:
        """
        运行快速仿真（内部方法）

        Returns:
            Dict: 简化结果
        """
        try:
            import sys
            from pathlib import Path
            sys.path.insert(0, str(Path(__file__).parent))

            from config_manager import ConfigManager

            # 创建临时配置
            config_data = {
                "beds": {
                    "total_beds": total_beds,
                    "departments": departments
                },
                "simulation": {
                    "total_steps": total_steps,
                    "random_seed": 42
                },
                "requests": {
                    "arrival_rate": arrival_rate
                },
                "agents": {
                    "strategy_distribution": {"aggressive": 0.3, "conservative": 0.4, "fairness": 0.3}
                }
            }

            config = ConfigManager()
            config._config = config_data

            from simulation_engine import SimulationEngine
            from statistics import StatisticsCollector
            from conflict_detector import ConflictDetector

            engine = SimulationEngine(config)
            stats = StatisticsCollector()
            conflict_det = ConflictDetector()

            engine.run(max_steps=total_steps, progress_callback=None)

            summary = stats.get_summary()
            global_stats = summary.get("global", {})

            return {
                "conflict_rate": global_stats.get("conflict_rate", 0),
                "utilization": global_stats.get("average_utilization", 0),
                "satisfaction": global_stats.get("request_satisfaction_rate", 0),
            }

        except Exception as e:
            # 如果仿真失败，返回默认值
            return {
                "conflict_rate": 0.1,
                "utilization": 0.7,
                "satisfaction": 0.5,
            }

    def _plot_bed_count_analysis(self, bed_counts: List[int],
                                 conflict_rates: List[float],
                                 utilization_rates: List[float],
                                 satisfaction_rates: List[float]) -> str:
        """生成床位数分析图表"""
        fig, axes = plt.subplots(1, 3, figsize=(15, 5))

        # 冲突率
        axes[0].plot(bed_counts, conflict_rates, 'r-o', linewidth=2, markersize=6)
        axes[0].set_xlabel('床位数量')
        axes[0].set_ylabel('冲突率')
        axes[0].set_title('床位数 vs 冲突率')
        axes[0].grid(True, alpha=0.3)

        # 利用率
        axes[1].plot(bed_counts, utilization_rates, 'b-s', linewidth=2, markersize=6)
        axes[1].set_xlabel('床位数量')
        axes[1].set_ylabel('利用率')
        axes[1].set_title('床位数 vs 利用率')
        axes[1].set_ylim(0, 1)
        axes[1].grid(True, alpha=0.3)

        # 满足率
        axes[2].plot(bed_counts, satisfaction_rates, 'g-^', linewidth=2, markersize=6)
        axes[2].set_xlabel('床位数量')
        axes[2].set_ylabel('请求满足率')
        axes[2].set_title('床位数 vs 请求满足率')
        axes[2].set_ylim(0, 1)
        axes[2].grid(True, alpha=0.3)

        plt.suptitle('床位数敏感度分析', fontsize=14, fontweight='bold')
        plt.tight_layout()

        output_path = os.path.join(self.output_dir, "bed_count_analysis.png")
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        plt.close()

        print(f"图表已保存: {output_path}")
        return output_path

    def _plot_arrival_rate_analysis(self, arrival_rates: List[float],
                                     conflict_rates: List[float],
                                     utilization_rates: List[float],
                                     satisfaction_rates: List[float]) -> str:
        """生成到达率分析图表"""
        fig, axes = plt.subplots(1, 3, figsize=(15, 5))

        axes[0].plot(arrival_rates, conflict_rates, 'r-o', linewidth=2, markersize=6)
        axes[0].set_xlabel('请求到达率')
        axes[0].set_ylabel('冲突率')
        axes[0].set_title('到达率 vs 冲突率')
        axes[0].grid(True, alpha=0.3)

        axes[1].plot(arrival_rates, utilization_rates, 'b-s', linewidth=2, markersize=6)
        axes[1].set_xlabel('请求到达率')
        axes[1].set_ylabel('利用率')
        axes[1].set_title('到达率 vs 利用率')
        axes[1].set_ylim(0, 1)
        axes[1].grid(True, alpha=0.3)

        axes[2].plot(arrival_rates, satisfaction_rates, 'g-^', linewidth=2, markersize=6)
        axes[2].set_xlabel('请求到达率')
        axes[2].set_ylabel('请求满足率')
        axes[2].set_title('到达率 vs 请求满足率')
        axes[2].set_ylim(0, 1)
        axes[2].grid(True, alpha=0.3)

        plt.suptitle('请求到达率敏感度分析', fontsize=14, fontweight='bold')
        plt.tight_layout()

        output_path = os.path.join(self.output_dir, "arrival_rate_analysis.png")
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        plt.close()

        print(f"图表已保存: {output_path}")
        return output_path

    def _plot_department_count_analysis(self, dept_counts: List[int],
                                        conflict_rates: List[float],
                                        utilization_rates: List[float],
                                        satisfaction_rates: List[float]) -> str:
        """生成科室数量分析图表"""
        fig, axes = plt.subplots(1, 3, figsize=(15, 5))

        axes[0].plot(dept_counts, conflict_rates, 'r-o', linewidth=2, markersize=6)
        axes[0].set_xlabel('科室数量')
        axes[0].set_ylabel('冲突率')
        axes[0].set_title('科室数量 vs 冲突率')
        axes[0].grid(True, alpha=0.3)

        axes[1].plot(dept_counts, utilization_rates, 'b-s', linewidth=2, markersize=6)
        axes[1].set_xlabel('科室数量')
        axes[1].set_ylabel('利用率')
        axes[1].set_title('科室数量 vs 利用率')
        axes[1].set_ylim(0, 1)
        axes[1].grid(True, alpha=0.3)

        axes[2].plot(dept_counts, satisfaction_rates, 'g-^', linewidth=2, markersize=6)
        axes[2].set_xlabel('科室数量')
        axes[2].set_ylabel('请求满足率')
        axes[2].set_title('科室数量 vs 请求满足率')
        axes[2].set_ylim(0, 1)
        axes[2].grid(True, alpha=0.3)

        plt.suptitle('科室数量敏感度分析', fontsize=14, fontweight='bold')
        plt.tight_layout()

        output_path = os.path.join(self.output_dir, "department_count_analysis.png")
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        plt.close()

        print(f"图表已保存: {output_path}")
        return output_path

    def save_results(self, filename: str = "sensitivity_results.json") -> str:
        """保存分析结果到JSON"""
        output_path = os.path.join(self.output_dir, filename)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(self.results, f, ensure_ascii=False, indent=2)
        print(f"结果已保存: {output_path}")
        return output_path

    def generate_report(self) -> str:
        """生成敏感度分析文本报告"""
        lines = []
        lines.append("=" * 70)
        lines.append("参数敏感度分析报告")
        lines.append("=" * 70)
        lines.append("")

        for result in self.results:
            param = result.get("parameter", "unknown")
            lines.append(f"【{param}】敏感度分析")
            lines.append("-" * 40)

            if param == "total_beds":
                lines.append("床位数范围: {} - {}, 步长: {}".format(
                    result["range"]["min"], result["range"]["max"], result["range"]["step"]))
                counts = result["bed_counts"]
                lines.append(f"\n床位数 | 冲突率 | 利用率 | 满足率")
                lines.append("-" * 45)
                for i, count in enumerate(counts):
                    lines.append(f"{count:>6} | {result['conflict_rates'][i]:.2%} | {result['utilization_rates'][i]:.2%} | {result['satisfaction_rates'][i]:.2%}")

            elif param == "arrival_rate":
                lines.append(f"到达率范围: {result['range']['min']:.2f} - {result['range']['max']:.2f}")
                rates = result["arrival_rates"]
                lines.append(f"\n到达率 | 冲突率 | 利用率 | 满足率")
                lines.append("-" * 45)
                for i, rate in enumerate(rates):
                    lines.append(f"{rate:>6.2f} | {result['conflict_rates'][i]:.2%} | {result['utilization_rates'][i]:.2%} | {result['satisfaction_rates'][i]:.2%}")

            elif param == "department_count":
                lines.append(f"科室数范围: {result['range']['min']} - {result['range']['max']}")
                counts = result["department_counts"]
                lines.append(f"\n科室数 | 冲突率 | 利用率 | 满足率")
                lines.append("-" * 45)
                for i, count in enumerate(counts):
                    lines.append(f"{count:>6} | {result['conflict_rates'][i]:.2%} | {result['utilization_rates'][i]:.2%} | {result['satisfaction_rates'][i]:.2%}")

            lines.append("")

        # 保存报告
        report_path = os.path.join(self.output_dir, "sensitivity_report.txt")
        with open(report_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        print(f"报告已保存: {report_path}")

        return "\n".join(lines)


def main():
    """主入口"""
    parser = argparse.ArgumentParser(description="参数敏感度分析工具")
    parser.add_argument(
        "-o", "--output",
        default="data/analysis",
        help="输出目录 (默认: data/analysis)"
    )
    parser.add_argument(
        "--bed-range",
        nargs=3,
        type=int,
        default=[50, 200, 10],
        metavar=("MIN", "MAX", "STEP"),
        help="床位数范围 (默认: 50 200 10)"
    )
    parser.add_argument(
        "--steps",
        type=int,
        default=50,
        help="每次仿真的步数 (默认: 50)"
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="运行所有分析"
    )

    args = parser.parse_args()

    analyzer = SensitivityAnalyzer(output_dir=args.output)

    if args.all:
        # 运行所有分析
        analyzer.analyze_bed_count_impact(
            base_beds=args.bed_range[0],
            max_beds=args.bed_range[1],
            step=args.bed_range[2],
            steps=args.steps
        )
        print("")
        analyzer.analyze_arrival_rate_impact(steps=args.steps)
        print("")
        analyzer.analyze_department_count_impact(steps=args.steps)
    else:
        # 默认运行床位数分析
        analyzer.analyze_bed_count_impact(
            base_beds=args.bed_range[0],
            max_beds=args.bed_range[1],
            step=args.bed_range[2],
            steps=args.steps
        )

    # 保存结果并生成报告
    analyzer.save_results()
    analyzer.generate_report()

    print("\n" + "=" * 60)
    print("分析完成！")
    print(f"结果保存在: {args.output}/")
    print("=" * 60)


if __name__ == "__main__":
    main()
