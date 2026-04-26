"""
住院床位多智能体博弈仿真与冲突预警系统
主程序入口

集成配置、引擎、统计、报告功能
"""

import argparse
import logging
import sys
import os
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from config_manager import ConfigManager, ConfigurationError
from simulation_engine import SimulationEngine
from statistics import StatisticsCollector
from conflict_detector import ConflictDetector
from report_generator import ReportGenerator


def setup_logging(log_level: str = "INFO", log_file: Optional[str] = None) -> logging.Logger:
    """
    设置日志系统

    Args:
        log_level: 日志级别
        log_file: 日志文件路径

    Returns:
        logging.Logger: 配置好的日志记录器
    """
    # 创建logs目录
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)

    # 配置日志格式
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    date_format = "%Y-%m-%d %H:%M:%S"

    # 设置根日志记录器
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))

    # 清除现有处理器
    root_logger.handlers.clear()

    # 控制台处理器
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_formatter = logging.Formatter(log_format, date_format)
    console_handler.setFormatter(console_formatter)
    root_logger.addHandler(console_handler)

    # 文件处理器
    if log_file:
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_formatter = logging.Formatter(log_format, date_format)
        file_handler.setFormatter(file_formatter)
        root_logger.addHandler(file_handler)

    return root_logger


def run_simulation(config: ConfigManager,
                   output_dir: str = "data/reports",
                   verbose: bool = False) -> Dict[str, Any]:
    """
    运行仿真

    Args:
        config: 配置管理器
        output_dir: 输出目录
        verbose: 是否输出详细日志

    Returns:
        Dict[str, Any]: 仿真结果
    """
    logger = logging.getLogger(__name__)

    # 创建输出目录
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    # 初始化统计收集器
    stats_collector = StatisticsCollector()
    total_beds = config.get("beds.total_beds", 100)
    total_steps = config.get("simulation.total_steps", 100)
    stats_collector.set_total_beds(total_beds)
    stats_collector.set_total_time_steps(total_steps)

    # 初始化仿真引擎
    logger.info("初始化仿真引擎...")
    engine = SimulationEngine(config)

    # 初始化冲突检测器
    agents = engine.environment.get_all_agents()
    conflict_detector = ConflictDetector(
        environment=engine.environment,
        agents=agents,
        config=config.config
    )

    # 注册回调函数
    def on_allocation(allocation_result: Dict[str, Any]) -> None:
        """分配回调"""
        for req_id, beds in allocation_result.get("allocations", {}).items():
            if beds:
                stats_collector.track_allocation(beds)

    def on_conflict(conflict_data: Any) -> None:
        """冲突回调"""
        if hasattr(conflict_data, "conflict_type"):
            stats_collector.track_conflict(conflict_data)

    engine.register_callback("on_allocation", on_allocation)
    engine.register_callback("on_conflict", on_conflict)

    # 运行仿真
    logger.info(f"开始仿真: {total_steps} 步, {total_beds} 床位")
    start_time = datetime.now()

    try:
        result = engine.run(max_steps=total_steps)
    except KeyboardInterrupt:
        logger.info("仿真被用户中断")
        result = engine.get_simulation_result()
    except Exception as e:
        logger.error(f"仿真过程出错: {e}", exc_info=True)
        raise

    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()

    # 更新统计信息
    stats_collector.set_total_time_steps(engine.current_step)

    # 运行冲突检测
    logger.info("运行冲突检测...")
    conflicts = conflict_detector.detect_all()
    for conflict in conflicts:
        stats_collector.track_conflict(conflict)

    # 生成报告
    logger.info("生成报告...")
    report_gen = ReportGenerator(
        statistics=stats_collector,
        conflict_detector=conflict_detector,
        config=config.config,
        output_dir=output_dir
    )

    # 保存报告
    report_gen.save_text_report()
    report_gen.save_html_report()

    # 打印摘要
    summary = stats_collector.get_summary()
    global_stats = summary.get("global", {})

    print("\n" + "=" * 60)
    print("仿真完成!")
    print("=" * 60)
    print(f"  仿真步数:    {engine.current_step}")
    print(f"  运行时间:    {duration:.2f} 秒")
    print(f"  请求满足率:  {global_stats.get('request_satisfaction_rate', 0):.1%}")
    print(f"  床位利用率:  {global_stats.get('bed_utilization', 0):.1%}")
    print(f"  峰值利用率:  {global_stats.get('peak_utilization', 0):.1%}")
    print(f"  总冲突数:    {global_stats.get('total_conflicts', 0)}")
    print(f"  公平性指数:  {stats_collector.get_fairness_index():.2f}")
    print("-" * 60)
    print(f"报告已保存到: {output_dir}/")
    print(f"  - report.txt (文本报告)")
    print(f"  - report.html (HTML报告)")
    print("=" * 60)

    return {
        "result": result,
        "statistics": summary,
        "report_paths": report_gen.save_all_reports()
    }


