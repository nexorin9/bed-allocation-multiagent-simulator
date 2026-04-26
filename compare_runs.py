"""
仿真结果对比工具
比较多次仿真结果，找出最优策略配置
"""

import argparse
import os
import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass


@dataclass
class RunResult:
    """单次仿真结果"""
    name: str
    total_steps: int
    total_requests: int
    fulfilled_requests: int
    rejected_requests: int
    conflict_count: int
    conflict_rate: float
    avg_utilization: float
    fairness_index: float
    satisfaction_rate: float
    raw_data: Dict[str, Any]


class CompareRuns:
    """仿真结果对比器"""

    def __init__(self):
        self.runs: List[RunResult] = []

    def load_run(self, filepath: str, name: Optional[str] = None) -> bool:
        """
        加载单次仿真结果

        Args:
            filepath: 结果文件路径
            name: 结果名称（用于标识）

        Returns:
            bool: 加载是否成功
        """
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)

            stats = data.get("statistics", {})
            global_stats = data.get("final_state", {}).get("statistics", {})

            run = RunResult(
                name=name or os.path.basename(filepath),
                total_steps=data.get("final_state", {}).get("current_step", 0),
                total_requests=stats.get("total_allocations", 0) + stats.get("total_rejections", 0),
                fulfilled_requests=stats.get("total_allocations", 0),
                rejected_requests=stats.get("total_rejections", 0),
                conflict_count=stats.get("total_conflicts", 0),
                conflict_rate=stats.get("conflict_rate", 0),
                avg_utilization=stats.get("average_utilization", 0),
                fairness_index=data.get("fairness_index", 0.5),
                satisfaction_rate=stats.get("request_satisfaction_rate", 0),
                raw_data=data
            )

            self.runs.append(run)
            return True

        except Exception as e:
            print(f"[错误] 加载失败 {filepath}: {e}")
            return False

    def load_runs_from_dir(self, directory: str, pattern: str = "*.json") -> int:
        """
        从目录批量加载仿真结果

        Args:
            directory: 目录路径
            pattern: 文件匹配模式

        Returns:
            int: 成功加载的数量
        """
        path = Path(directory)
        count = 0

        for filepath in sorted(path.glob(pattern)):
            if self.load_run(str(filepath)):
                count += 1

        return count

    def compare(self) -> Dict[str, Any]:
        """
        对比所有加载的仿真结果

        Returns:
            Dict: 对比结果
        """
        if not self.runs:
            return {"error": "没有可对比的仿真结果"}

        # 计算各维度排名
        conflict_ranking = sorted(
            self.runs, key=lambda r: r.conflict_rate
        )
        utilization_ranking = sorted(
            self.runs, key=lambda r: r.avg_utilization, reverse=True
        )
        fairness_ranking = sorted(
            self.runs, key=lambda r: r.fairness_index, reverse=True
        )
        satisfaction_ranking = sorted(
            self.runs, key=lambda r: r.satisfaction_rate, reverse=True
        )

        # 计算综合得分
        for run in self.runs:
            # 综合得分 = (1-冲突率)*0.3 + 利用率*0.2 + 公平性*0.2 + 满足率*0.3
            run综合得分 = (
                (1 - run.conflict_rate) * 0.3 +
                run.avg_utilization * 0.2 +
                run.fairness_index * 0.2 +
                run.satisfaction_rate * 0.3
            )
            run.score = run综合得分

        overall_ranking = sorted(self.runs, key=lambda r: r.score, reverse=True)

        return {
            "conflict_ranking": [
                {"name": r.name, "value": r.conflict_rate}
                for r in conflict_ranking
            ],
            "utilization_ranking": [
                {"name": r.name, "value": r.avg_utilization}
                for r in utilization_ranking
            ],
            "fairness_ranking": [
                {"name": r.name, "value": r.fairness_index}
                for r in fairness_ranking
            ],
            "satisfaction_ranking": [
                {"name": r.name, "value": r.satisfaction_rate}
                for r in satisfaction_ranking
            ],
            "overall_ranking": [
                {"name": r.name, "score": r.score}
                for r in overall_ranking
            ],
            "best_conflict": conflict_ranking[0].name,
            "best_utilization": utilization_ranking[0].name,
            "best_fairness": fairness_ranking[0].name,
            "best_overall": overall_ranking[0].name,
        }

    def generate_report(self) -> str:
        """
        生成对比报告

        Returns:
            str: 报告文本
        """
        if not self.runs:
            return "没有可对比的仿真结果"

        comparison = self.compare()

        lines = []
        lines.append("=" * 70)
        lines.append("仿真结果对比报告")
        lines.append("=" * 70)
        lines.append("")

        # 基本信息
        lines.append(f"对比仿真次数: {len(self.runs)}")
        lines.append("")

        # 各维度排名
        lines.append("【冲突率排名】（越低越好）")
        lines.append("-" * 40)
        for i, item in enumerate(comparison["conflict_ranking"], 1):
            lines.append(f"  {i}. {item['name']}: {item['value']:.2%}")
        lines.append("")

        lines.append("【利用率排名】（越高越好）")
        lines.append("-" * 40)
        for i, item in enumerate(comparison["utilization_ranking"], 1):
            lines.append(f"  {i}. {item['name']}: {item['value']:.2%}")
        lines.append("")

        lines.append("【公平性排名】（越高越好）")
        lines.append("-" * 40)
        for i, item in enumerate(comparison["fairness_ranking"], 1):
            lines.append(f"  {i}. {item['name']}: {item['value']:.2f}")
        lines.append("")

        lines.append("【满足率排名】（越高越好）")
        lines.append("-" * 40)
        for i, item in enumerate(comparison["satisfaction_ranking"], 1):
            lines.append(f"  {i}. {item['name']}: {item['value']:.2%}")
        lines.append("")

        lines.append("【综合排名】")
        lines.append("-" * 40)
        for i, item in enumerate(comparison["overall_ranking"], 1):
            lines.append(f"  {i}. {item['name']}: {item['score']:.4f}")
        lines.append("")

        # 最优推荐
        lines.append("【最优配置推荐】")
        lines.append("-" * 40)
        lines.append(f"  最低冲突率: {comparison['best_conflict']}")
        lines.append(f"  最高利用率: {comparison['best_utilization']}")
        lines.append(f"  最高公平性: {comparison['best_fairness']}")
        lines.append(f"  综合最优: {comparison['best_overall']}")
        lines.append("")

        lines.append("=" * 70)

        return "\n".join(lines)

    def save_report(self, output_path: str) -> str:
        """
        保存对比报告

        Args:
            output_path: 输出文件路径

        Returns:
            str: 保存的文件路径
        """
        report = self.generate_report()
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(report)
        return output_path

    def get_table(self) -> str:
        """
        获取对比表格

        Returns:
            str: CSV格式表格
        """
        if not self.runs:
            return ""

        lines = []
        lines.append("名称,总步数,总请求,满足,拒绝,冲突数,冲突率,利用率,公平性,满足率,综合得分")

        for run in self.runs:
            lines.append(
                f"{run.name},{run.total_steps},{run.total_requests},"
                f"{run.fulfilled_requests},{run.rejected_requests},"
                f"{run.conflict_count},{run.conflict_rate:.4f},"
                f"{run.avg_utilization:.4f},{run.fairness_index:.4f},"
                f"{run.satisfaction_rate:.4f},{run.score:.4f}"
            )

        return "\n".join(lines)


