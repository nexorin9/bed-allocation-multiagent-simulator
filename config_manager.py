"""
配置管理模块
负责读取和管理仿真系统的配置参数
支持 YAML/JSON 格式配置文件，以及命令行参数覆盖
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional, Union

try:
    import yaml
    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False


class ConfigurationError(Exception):
    """配置相关异常"""
    pass


class ConfigManager:
    """配置管理器"""

    DEFAULT_CONFIG = {
        "simulation": {
            "total_steps": 100,
            "random_seed": 42,
            "time_step_duration": 1,  # 小时
        },
        "beds": {
            "total_beds": 100,
            "departments": ["内科", "外科", "儿科", "妇产科", "骨科", "神经科", "ICU", "急诊"],
            "initial_occupancy_rate": 0.85,
        },
        "agents": {
            "strategy_distribution": {
                "aggressive": 0.3,
                "conservative": 0.4,
                "fairness": 0.3,
            },
            "priority_base": 50,
            "priority_range": 50,
        },
        "requests": {
            "arrival_rate": 0.2,  # 每步平均新请求数
            "urgency_distribution": [0.3, 0.4, 0.2, 0.1],  # [极紧急, 紧急, 普通, 择期]
            "beds_per_request_min": 1,
            "beds_per_request_max": 5,
        },
        "output": {
            "report_dir": "data/reports",
            "log_dir": "logs",
            "save_replay": True,
            "generate_html": True,
        },
        "logging": {
            "level": "INFO",
            "file": "logs/simulation.log",
        },
    }

    def __init__(self, config_path: Optional[str] = None):
        """
        初始化配置管理器

        Args:
            config_path: 配置文件路径（YAML或JSON），如果为None则使用默认配置
        """
        self._config = self.DEFAULT_CONFIG.copy()
        self._config_path = config_path

        if config_path:
            self.load_config(config_path)

    def load_config(self, config_path: str) -> None:
        """
        从文件加载配置

        Args:
            config_path: 配置文件路径

        Raises:
            ConfigurationError: 配置文件不存在或格式错误
        """
        path = Path(config_path)

        if not path.exists():
            raise ConfigurationError(f"配置文件不存在: {config_path}")

        try:
            if path.suffix in [".yaml", ".yml"]:
                if not YAML_AVAILABLE:
                    raise ConfigurationError("PyYAML 未安装，请运行: pip install pyyaml")
                with open(path, "r", encoding="utf-8") as f:
                    loaded_config = yaml.safe_load(f)
            elif path.suffix == ".json":
                with open(path, "r", encoding="utf-8") as f:
                    loaded_config = json.load(f)
            else:
                raise ConfigurationError(f"不支持的配置文件格式: {path.suffix}，仅支持 .yaml/.yml/.json")
        except json.JSONDecodeError as e:
            raise ConfigurationError(f"JSON 解析错误: {e}")
        except yaml.YAMLError as e:
            raise ConfigurationError(f"YAML 解析错误: {e}")

        if loaded_config:
            self._merge_config(loaded_config)

    def _merge_config(self, new_config: Dict[str, Any]) -> None:
        """深度合并配置"""
        self._config = self._deep_merge(self._config, new_config)

    def _deep_merge(self, base: Dict, update: Dict) -> Dict:
        """递归合并两个字典"""
        result = base.copy()
        for key, value in update.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value
        return result

    def override_from_args(self, args: Dict[str, Any]) -> None:
        """
        用命令行参数覆盖配置

        Args:
            args: 命令行参数字典
        """
        if args.get("total_steps") is not None:
            self._config["simulation"]["total_steps"] = args["total_steps"]

        if args.get("total_beds") is not None:
            self._config["beds"]["total_beds"] = args["total_beds"]

        if args.get("random_seed") is not None:
            self._config["simulation"]["random_seed"] = args["random_seed"]

        if args.get("departments") is not None:
            self._config["beds"]["departments"] = args["departments"]

        if args.get("arrival_rate") is not None:
            self._config["requests"]["arrival_rate"] = args["arrival_rate"]

        if args.get("log_level") is not None:
            self._config["logging"]["level"] = args["log_level"]

    def validate(self) -> None:
        """
        验证配置参数的合理性

        Raises:
            ConfigurationError: 配置参数无效
        """
        errors = []

        # 验证床位数
        total_beds = self._config["beds"]["total_beds"]
        if not isinstance(total_beds, int) or total_beds <= 0:
            errors.append(f"床位数必须为正整数，当前值: {total_beds}")

        # 验证科室数
        departments = self._config["beds"]["departments"]
        if not departments or len(departments) == 0:
            errors.append("科室列表不能为空")
        if len(departments) != len(set(departments)):
            errors.append("科室列表存在重复")

        # 验证仿真步数
        total_steps = self._config["simulation"]["total_steps"]
        if not isinstance(total_steps, int) or total_steps <= 0:
            errors.append(f"仿真步数必须为正整数，当前值: {total_steps}")

        # 验证初始占用率
        occupancy = self._config["beds"]["initial_occupancy_rate"]
        if not isinstance(occupancy, (int, float)) or not (0 <= occupancy < 1):
            errors.append(f"初始占用率必须在 [0, 1) 范围内，当前值: {occupancy}")

        # 验证策略分布
        strategy_dist = self._config["agents"]["strategy_distribution"]
        total_prob = sum(strategy_dist.values())
        if abs(total_prob - 1.0) > 0.001:
            errors.append(f"策略分布概率之和必须为1，当前值: {total_prob}")

        # 验证请求到达率
        arrival_rate = self._config["requests"]["arrival_rate"]
        if not isinstance(arrival_rate, (int, float)) or arrival_rate < 0:
            errors.append(f"请求到达率必须 >= 0，当前值: {arrival_rate}")

        if errors:
            raise ConfigurationError("配置验证失败:\n" + "\n".join(f"  - {e}" for e in errors))

    def get(self, key_path: str, default: Any = None) -> Any:
        """
        获取配置值，支持点号分隔的路径

        Args:
            key_path: 配置路径，如 "simulation.total_steps"
            default: 默认值

        Returns:
            配置值

        Example:
            config.get("simulation.total_steps")
            config.get("beds.departments")
        """
        keys = key_path.split(".")
        value = self._config

        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default

        return value

    def set(self, key_path: str, value: Any) -> None:
        """
        设置配置值，支持点号分隔的路径

        Args:
            key_path: 配置路径，如 "simulation.total_steps"
            value: 配置值
        """
        keys = key_path.split(".")
        config = self._config

        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]

        config[keys[-1]] = value

    @property
    def config(self) -> Dict[str, Any]:
        """返回完整配置字典"""
        return self._config.copy()

    @property
    def config_path(self) -> Optional[str]:
        """返回配置文件路径"""
        return self._config_path

    def save_config(self, output_path: str, format: str = "yaml") -> None:
        """
        保存当前配置到文件

        Args:
            output_path: 输出文件路径
            format: 输出格式，"yaml" 或 "json"
        """
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        if format == "yaml":
            if not YAML_AVAILABLE:
                raise ConfigurationError("PyYAML 未安装，请运行: pip install pyyaml")
            with open(path, "w", encoding="utf-8") as f:
                yaml.dump(self._config, f, allow_unicode=True, default_flow_style=False)
        elif format == "json":
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self._config, f, ensure_ascii=False, indent=2)
        else:
            raise ConfigurationError(f"不支持的输出格式: {format}")

    def __repr__(self) -> str:
        return f"ConfigManager(config_path={self._config_path})"


def create_default_config_file(output_path: str = "data/config_default.yaml") -> None:
    """
    创建默认配置文件

    Args:
        output_path: 输出文件路径
    """
    manager = ConfigManager()
    manager.save_config(output_path, format="yaml" if output_path.endswith(".yaml") else "json")
    print(f"默认配置文件已创建: {output_path}")


if __name__ == "__main__":
    # 测试代码
    print("ConfigManager 模块自测")
    print("-" * 40)

    # 创建默认配置管理器
    config = ConfigManager()
    print(f"默认配置加载成功")
    print(f"  床位数: {config.get('beds.total_beds')}")
    print(f"  科室数: {len(config.get('beds.departments'))}")
    print(f"  仿真步数: {config.get('simulation.total_steps')}")

    # 测试配置获取
    print("\n测试配置获取:")
    print(f"  simulation.total_steps = {config.get('simulation.total_steps')}")
    print(f"  beds.departments = {config.get('beds.departments')}")

    # 测试命令行覆盖
    print("\n测试命令行参数覆盖:")
    config.override_from_args({
        "total_beds": 200,
        "total_steps": 50,
    })
    print(f"  覆盖后床位数: {config.get('beds.total_beds')}")
    print(f"  覆盖后步数: {config.get('simulation.total_steps')}")

    # 测试配置验证
    print("\n测试配置验证:")
    try:
        config.validate()
        print("  配置验证通过!")
    except ConfigurationError as e:
        print(f"  配置验证失败: {e}")

    print("\n自测完成!")