def main() -> int:
    """
    主入口函数

    Returns:
        int: 退出码（0成功，1失败）
    """
    parser = argparse.ArgumentParser(
        description="住院床位多智能体博弈仿真与冲突预警系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python main.py                                    # 使用默认配置运行
  python main.py -c data/config.yaml              # 使用指定配置文件
  python main.py --total-steps 200 --total-beds 150 # 自定义参数
  python main.py --verbose                          # 输出详细日志
        """
    )

    parser.add_argument(
        "-c", "--config",
        dest="config_path",
        help="配置文件路径 (YAML/JSON)"
    )

    parser.add_argument(
        "-o", "--output-dir",
        dest="output_dir",
        default="data/reports",
        help="报告输出目录 (默认: data/reports)"
    )

    parser.add_argument(
        "--total-steps",
        dest="total_steps",
        type=int,
        help="仿真总步数"
    )

    parser.add_argument(
        "--total-beds",
        dest="total_beds",
        type=int,
        help="床位总数"
    )

    parser.add_argument(
        "--departments",
        dest="departments",
        nargs="+",
        help="科室列表"
    )

    parser.add_argument(
        "--arrival-rate",
        dest="arrival_rate",
        type=float,
        help="请求到达率"
    )

    parser.add_argument(
        "--random-seed",
        dest="random_seed",
        type=int,
        help="随机种子"
    )

    parser.add_argument(
        "--log-level",
        dest="log_level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="日志级别"
    )

    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="输出详细日志"
    )

    args = parser.parse_args()

    # 设置日志
    log_file = None
    if args.verbose:
        log_file = f"logs/simulation_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

    setup_logging(
        log_level=args.log_level if args.verbose else "WARNING",
        log_file=log_file
    )

    logger = logging.getLogger(__name__)

    try:
        # 加载配置
        logger.info("加载配置...")
        config = ConfigManager(args.config_path)

        # 命令行参数覆盖
        override_args = {}
        if args.total_steps is not None:
            override_args["total_steps"] = args.total_steps
        if args.total_beds is not None:
            override_args["total_beds"] = args.total_beds
        if args.departments is not None:
            override_args["departments"] = args.departments
        if args.arrival_rate is not None:
            override_args["arrival_rate"] = args.arrival_rate
        if args.random_seed is not None:
            override_args["random_seed"] = args.random_seed

        if override_args:
            config.override_from_args(override_args)

        # 验证配置
        logger.info("验证配置...")
        config.validate()

        # 运行仿真
        run_simulation(config, output_dir=args.output_dir, verbose=args.verbose)

        return 0

    except ConfigurationError as e:
        logger.error(f"配置错误: {e}")
        print(f"\n配置错误: {e}", file=sys.stderr)
        return 1

    except FileNotFoundError as e:
        logger.error(f"文件未找到: {e}")
        print(f"\n错误: 找不到文件 - {e}", file=sys.stderr)
        return 1

    except Exception as e:
        logger.error(f"运行错误: {e}", exc_info=True)
        print(f"\n运行错误: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())