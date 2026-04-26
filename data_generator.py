"""
模拟数据生成器模块
用于生成测试和仿真所需的科室、Agent、请求等模拟数据
"""

import json
import random
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    import yaml
    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False


class DataGeneratorError(Exception):
    """数据生成相关异常"""
    pass


class DataGenerator:
    """模拟数据生成器"""

    # 默认科室列表
    DEFAULT_DEPARTMENTS = [
        "内科", "外科", "儿科", "妇产科", "骨科",
        "神经科", "ICU", "急诊", "心内科", "呼吸科",
        "消化科", "泌尿科", "眼科", "耳鼻喉科", "皮肤科"
    ]

    # 科室典型床位需求（每日平均请求床位数）
    DEPARTMENT_BED_DEMAND = {
        "内科": 3.5,
        "外科": 2.8,
        "儿科": 1.5,
        "妇产科": 2.0,
        "骨科": 1.8,
        "神经科": 1.2,
        "ICU": 0.5,
        "急诊": 4.0,
        "心内科": 2.2,
        "呼吸科": 2.5,
        "消化科": 1.8,
        "泌尿科": 1.3,
        "眼科": 0.5,
        "耳鼻喉科": 0.8,
        "皮肤科": 0.6,
    }

    # 策略类型
    STRATEGY_TYPES = ["aggressive", "conservative", "fair"]

    def __init__(self, random_seed: Optional[int] = None):
        """
        初始化数据生成器

        Args:
            random_seed: 随机种子，用于复现
        """
        if random_seed is not None:
            random.seed(random_seed)

    def generate_departments(
        self,
        num_departments: int = 8,
        include_default: bool = True,
        custom_departments: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        生成科室配置列表

        Args:
            num_departments: 生成的科室数量
            include_default: 是否包含默认科室列表中的科室
            custom_departments: 自定义科室列表

        Returns:
            List[Dict]: 科室配置列表，每项包含 name, priority, daily_demand
        """
        if custom_departments:
            departments = custom_departments[:num_departments]
        elif include_default:
            # 从默认列表中随机选择
            departments = random.sample(self.DEFAULT_DEPARTMENTS, min(num_departments, len(self.DEFAULT_DEPARTMENTS)))
        else:
            # 生成虚拟科室名
            departments = [f"科室{i+1}" for i in range(num_departments)]

        result = []
        for dept in departments:
            # 获取该科室的典型床位需求，如果没有则使用随机值
            base_demand = self.DEPARTMENT_BED_DEMAND.get(dept, random.uniform(1.0, 4.0))

            dept_config = {
                "name": dept,
                "priority": round(random.uniform(0.3, 0.9), 2),
                "daily_demand": round(base_demand, 1),
                "bed_type": self._get_department_bed_type(dept),
            }
            result.append(dept_config)

        return result

    def _get_department_bed_type(self, department: str) -> str:
        """根据科室确定床位类型"""
        if department in ["ICU", "急诊"]:
            return "ICU"
        elif department in ["儿科", "妇产科"]:
            return "儿科"
        else:
            return "普通"

    def generate_agents(
        self,
        departments: List[Dict[str, Any]],
        agents_per_department: int = 1,
        strategy_distribution: Optional[Dict[str, float]] = None
    ) -> List[Dict[str, Any]]:
        """
        生成 Agent 配置列表

        Args:
            departments: 科室配置列表
            agents_per_department: 每个科室的 Agent 数量
            strategy_distribution: 策略分布 {"aggressive": 0.3, "conservative": 0.4, "fair": 0.3}

        Returns:
            List[Dict]: Agent 配置列表
        """
        if strategy_distribution is None:
            strategy_distribution = {"aggressive": 0.3, "conservative": 0.4, "fair": 0.3}

        agents = []
        agent_counter = 1

        for dept in departments:
            for i in range(agents_per_department):
                # 根据策略分布选择策略
                strategy = self._select_strategy(strategy_distribution)

                agent_config = {
                    "agent_id": f"agent_{agent_counter:03d}",
                    "department": dept["name"],
                    "priority": dept.get("priority", 0.5),
                    "requested_beds": random.randint(1, 3),
                    "strategy_type": strategy,
                }
                agents.append(agent_config)
                agent_counter += 1

        return agents

    def _select_strategy(self, distribution: Dict[str, float]) -> str:
        """根据分布选择策略"""
        rand = random.random()
        cumulative = 0.0

        for strategy, prob in distribution.items():
            cumulative += prob
            if rand <= cumulative:
                return strategy

        return "fair"  # 默认策略

    def generate_requests(
        self,
        agents: List[Dict[str, Any]],
        total_steps: int = 100,
        arrival_rate: float = 0.2,
        urgency_distribution: Optional[List[float]] = None,
        beds_per_request_range: Tuple[int, int] = (1, 5)
    ) -> List[Dict[str, Any]]:
        """
        生成请求序列

        Args:
            agents: Agent 配置列表
            total_steps: 总时间步数
            arrival_rate: 每步平均新请求数
            urgency_distribution: 紧迫度分布 [极紧急, 紧急, 普通, 择期]
            beds_per_request_range: 每次请求床位数范围 [min, max]

        Returns:
            List[Dict]: 请求列表
        """
        if urgency_distribution is None:
            urgency_distribution = [0.3, 0.4, 0.2, 0.1]

        requests = []
        request_counter = 1

        # 紧迫度映射
        urgency_map = {
            0: (0.8, 1.0),   # 极紧急
            1: (0.6, 0.8),   # 紧急
            2: (0.3, 0.6),  # 普通
            3: (0.0, 0.3),  # 择期
        }

        for step in range(total_steps):
            # 计算当前时间步的请求数量（泊松近似）
            num_requests = min(len(agents), max(0, int(random.gauss(arrival_rate * len(agents), arrival_rate))))

            # 随机选择发起请求的 Agent
            selected_agents = random.sample(agents, min(num_requests, len(agents)))

            for agent in selected_agents:
                # 根据紧迫度分布选择紧迫度等级
                urgency_level = self._select_urgency_level(urgency_distribution)
                urgency_min, urgency_max = urgency_map[urgency_level]
                urgency = round(random.uniform(urgency_min, urgency_max), 2)

                # 随机生成请求床位数
                requested_beds = random.randint(
                    beds_per_request_range[0],
                    beds_per_request_range[1]
                )

                request = {
                    "request_id": f"req_{request_counter:05d}",
                    "agent_id": agent["agent_id"],
                    "time_step": step,
                    "requested_beds": requested_beds,
                    "urgency": urgency,
                    "status": "pending",
                }
                requests.append(request)
                request_counter += 1

        return requests

    def _select_urgency_level(self, distribution: List[float]) -> int:
        """根据紧迫度分布选择紧迫度等级"""
        rand = random.random()
        cumulative = 0.0

        for level, prob in enumerate(distribution):
            cumulative += prob
            if rand <= cumulative:
                return level

        return 2  # 默认普通

    def generate_bed_configuration(
        self,
        total_beds: int = 100,
        departments: Optional[List[Dict[str, Any]]] = None,
        public_bed_ratio: float = 0.2
    ) -> List[Dict[str, Any]]:
        """
        生成床位配置

        Args:
            total_beds: 总床位数
            departments: 科室配置列表（用于分配专用床位）
            public_bed_ratio: 公共床位比例

        Returns:
            List[Dict]: 床位配置列表
        """
        beds = []
        bed_counter = 1

        # 计算各科室分配的床位数
        if departments:
            # 按优先级比例分配床位
            total_priority = sum(d.get("priority", 0.5) for d in departments)
            dept_beds_count = {}

            remaining_beds = total_beds - int(total_beds * public_bed_ratio)

            for dept in departments:
                # 按优先级比例分配
                ratio = dept.get("priority", 0.5) / total_priority
                dept_beds_count[dept["name"]] = max(1, int(remaining_beds * ratio))

            # 调整确保总数正确
            allocated = sum(dept_beds_count.values())
            diff = remaining_beds - allocated
            if diff != 0:
                # 找到最大优先级的科室进行调整
                max_dept = max(dept_beds_count.items(), key=lambda x: x[1])
                dept_beds_count[max_dept[0]] += diff
        else:
            dept_beds_count = {}

        # 生成专用床位
        for dept_name, count in dept_beds_count.items():
            dept = next((d for d in departments if d["name"] == dept_name), None)
            bed_type = dept.get("bed_type", "普通") if dept else "普通"

            for i in range(count):
                bed = {
                    "bed_id": f"{dept_name}-{bed_counter:03d}",
                    "department": dept_name,
                    "bed_type": bed_type,
                    "status": "available",
                }
                beds.append(bed)
                bed_counter += 1

        # 生成公共床位
        public_beds_count = int(total_beds * public_bed_ratio)
        for i in range(public_beds_count):
            bed = {
                "bed_id": f"公共-{bed_counter:03d}",
                "department": None,  # 公共床位
                "bed_type": "普通",
                "status": "available",
            }
            beds.append(bed)
            bed_counter += 1

        return beds

    def generate_full_simulation_data(
        self,
        total_beds: int = 100,
        num_departments: int = 8,
        agents_per_department: int = 1,
        total_steps: int = 100,
        arrival_rate: float = 0.2,
        random_seed: int = 42
    ) -> Dict[str, Any]:
        """
        生成完整的仿真数据

        Args:
            total_beds: 总床位数
            num_departments: 科室数量
            agents_per_department: 每科室 Agent 数
            total_steps: 仿真总步数
            arrival_rate: 请求到达率
            random_seed: 随机种子

        Returns:
            Dict: 完整仿真数据配置
        """
        if random_seed is not None:
            random.seed(random_seed)

        # 生成科室
        departments = self.generate_departments(num_departments=num_departments)

        # 生成 Agents
        strategy_distribution = {"aggressive": 0.3, "conservative": 0.4, "fair": 0.3}
        agents = self.generate_agents(
            departments=departments,
            agents_per_department=agents_per_department,
            strategy_distribution=strategy_distribution
        )

        # 生成请求序列
        requests = self.generate_requests(
            agents=agents,
            total_steps=total_steps,
            arrival_rate=arrival_rate
        )

        # 生成床位配置
        beds = self.generate_bed_configuration(
            total_beds=total_beds,
            departments=departments
        )

        return {
            "departments": departments,
            "agents": agents,
            "requests": requests,
            "beds": beds,
            "metadata": {
                "total_beds": total_beds,
                "num_departments": num_departments,
                "total_steps": total_steps,
                "arrival_rate": arrival_rate,
                "random_seed": random_seed,
            }
        }

    def save_to_yaml(self, data: Dict[str, Any], output_path: str) -> None:
        """
        保存数据为 YAML 格式

        Args:
            data: 要保存的数据
            output_path: 输出文件路径

        Raises:
            DataGeneratorError: 保存失败
        """
        if not YAML_AVAILABLE:
            raise DataGeneratorError("PyYAML 未安装，请运行: pip install pyyaml")

        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        try:
            with open(path, "w", encoding="utf-8") as f:
                yaml.dump(data, f, allow_unicode=True, default_flow_style=False)
        except Exception as e:
            raise DataGeneratorError(f"保存 YAML 文件失败: {e}")

    def save_to_json(self, data: Dict[str, Any], output_path: str) -> None:
        """
        保存数据为 JSON 格式

        Args:
            data: 要保存的数据
            output_path: 输出文件路径

        Raises:
            DataGeneratorError: 保存失败
        """
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            raise DataGeneratorError(f"保存 JSON 文件失败: {e}")

    def save_simulation_data(
        self,
        data: Dict[str, Any],
        output_path: str,
        format: str = "yaml"
    ) -> None:
        """
        保存仿真数据（自动选择格式）

        Args:
            data: 要保存的数据
            output_path: 输出文件路径
            format: 输出格式，"yaml" 或 "json"
        """
        if format == "yaml":
            self.save_to_yaml(data, output_path)
        elif format == "json":
            self.save_to_json(data, output_path)
        else:
            raise DataGeneratorError(f"不支持的格式: {format}，仅支持 yaml/json")


def generate_and_save_default_data(output_dir: str = "data") -> None:
    """
    生成并保存默认仿真数据

    Args:
        output_dir: 输出目录
    """
    generator = DataGenerator(random_seed=42)

    data = generator.generate_full_simulation_data(
        total_beds=50,
        num_departments=5,
        agents_per_department=1,
        total_steps=50,
        arrival_rate=0.15,
        random_seed=42
    )

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    generator.save_to_yaml(data, str(output_path / "simulation_data.yaml"))
    print(f"仿真数据已保存到: {output_path / 'simulation_data.yaml'}")


if __name__ == "__main__":
    print("DataGenerator 模块自测")
    print("-" * 40)

    # 创建生成器
    generator = DataGenerator(random_seed=42)

    # 测试生成科室
    print("\n1. 生成科室配置:")
    departments = generator.generate_departments(num_departments=5)
    for dept in departments:
        print(f"  {dept['name']}: priority={dept['priority']}, demand={dept['daily_demand']}")

    # 测试生成 Agents
    print("\n2. 生成 Agent 配置:")
    agents = generator.generate_agents(departments, agents_per_department=1)
    for agent in agents[:3]:
        print(f"  {agent['agent_id']}: dept={agent['department']}, strategy={agent['strategy_type']}")
    if len(agents) > 3:
        print(f"  ... 共 {len(agents)} 个 Agent")

    # 测试生成请求
    print("\n3. 生成请求序列:")
    requests = generator.generate_requests(
        agents=agents,
        total_steps=20,
        arrival_rate=0.2
    )
    print(f"  共生成 {len(requests)} 个请求")
    if requests:
        print(f"  示例: {requests[0]}")

    # 测试生成床位
    print("\n4. 生成床位配置:")
    beds = generator.generate_bed_configuration(total_beds=30, departments=departments)
    print(f"  共生成 {len(beds)} 张床位")

    # 测试生成完整数据
    print("\n5. 生成完整仿真数据:")
    full_data = generator.generate_full_simulation_data(
        total_beds=30,
        num_departments=4,
        agents_per_department=1,
        total_steps=30,
        random_seed=42
    )
    print(f"  科室数: {len(full_data['departments'])}")
    print(f"  Agent数: {len(full_data['agents'])}")
    print(f"  请求数: {len(full_data['requests'])}")
    print(f"  床位数: {len(full_data['beds'])}")

    # 测试保存
    print("\n6. 测试保存功能:")
    try:
        generator.save_to_yaml(full_data, "data/test_simulation_data.yaml")
        print("  YAML 保存成功")
    except DataGeneratorError as e:
        print(f"  YAML 保存失败: {e}")

    generator.save_to_json(full_data, "data/test_simulation_data.json")
    print("  JSON 保存成功")

    print("\n自测完成!")