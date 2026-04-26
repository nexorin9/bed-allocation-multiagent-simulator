"""
配置文件验证脚本
验证配置文件格式和参数合理性
"""

import argparse
import json
import yaml
from pathlib import Path
from typing import Dict, Any, List, Tuple


class ConfigValidator:
    """配置验证器"""

    def __init__(self, config_path: str):
        self.config_path = config_path
        self.config: Dict[str, Any] = {}
        self.errors: List[str] = []
        self.warnings: List[str] = []

    def load_config(self) -> bool:
        """加载配置文件"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                if self.config_path.endswith('.json'):
                    self.config = json.load(f)
                else:
                    self.config = yaml.safe_load(f)
            return True
        except FileNotFoundError:
            self.errors.append(f"文件不存在: {self.config_path}")
            return False
        except json.JSONDecodeError as e:
            self.errors.append(f"JSON解析错误: {e}")
            return False
        except yaml.YAMLError as e:
            self.errors.append(f"YAML解析错误: {e}")
            return False

    def validate(self) -> Tuple[bool, List[str], List[str]]:
        """
        执行验证

        Returns:
            Tuple[bool, List[str], List[str]]: (是否通过, 错误列表, 警告列表)
        """
        if not self.load_config():
            return False, self.errors, []

        self._validate_beds()
        self._validate_departments()
        self._validate_agents()
        self._validate_simulation()
        self._validate_arrival_rate()

        return len(self.errors) == 0, self.errors, self.warnings

    def _add_error(self, msg: str):
        self.errors.append(msg)

    def _add_warning(self, msg: str):
        self.warnings.append(msg)

    def _validate_beds(self):
        """验证床位配置"""
        beds = self.config.get('beds', {})
        total_beds = beds.get('total_beds')

        if total_beds is None:
            self._add_error("缺少配置项: beds.total_beds")
        elif not isinstance(total_beds, int):
            self._add_error("beds.total_beds 必须是整数")
        elif total_beds <= 0:
            self._add_error("beds.total_beds 必须大于0")
        elif total_beds > 10000:
            self._add_warning(f"床位数 ({total_beds}) 较大，可能影响仿真性能")

    def _validate_departments(self):
        """验证科室配置"""
        beds = self.config.get('beds', {})
        departments = beds.get('departments', [])

        if not departments:
            self._add_error("缺少配置项: beds.departments 或为空")
            return

        if not isinstance(departments, list):
            self._add_error("beds.departments 必须是列表")
            return

        # 科室可以是字符串列表或对象列表
        seen = set()
        for dept in departments:
            if isinstance(dept, str):
                # 简单字符串科室名称
                name = dept
                if name in seen:
                    self._add_warning(f"科室名称重复: {name}")
                seen.add(name)
            elif isinstance(dept, dict):
                # 对象形式的科室配置
                name = dept.get('name')
                if not name:
                    self._add_error("科室缺少 name 字段")
                    continue
                if name in seen:
                    self._add_warning(f"科室名称重复: {name}")
                seen.add(name)
            else:
                self._add_error(f"科室配置格式无效: {dept}")

    def _validate_agents(self):
        """验证Agent配置"""
        agents = self.config.get('agents', None)

        if agents is None:
            self._add_warning("未设置 agents 配置")
            return

        if isinstance(agents, dict):
            # 策略分布形式的配置（当前系统使用的格式）
            strategy_dist = agents.get('strategy_distribution', {})
            if isinstance(strategy_dist, dict):
                total = sum(v for v in strategy_dist.values() if isinstance(v, (int, float)))
                if total > 1.1 or total < 0.9:
                    self._add_warning(f"策略分布总和不接近1.0: {total}")
                for strategy, prob in strategy_dist.items():
                    if strategy not in ['aggressive', 'conservative', 'fair', 'fairness']:
                        self._add_warning(f"未知策略类型: {strategy}")
                    if not isinstance(prob, (int, float)) or prob < 0 or prob > 1:
                        self._add_error(f"策略 {strategy} 的概率值无效: {prob}，应在0-1之间")

            priority_base = agents.get('priority_base')
            if priority_base is not None and not isinstance(priority_base, (int, float)):
                self._add_error("priority_base 必须是数字")

            priority_range = agents.get('priority_range')
            if priority_range is not None and not isinstance(priority_range, (int, float)):
                self._add_error("priority_range 必须是数字")
        elif isinstance(agents, list):
            # Agent对象列表形式的配置
            agent_ids = set()
            for agent in agents:
                if not isinstance(agent, dict):
                    self._add_error(f"Agent配置必须是对象: {agent}")
                    continue

                agent_id = agent.get('agent_id')
                if not agent_id:
                    self._add_error("Agent缺少agent_id字段")
                    continue

                if agent_id in agent_ids:
                    self._add_warning(f"Agent ID重复: {agent_id}")
                agent_ids.add(agent_id)

                # 验证策略类型
                strategy = agent.get('strategy_type', 'fair')
                valid_strategies = ['aggressive', 'conservative', 'fair']
                if strategy not in valid_strategies:
                    self._add_error(f"Agent {agent_id} 策略类型无效: {strategy}，有效值: {valid_strategies}")

                # 验证优先级
                priority = agent.get('priority', 0.5)
                if not isinstance(priority, (int, float)):
                    self._add_error(f"Agent {agent_id} priority必须是数字")
                elif priority < 0 or priority > 1:
                    self._add_error(f"Agent {agent_id} priority必须在0-1之间")
        else:
            self._add_error("agents 配置格式无效，应为字典或列表")

    def _validate_simulation(self):
        """验证仿真配置"""
        sim = self.config.get('simulation', {})
        total_steps = sim.get('total_steps')

        if total_steps is None:
            self._add_error("缺少配置项: simulation.total_steps")
        elif not isinstance(total_steps, int):
            self._add_error("simulation.total_steps 必须是整数")
        elif total_steps <= 0:
            self._add_error("simulation.total_steps 必须大于0")
        elif total_steps > 10000:
            self._add_warning(f"仿真步数 ({total_steps}) 较大，可能影响仿真性能")

        random_seed = sim.get('random_seed')
        if random_seed is not None and not isinstance(random_seed, int):
            self._add_error("simulation.random_seed 必须是整数")

    def _validate_arrival_rate(self):
        """验证到达率配置"""
        arrival_rate = self.config.get('arrival_rate')

        if arrival_rate is None:
            self._add_warning("未设置 arrival_rate，将使用默认值0.3")
            return

        if not isinstance(arrival_rate, (int, float)):
            self._add_error("arrival_rate 必须是数字")
        elif arrival_rate < 0 or arrival_rate > 1:
            self._add_error("arrival_rate 必须在0-1之间")


def validate_config_file(config_path: str) -> int:
    """
    验证配置文件

    Args:
        config_path: 配置文件路径

    Returns:
        int: 0成功，1失败
    """
    validator = ConfigValidator(config_path)
    is_valid, errors, warnings = validator.validate()

    print("=" * 60)
    print("配置文件验证结果")
    print("=" * 60)
    print(f"文件: {config_path}")
    print("-" * 60)

    if warnings:
        print("\n[警告]")
        for warning in warnings:
            print(f"  - {warning}")

    if errors:
        print("\n[错误]")
        for error in errors:
            print(f"  - {error}")
        print("\n验证结果: 失败")
        return 1
    else:
        print("\n验证结果: 通过")
        if warnings:
            print("(含警告信息)")
        return 0


def main():
    """主入口"""
    parser = argparse.ArgumentParser(
        description="验证住院床位仿真配置文件"
    )
    parser.add_argument(
        "-c", "--config",
        required=True,
        help="配置文件路径 (YAML/JSON)"
    )

    args = parser.parse_args()
    exit_code = validate_config_file(args.config)
    exit(exit_code)


if __name__ == "__main__":
    main()
