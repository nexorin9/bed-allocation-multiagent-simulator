"""
仿真引擎模块
管理仿真主循环、Agent交互、事件收集
"""

import json
import logging
import random
from pathlib import Path
from typing import Any, Dict, List, Optional, Callable
from datetime import datetime

from environment import Environment, SimulationError
from models import Agent, Request, BedPool, BedStatus
from agent_strategy import StrategyManager, StrategyFactory


class SimulationEngine:
    """
    仿真引擎

    管理仿真主循环，协调环境、Agent、策略管理器之间的交互

    Attributes:
        config: 配置管理器
        environment: 仿真环境
        strategy_manager: 策略管理器
        request_id_counter: 请求ID计数器
        is_running: 仿真是否正在运行
        is_paused: 仿真是否暂停
        should_stop: 是否请求停止仿真
        current_step: 当前时间步
        event_history: 事件历史记录
        callbacks: 仿真回调函数
    """

    def __init__(self, config: Any):
        """
        初始化仿真引擎

        Args:
            config: ConfigManager配置管理器
        """
        self.config = config
        self.logger = logging.getLogger(__name__)

        # 初始化组件
        self.environment = Environment(config)
        self.strategy_manager = StrategyManager(config.get("agents", {}))

        # 请求ID计数器
        self.request_id_counter = 0

        # 状态标志
        self.is_running = False
        self.is_paused = False
        self.should_stop = False

        # 当前时间步
        self.current_step = 0

        # 事件历史
        self.event_history: List[Dict[str, Any]] = []

        # 回调函数
        self.callbacks: Dict[str, List[Callable]] = {
            "on_step_start": [],
            "on_step_end": [],
            "on_allocation": [],
            "on_conflict": [],
            "on_agent_request": [],
        }

        # 初始化Agent
        self._initialize_agents()

        self.logger.info("仿真引擎初始化完成")

    def _initialize_agents(self) -> None:
        """
        初始化Agent

        根据配置创建并注册Agent
        """
        departments = self.config.get("beds.departments", [])
        strategy_dist = self.config.get("agents.strategy_distribution", {
            "aggressive": 0.3,
            "conservative": 0.4,
            "fairness": 0.3,
        })
        priority_base = self.config.get("agents.priority_base", 50)
        priority_range = self.config.get("agents.priority_range", 50)

        # 设置随机种子
        random_seed = self.config.get("simulation.random_seed", 42)
        random.seed(random_seed)

        # 按科室创建Agent
        agents_created = []
        for dept in departments:
            agent_id = f"Agent-{dept}"
            priority = (priority_base + random.randint(0, priority_range)) / 100.0

            # 根据策略分布选择策略
            strategy_type = self._select_strategy_by_distribution(strategy_dist)

            agent = Agent(
                agent_id=agent_id,
                department=dept,
                priority=priority,
                requested_beds=random.randint(1, 3),
                strategy_type=strategy_type
            )

            # 注册到环境
            self.environment.register_agent(agent)

            # 注册策略
            self.strategy_manager.register_agent(agent, strategy_type)

            agents_created.append(agent)

        self.logger.info(f"创建了 {len(agents_created)} 个Agent")

    def _select_strategy_by_distribution(self, distribution: Dict[str, float]) -> str:
        """
        根据策略分布随机选择策略

        Args:
            distribution: 策略分布字典

        Returns:
            str: 选中的策略类型
        """
        strategies = list(distribution.keys())
        probabilities = list(distribution.values())
        return random.choices(strategies, weights=probabilities, k=1)[0]

    def _generate_request_id(self) -> str:
        """
        生成唯一请求ID

        Returns:
            str: 请求ID
        """
        self.request_id_counter += 1
        return f"REQ-{self.current_step:04d}-{self.request_id_counter:04d}"

    def register_callback(self, event: str, callback: Callable) -> None:
        """
        注册仿真回调函数

        Args:
            event: 事件类型（on_step_start, on_step_end, on_allocation, on_conflict, on_agent_request）
            callback: 回调函数
        """
        if event in self.callbacks:
            self.callbacks[event].append(callback)

    def _emit_callback(self, event: str, *args, **kwargs) -> None:
        """
        触发回调函数

        Args:
            event: 事件类型
            args: 回调参数
            kwargs: 命名回调参数
        """
        if event in self.callbacks:
            for callback in self.callbacks[event]:
                try:
                    callback(*args, **kwargs)
                except Exception as e:
                    self.logger.warning(f"回调函数执行失败: {e}")

    def step(self) -> Dict[str, Any]:
        """
        执行单步仿真

        包含:
        1. Agent生成床位请求
        2. 环境处理床位分配
        3. 释放已完成的床位
        4. 推进时间步

        Returns:
            Dict[str, Any]: 步执行结果统计
        """
        if not self.is_running:
            self.is_running = True

        step_data = {
            "step": self.current_step,
            "timestamp": datetime.now().isoformat(),
            "events": [],
            "statistics": {}
        }

        # 触发步开始回调
        self._emit_callback("on_step_start", self.current_step)

        # 1. Agent生成床位请求
        new_requests = self._generate_agent_requests()
        step_data["new_requests"] = len(new_requests)

        # 2. 处理床位分配
        allocation_result = self.environment.allocate_beds()
        step_data["allocations"] = allocation_result

        # 记录分配事件
        if allocation_result["allocated"] > 0:
            self._emit_callback("on_allocation", allocation_result)

        # 3. 处理床位释放（随机释放一些床位模拟患者出院）
        released_count = self._simulate_discharges()
        step_data["releases"] = released_count

        # 4. 记录事件
        self.event_history.append(step_data)

        # 5. 推进时间步
        self.current_step = self.environment.advance_time()

        # 触发步结束回调
        self._emit_callback("on_step_end", self.current_step, step_data)

        self.logger.debug(
            f"第 {self.current_step - 1} 步完成: "
            f"新请求 {len(new_requests)}, "
            f"分配 {allocation_result['allocated']}, "
            f"拒绝 {allocation_result['rejected']}, "
            f"释放 {released_count}"
        )

        return step_data

    def _generate_agent_requests(self) -> List[Request]:
        """
        生成Agent的床位请求

        根据配置的概率和策略决定哪些Agent发起请求

        Returns:
            List[Request]: 新生成的请求列表
        """
        new_requests = []
        arrival_rate = self.config.get("requests.arrival_rate", 0.2)
        all_agents = self.environment.get_all_agents()

        for agent in all_agents:
            # 根据到达率决定是否发起请求
            if random.random() < arrival_rate:
                # 使用Agent的策略决定是否请求
                strategy = self.strategy_manager.get_strategy(agent.agent_id)
                if strategy:
                    available_beds = self.environment.bed_pool.get_available_count()
                    pending_demand = sum(
                        r.requested_beds - r.fulfilled_beds
                        for r in agent.get_pending_requests()
                    )

                    if strategy.should_request(
                        self.current_step,
                        pending_demand + 1,  # 假设需要1张新床位
                        available_beds,
                        all_agents
                    ):
                        request_id = self._generate_request_id()
                        request = agent.generate_request(self.current_step, request_id)

                        # 设置紧迫度
                        urgency_dist = self.config.get(
                            "requests.urgency_distribution",
                            [0.3, 0.4, 0.2, 0.1]
                        )
                        urgency_level = random.choices(
                            [1.0, 0.75, 0.5, 0.25],
                            weights=urgency_dist,
                            k=1
                        )[0]
                        request.urgency = urgency_level * agent.priority

                        # 发送到环境
                        if self.environment.receive_request(request):
                            new_requests.append(request)
                            self._emit_callback("on_agent_request", agent, request)

        return new_requests

    def _simulate_discharges(self) -> int:
        """
        模拟患者出院，释放床位

        Returns:
            int: 释放的床位数
        """
        # 按一定概率释放床位（模拟患者出院）
        discharge_rate = self.config.get("simulation.discharge_rate", 0.05)
        total_released = 0

        # 遍历已占用的床位
        occupied_beds = self.environment.bed_pool.get_beds_by_status(BedStatus.OCCUPIED)

        for bed in occupied_beds:
            # 非初始占用的床位才有出院可能
            if bed.occupant_id and not bed.occupant_id.startswith("INIT-"):
                if random.random() < discharge_rate:
                    if self.environment.bed_pool.release_bed(bed.bed_id):
                        total_released += 1

        return total_released

    def run(self, max_steps: Optional[int] = None,
            progress_callback: Optional[Callable[[int, int], None]] = None) -> Dict[str, Any]:
        """
        运行仿真主循环

        Args:
            max_steps: 最大步数（如果为None，使用配置中的total_steps）
            progress_callback: 进度回调函数 (current_step, max_steps)

        Returns:
            Dict[str, Any]: 仿真结果
        """
        if max_steps is None:
            max_steps = self.config.get("simulation.total_steps", 100)

        self.logger.info(f"开始仿真: 共 {max_steps} 步")

        try:
            while self.current_step < max_steps and not self.should_stop:
                # 检查暂停
                while self.is_paused and not self.should_stop:
                    import time
                    time.sleep(0.1)

                if self.should_stop:
                    break

                # 执行一步
                self.step()

                # 更新进度
                if progress_callback:
                    progress_callback(self.current_step, max_steps)

        except KeyboardInterrupt:
            self.logger.info("仿真被用户中断")
            self.should_stop = True

        finally:
            self.is_running = False

        result = self.get_simulation_result()
        self.logger.info(
            f"仿真结束: {self.current_step} 步, "
            f"总分配 {result['statistics']['total_allocations']}, "
            f"总拒绝 {result['statistics']['total_rejections']}"
        )

        return result

    def pause(self) -> None:
        """
        暂停仿真
        """
        if self.is_running and not self.is_paused:
            self.is_paused = True
            self.logger.info("仿真已暂停")

    def resume(self) -> None:
        """
        恢复仿真
        """
        if self.is_paused:
            self.is_paused = False
            self.logger.info("仿真已恢复")

    def stop(self) -> None:
        """
        请求停止仿真
        """
        self.should_stop = True
        self.logger.info("请求停止仿真")

    def get_state(self) -> Dict[str, Any]:
        """
        获取仿真当前状态

        Returns:
            Dict[str, Any]: 仿真状态
        """
        return {
            "current_step": self.current_step,
            "is_running": self.is_running,
            "is_paused": self.is_paused,
            "should_stop": self.should_stop,
            "environment": self.environment.get_state(),
        }

    def get_simulation_result(self) -> Dict[str, Any]:
        """
        获取仿真结果

        Returns:
            Dict[str, Any]: 仿真结果统计
        """
        env_state = self.environment.get_state()

        # 计算各科室统计
        department_stats = {}
        for agent in self.environment.get_all_agents():
            dept = agent.department
            pending = len(agent.get_pending_requests())
            fulfilled = len([r for r in agent.current_requests if r.status == "fulfilled"])

            department_stats[dept] = {
                "total_requests": len(agent.current_requests),
                "fulfilled": fulfilled,
                "pending": pending,
                "satisfaction_rate": fulfilled / len(agent.current_requests) if agent.current_requests else 0
            }

        # 计算整体统计
        total_requests = sum(s["total_requests"] for s in department_stats.values())
        total_fulfilled = sum(s["fulfilled"] for s in department_stats.values())
        total_pending = sum(s["pending"] for s in department_stats.values())

        result = {
            "config": {
                "total_steps": self.config.get("simulation.total_steps"),
                "total_beds": self.config.get("beds.total_beds"),
                "departments": self.config.get("beds.departments"),
                "arrival_rate": self.config.get("requests.arrival_rate"),
            },
            "final_state": env_state,
            "statistics": {
                "total_steps_completed": self.current_step,
                "total_allocations": env_state["statistics"]["total_allocations"],
                "total_rejections": env_state["statistics"]["total_rejections"],
                "final_utilization": env_state["bed_pool"]["utilization_rate"],
            },
            "department_statistics": department_stats,
            "overall_satisfaction": total_fulfilled / total_requests if total_requests > 0 else 0,
            "event_history_count": len(self.event_history),
        }

        return result

    def save_simulation(self, filepath: str) -> None:
        """
        保存仿真状态到文件

        Args:
            filepath: 保存路径
        """
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)

        # 收集可序列化的数据
        save_data = {
            "config": self.config.config,
            "current_step": self.current_step,
            "is_paused": self.is_paused,
            "environment_state": self._serialize_environment(),
            "event_history": self.event_history,
            "saved_at": datetime.now().isoformat(),
        }

        with open(path, "w", encoding="utf-8") as f:
            json.dump(save_data, f, ensure_ascii=False, indent=2)

        self.logger.info(f"仿真状态已保存到: {filepath}")

    def _serialize_environment(self) -> Dict[str, Any]:
        """
        序列化环境状态

        Returns:
            Dict[str, Any]: 环境状态
        """
        return {
            "bed_pool": {
                "total_beds": self.environment.bed_pool.total_beds,
                "allocation_map": self.environment.bed_pool.get_allocation_map(),
                "status_summary": self.environment.bed_pool.get_status_summary(),
            },
            "agents": [
                {
                    "agent_id": agent.agent_id,
                    "department": agent.department,
                    "priority": agent.priority,
                    "strategy_type": agent.strategy_type,
                    "current_requests": [
                        {
                            "request_id": r.request_id,
                            "time_step": r.time_step,
                            "requested_beds": r.requested_beds,
                            "fulfilled_beds": r.fulfilled_beds,
                            "urgency": r.urgency,
                            "status": r.status,
                        }
                        for r in agent.current_requests
                    ]
                }
                for agent in self.environment.get_all_agents()
            ],
            "pending_requests": [
                {
                    "request_id": r.request_id,
                    "agent_id": r.agent_id,
                    "time_step": r.time_step,
                    "requested_beds": r.requested_beds,
                    "fulfilled_beds": r.fulfilled_beds,
                    "urgency": r.urgency,
                    "status": r.status,
                }
                for r in self.environment.pending_requests
            ],
            "allocation_history": self.environment.allocation_history,
        }

    def load_simulation(self, filepath: str) -> None:
        """
        从文件加载仿真状态

        Args:
            filepath: 文件路径
        """
        path = Path(filepath)

        if not path.exists():
            raise SimulationError(f"仿真状态文件不存在: {filepath}")

        with open(path, "r", encoding="utf-8") as f:
            load_data = json.load(f)

        # 恢复配置
        if "config" in load_data:
            self.config._config = load_data["config"]

        # 恢复时间步
        self.current_step = load_data.get("current_step", 0)
        self.is_paused = load_data.get("is_paused", False)

        # 恢复事件历史
        self.event_history = load_data.get("event_history", [])

        self.logger.info(f"仿真状态已从 {filepath} 加载")

    def replay(self, filepath: str,
               step_callback: Optional[Callable[[Dict], None]] = None) -> None:
        """
        回放保存的仿真过程

        Args:
            filepath: 仿真状态文件路径
            step_callback: 每步回调函数
        """
        path = Path(filepath)

        if not path.exists():
            raise SimulationError(f"仿真状态文件不存在: {filepath}")

        with open(path, "r", encoding="utf-8") as f:
            load_data = json.load(f)

        event_history = load_data.get("event_history", [])

        self.logger.info(f"开始回放: {len(event_history)} 步")

        for step_data in event_history:
            if self.should_stop:
                break

            if step_callback:
                step_callback(step_data)

            # 模拟步进延迟
            import time
            time.sleep(0.01)

        self.logger.info("回放完成")

    def reset(self) -> None:
        """
        重置仿真引擎
        """
        self.environment.reset()
        self.current_step = 0
        self.is_running = False
        self.is_paused = False
        self.should_stop = False
        self.event_history.clear()
        self.request_id_counter = 0

        self.logger.info("仿真引擎已重置")

    def __repr__(self) -> str:
        return (
            f"SimulationEngine(step={self.current_step}, "
            f"running={self.is_running}, "
            f"paused={self.is_paused}, "
            f"agents={len(self.environment.agents)})"
        )