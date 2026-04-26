"""
命令行接口模块
提供CLI操作接口：运行仿真、查看报告、生成可视化、配置管理等
"""

import argparse
import sys
import os
from pathlib import Path
from typing import Optional

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from config_manager import ConfigManager, ConfigurationError, create_default_config_file
from simulation_engine import SimulationEngine
from statistics import StatisticsCollector
from conflict_detector import ConflictDetector
from report_generator import ReportGenerator
from visualizer import Visualizer


class CLI:
    """命令行接口主类"""

    def __init__(self):
        self.parser = self._build_parser()

    def _build_parser(self) -> argparse.ArgumentParser:
        """构建命令行解析器"""
        parser = argparse.ArgumentParser(
            prog="bed-sim",
            description="住院床位多智能体博弈仿真系统",
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
示例:
  bed-sim init                                    # 生成默认配置文件
  bed-sim run                                     # 使用默认配置运行仿真
  bed-sim run -c config.yaml -n 200               # 使用配置运行200步仿真
  bed-sim run --total-beds 150 --departments 内科,外科,儿科  # 自定义参数运行
  bed-sim report                                  # 查看最新报告
  bed-sim report -o text                          # 输出文本报告
  bed-sim visualize                               # 生成可视化图表
  bed-sim config show                             # 查看当前配置
  bed-sim config validate -c config.yaml           # 验证配置文件
            """
        )

        subparsers = parser.add_subparsers(dest="command", help="可用命令")

        # init 命令
        self._add_init_command(subparsers)

        # run 命令
        self._add_run_command(subparsers)

        # report 命令
        self._add_report_command(subparsers)

        # visualize 命令
        self._add_visualize_command(subparsers)

        # config 命令
        self._add_config_command(subparsers)

        return parser

    def _add_init_command(self, subparsers):
        """添加 init 子命令"""
        parser = subparsers.add_parser(
            "init",
            help="初始化项目，生成默认配置文件"
        )
        parser.add_argument(
            "-o", "--output",
            default="data/config_default.yaml",
            help="输出配置文件路径 (默认: data/config_default.yaml)"
        )
        parser.add_argument(
            "-f", "--format",
            choices=["yaml", "json"],
            default="yaml",
            help="配置文件格式 (默认: yaml)"
        )

    def _add_run_command(self, subparsers):
        """添加 run 子命令"""
        parser = subparsers.add_parser(
            "run",
            help="运行床位分配仿真"
        )

        # 配置文件
        parser.add_argument(
            "-c", "--config",
            default=None,
            help="配置文件路径 (YAML/JSON)"
        )

        # 仿真参数
        parser.add_argument(
            "-n", "--total-steps",
            type=int,
            default=None,
            help="仿真总步数"
        )
        parser.add_argument(
            "-b", "--total-beds",
            type=int,
            default=None,
            help="总床位数"
        )
        parser.add_argument(
            "-s", "--random-seed",
            type=int,
            default=None,
            help="随机种子"
        )
        parser.add_argument(
            "-d", "--departments",
            default=None,
            help="科室列表，逗号分隔"
        )
        parser.add_argument(
            "-a", "--arrival-rate",
            type=float,
            default=None,
            help="请求到达率 (0-1)"
        )

        # 输出控制
        parser.add_argument(
            "-o", "--output-dir",
            default="output",
            help="输出目录 (默认: output)"
        )
        parser.add_argument(
            "-q", "--quiet",
            action="store_true",
            help="静默模式，减少输出"
        )
        parser.add_argument(
            "--no-html",
            action="store_true",
            help="不生成HTML报告"
        )
        parser.add_argument(
            "--no-replay",
            action="store_true",
            help="不保存仿真回放"
        )

    def _add_report_command(self, subparsers):
        """添加 report 子命令"""
        parser = subparsers.add_parser(
            "report",
            help="查看仿真报告"
        )
        parser.add_argument(
            "-o", "--output",
            choices=["text", "html", "both"],
            default="text",
            help="报告输出格式 (默认: text)"
        )
        parser.add_argument(
            "-i", "--input",
            default=None,
            help="输入报告目录 (默认: output)"
        )
        parser.add_argument(
            "--show-conflicts",
            action="store_true",
            help="显示冲突详情"
        )
        parser.add_argument(
            "--show-departments",
            action="store_true",
            help="显示科室详情"
        )

    def _add_visualize_command(self, subparsers):
        """添加 visualize 子命令"""
        parser = subparsers.add_parser(
            "visualize",
            help="生成可视化图表"
        )
        parser.add_argument(
            "-i", "--input",
            default="output",
            help="输入数据目录 (默认: output)"
        )
        parser.add_argument(
            "-o", "--output-dir",
            default="output/charts",
            help="图表输出目录 (默认: output/charts)"
        )
        parser.add_argument(
            "--type",
            choices=["timeline", "utilization", "heatmap", "queue", "all"],
            default="all",
            help="可视化类型 (默认: all)"
        )
        parser.add_argument(
            "--format",
            choices=["png", "svg", "both"],
            default="png",
            help="图片格式 (默认: png)"
        )

    def _add_config_command(self, subparsers):
        """添加 config 子命令"""
        parser = subparsers.add_parser(
            "config",
            help="配置管理"
        )
        sub_subparsers = parser.add_subparsers(dest="config_action", help="配置操作")

        # config show
        show_parser = sub_subparsers.add_parser("show", help="显示当前配置")
        show_parser.add_argument(
            "-c", "--config",
            default=None,
            help="配置文件路径"
        )
        show_parser.add_argument(
            "-k", "--key",
            default=None,
            help="显示特定配置项 (如: simulation.total_steps)"
        )

        # config validate
        validate_parser = sub_subparsers.add_parser("validate", help="验证配置文件")
        validate_parser.add_argument(
            "-c", "--config",
            required=True,
            help="配置文件路径"
        )

        # config create
        create_parser = sub_subparsers.add_parser("create", help="创建配置文件")
        create_parser.add_argument(
            "-o", "--output",
            default="data/config_default.yaml",
            help="输出文件路径"
        )
        create_parser.add_argument(
            "-f", "--format",
            choices=["yaml", "json"],
            default="yaml",
            help="文件格式"
        )

    def run(self, args=None):
        """
        执行命令行

        Args:
            args: 命令行参数列表，None则使用sys.argv

        Returns:
            int: 退出码 (0成功，非0失败)
        """
        parsed = self.parser.parse_args(args)

        if parsed.command is None:
            self.parser.print_help()
            return 0

        try:
            if parsed.command == "init":
                return self._handle_init(parsed)
            elif parsed.command == "run":
                return self._handle_run(parsed)
            elif parsed.command == "report":
                return self._handle_report(parsed)
            elif parsed.command == "visualize":
                return self._handle_visualize(parsed)
            elif parsed.command == "config":
                return self._handle_config(parsed)
            else:
                self.parser.print_help()
                return 0
        except ConfigurationError as e:
            print(f"[配置错误] {e}", file=sys.stderr)
            return 1
        except FileNotFoundError as e:
            print(f"[文件未找到] {e}", file=sys.stderr)
            return 1
        except Exception as e:
            print(f"[错误] {e}", file=sys.stderr)
            if os.environ.get("DEBUG"):
                import traceback
                traceback.print_exc()
            return 1

    def _handle_init(self, args) -> int:
        """处理 init 命令"""
        output_path = args.output
        output_format = args.format

        # 确保目录存在
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)

        create_default_config_file(output_path)
        print(f"默认配置文件已创建: {output_path}")
        return 0

    def _handle_run(self, args) -> int:
        """处理 run 命令"""
        # 加载配置
        config = ConfigManager(args.config) if args.config else ConfigManager()

        # 命令行参数覆盖
        overrides = {}
        if args.total_steps is not None:
            overrides["total_steps"] = args.total_steps
        if args.total_beds is not None:
            overrides["total_beds"] = args.total_beds
        if args.random_seed is not None:
            overrides["random_seed"] = args.random_seed
        if args.departments is not None:
            overrides["departments"] = args.departments.split(",")
        if args.arrival_rate is not None:
            overrides["arrival_rate"] = args.arrival_rate

        if overrides:
            config.override_from_args(overrides)

        # 验证配置
        try:
            config.validate()
        except ConfigurationError as e:
            print(f"[配置验证失败]\n{e}", file=sys.stderr)
            return 1

        # 输出目录
        output_dir = args.output_dir
        os.makedirs(output_dir, exist_ok=True)

        # 打印配置信息
        if not args.quiet:
            print("=" * 60)
            print("住院床位多智能体博弈仿真系统")
            print("=" * 60)
            print(f"配置信息:")
            print(f"  总床位数: {config.get('beds.total_beds')}")
            print(f"  科室数: {len(config.get('beds.departments'))}")
            print(f"  仿真步数: {config.get('simulation.total_steps')}")
            print(f"  随机种子: {config.get('simulation.random_seed')}")
            print(f"  输出目录: {output_dir}")
            print("-" * 60)

        # 创建仿真引擎
        engine = SimulationEngine(config)

        # 创建统计收集器和冲突检测器
        statistics = StatisticsCollector()
        conflict_detector = ConflictDetector()

        # 创建报告生成器
        report_generator = ReportGenerator(
            statistics=statistics,
            conflict_detector=conflict_detector,
            config=config.config,
            output_dir=output_dir
        )

        # 运行仿真
        if not args.quiet:
            print("开始仿真...")

        engine.run(
            steps=config.get("simulation.total_steps"),
            statistics=statistics,
            conflict_detector=conflict_detector,
            verbose=not args.quiet
        )

        if not args.quiet:
            print("仿真完成!")

        # 生成报告
        if not args.no_html:
            if not args.quiet:
                print("生成HTML报告...")
            html_report = report_generator.generate_html_report()
            print(f"HTML报告已生成: {html_report}")

        text_report = report_generator.generate_text_report()
        report_file = os.path.join(output_dir, "report.txt")
        with open(report_file, "w", encoding="utf-8") as f:
            f.write(text_report)

        if not args.quiet:
            print(f"文本报告已生成: {report_file}")
            print("\n" + "=" * 60)
            print("仿真摘要")
            print("=" * 60)
            summary = statistics.get_summary()
            print(f"总请求数: {summary.get('total_requests', 0)}")
            print(f"满足请求数: {summary.get('fulfilled_requests', 0)}")
            print(f"冲突次数: {summary.get('total_conflicts', 0)}")
            print(f"床位平均利用率: {summary.get('avg_utilization', 0):.2%}")
            print("=" * 60)

        return 0

    def _handle_report(self, args) -> int:
        """处理 report 命令"""
        input_dir = args.input or "output"

        if not os.path.exists(input_dir):
            print(f"[错误] 目录不存在: {input_dir}", file=sys.stderr)
            print("请先运行 'bed-sim run' 生成报告数据", file=sys.stderr)
            return 1

        # 查找最新的报告文件
        report_file = os.path.join(input_dir, "report.txt")
        if not os.path.exists(report_file):
            print(f"[错误] 报告文件不存在: {report_file}", file=sys.stderr)
            print("请先运行 'bed-sim run' 生成报告数据", file=sys.stderr)
            return 1

        if args.output == "text" or args.output == "both":
            with open(report_file, "r", encoding="utf-8") as f:
                content = f.read()
            print(content)

        if args.output == "html" or args.output == "both":
            html_file = os.path.join(input_dir, "report.html")
            if os.path.exists(html_file):
                print(f"\nHTML报告: {html_file}")
            else:
                print(f"\n[警告] HTML报告不存在: {html_file}")

        return 0

    def _handle_visualize(self, args) -> int:
        """处理 visualize 命令"""
        input_dir = args.input
        output_dir = args.output_dir

        if not os.path.exists(input_dir):
            print(f"[错误] 目录不存在: {input_dir}", file=sys.stderr)
            print("请先运行 'bed-sim run' 生成数据", file=sys.stderr)
            return 1

        # 确保输出目录存在
        os.makedirs(output_dir, exist_ok=True)

        if not os.path.exists(os.path.join(input_dir, "statistics.json")):
            print(f"[错误] 统计数据不存在: {input_dir}/statistics.json", file=sys.stderr)
            print("请先运行 'bed-sim run' 生成数据", file=sys.stderr)
            return 1

        # 创建可视化器
        visualizer = Visualizer(input_dir=input_dir, output_dir=output_dir)

        # 生成图表
        chart_types = ["all"] if args.type == "all" else [args.type]

        if args.type == "all":
            chart_types = ["timeline", "utilization", "heatmap", "queue"]

        for chart_type in chart_types:
            try:
                if chart_type == "timeline":
                    output_file = visualizer.plot_conflict_timeline()
                    print(f"冲突时间线已生成: {output_file}")
                elif chart_type == "utilization":
                    output_file = visualizer.plot_department_utilization()
                    print(f"科室利用率图已生成: {output_file}")
                elif chart_type == "heatmap":
                    output_file = visualizer.plot_bed_heatmap()
                    print(f"床位热力图已生成: {output_file}")
                elif chart_type == "queue":
                    output_file = visualizer.plot_waiting_queue()
                    print(f"等待队列趋势图已生成: {output_file}")
            except Exception as e:
                print(f"[警告] 生成 {chart_type} 图表失败: {e}", file=sys.stderr)

        print(f"\n所有图表已保存到: {output_dir}")
        return 0

    def _handle_config(self, args) -> int:
        """处理 config 命令"""
        if args.config_action is None:
            # 显示config帮助
            print("可用 config 操作:")
            print("  show     - 显示当前配置")
            print("  validate - 验证配置文件")
            print("  create   - 创建配置文件")
            print("\n使用 'bed-sim config ACTION -h' 查看详细帮助")
            return 0

        if args.config_action == "show":
            return self._handle_config_show(args)
        elif args.config_action == "validate":
            return self._handle_config_validate(args)
        elif args.config_action == "create":
            return self._handle_config_create(args)
        return 0

    def _handle_config_show(self, args) -> int:
        """处理 config show 命令"""
        config = ConfigManager(args.config) if args.config else ConfigManager()

        if args.key:
            value = config.get(args.key)
            if value is None:
                print(f"[错误] 配置项不存在: {args.key}", file=sys.stderr)
                return 1
            print(f"{args.key} = {value}")
        else:
            import json
            print(json.dumps(config.config, ensure_ascii=False, indent=2))

        return 0

    def _handle_config_validate(self, args) -> int:
        """处理 config validate 命令"""
        try:
            config = ConfigManager(args.config)
            config.validate()
            print(f"[OK] 配置文件验证通过: {args.config}")
            return 0
        except ConfigurationError as e:
            print(f"[验证失败] {e}", file=sys.stderr)
            return 1

    def _handle_config_create(self, args) -> int:
        """处理 config create 命令"""
        output_path = args.output
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)

        create_default_config_file(output_path)
        print(f"配置文件已创建: {output_path}")
        return 0


def main():
    """主入口"""
    cli = CLI()
    sys.exit(cli.run())


if __name__ == "__main__":
    main()