def main():
    """主入口"""
    parser = argparse.ArgumentParser(description="仿真结果对比工具")
    parser.add_argument(
        "-d", "--dir",
        default="output",
        help="仿真结果目录 (默认: output)"
    )
    parser.add_argument(
        "-o", "--output",
        default="output/comparison_report.txt",
        help="报告输出路径 (默认: output/comparison_report.txt)"
    )
    parser.add_argument(
        "-n", "--name",
        action="append",
        dest="names",
        help="指定结果名称（可多次使用）"
    )
    parser.add_argument(
        "--csv",
        action="store_true",
        help="输出CSV格式"
    )

    args = parser.parse_args()

    comparer = CompareRuns()

    # 批量加载目录中的结果
    count = comparer.load_runs_from_dir(args.dir)

    if count == 0:
        print("[错误] 目录中没有找到仿真结果文件")
        print(f"提示: 请确保 {args.dir} 目录中存在 *.json 文件")
        return 1

    print(f"已加载 {count} 个仿真结果")

    if args.csv:
        # 输出CSV表格
        print("\n" + comparer.get_table())
    else:
        # 生成并保存报告
        report = comparer.generate_report()
        print("\n" + report)

        # 保存报告
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        comparer.save_report(args.output)
        print(f"\n报告已保存: {args.output}")

    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
