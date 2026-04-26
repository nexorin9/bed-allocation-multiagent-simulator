"""
Agent 策略引擎模块
实现不同类型的护士长协商策略（激进/保守/公平）
"""

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, List, Dict, Optional, Tuple
from enum import Enum

if TYPE_CHECKING:
    from models import Agent, Request, BedPool


class StrategyType(Enum):
    """策略类型枚举"""
    AGGRESSIVE = "aggressive"
    CONSERVATIVE = "conservative"
    FAIRNESS = "fairness"


class Strategy(ABC):
    """
    策略基类

    定义Agent策略接口，所有具体策略继承此类
    """

    def __init__(self, agent: 'Agent', config: Optional[Dict] = None):
        """
        初始化策略

        Args:
            agent: 关联的Agent对象
            config: 策略配置参数
        """
        self.agent = agent
        self.config = config or {}
        self.request_count = 0  # 历史请求次数
        self.success_count = 0   # 成功次数
        self.strategy_type = "base"

    @abstractmethod
    def compute_priority(self, time_step: int, all_agents: List['Agent'] = None) -> float:
        """
        计算当前有效优先级

        Args:
            time_step: 当前时间步
            all_agents: 所有Agent列表（用于公平策略计算）

        Returns:
            float: 优先级值（0.0-1.0）
        """
        pass

    @abstractmethod
    def should_request(self, time_step: int, current_demand: int,
                       available_beds: int, all_agents: List['Agent'] = None) -> bool:
        """
        决定是否发起新的床位请求

        Args:
            time_step: 当前时间步
            current_demand: 当前未满足的需求
            available_beds: 可用床位数
            all_agents: 所有Agent列表

        Returns:
            bool: 是否应该发起请求
        """
        pass

    @abstractmethod
    def select_target_beds(self, bed_pool: 'BedPool', request: 'Request') -> List[str]:
        """
        选择目标床位

        Args:
            bed_pool: 床位资源池
            request: 床位请求

        Returns:
            List[str]: 选择的床位ID列表
        """
        pass

    def record_request_result(self, success: bool) -> None:
        """
        记录请求结果

        Args:
            success: 请求是否成功
        """
        self.request_count += 1
        if success:
            self.success_count += 1

    def get_success_rate(self) -> float:
        """
        获取请求成功率

        Returns:
            float: 成功率（0.0-1.0）
        """
        if self.request_count == 0:
            return 0.0
        return self.success_count / self.request_count

    def get_strategy_info(self) -> Dict:
        """
        获取策略信息

        Returns:
            Dict: 策略信息字典
        """
        return {
            "type": self.strategy_type,
            "request_count": self.request_count,
            "success_count": self.success_count,
            "success_rate": self.get_success_rate(),
        }


class AggressiveStrategy(Strategy):
    """
    激进策略

    特点：
    - 多次重复请求，提高被响应概率
    - 动态提升优先级，特别是需求紧急时
    - 优先抢占公共床位资源
    """

    def __init__(self, agent: 'Agent', config: Optional[Dict] = None):
        super().__init__(agent, config)
        self.strategy_type = StrategyType.AGGRESSIVE.value
        self.re_request_delay = self.config.get("re_request_delay", 1)  # 重复请求间隔
        self.last_request_step = -999  # 上次请求时间步
        self.base_urgency_boost = self.config.get("urgency_boost", 0.2)  # 紧迫度提升

    def compute_priority(self, time_step: int, all_agents: List['Agent'] = None) -> float:
        """激进策略：基础优先级 + 紧迫度提升 + 等待惩罚"""
        base_priority = self.agent.priority

        # 如果有待处理请求，额外提升优先级
        pending_requests = self.agent.get_pending_requests()
        if pending_requests:
            # 取最高紧迫度
            max_urgency = max(r.urgency for r in pending_requests)
            urgency_boost = self.base_urgency_boost * max_urgency
        else:
            urgency_boost = 0.0

        # 等待惩罚：等待越久提升越多（加速型）
        waiting_bonus = 0.0
        if pending_requests:
            oldest_step = min(r.time_step for r in pending_requests)
            waiting_time = time_step - oldest_step
            waiting_bonus = min(0.3, waiting_time * 0.05)

        # 激进加成
        aggressive_boost = 0.1

        return min(1.0, base_priority + urgency_boost + waiting_bonus + aggressive_boost)

    def should_request(self, time_step: int, current_demand: int,
                      available_beds: int, all_agents: List['Agent'] = None) -> bool:
        """激进策略：有需求就请求，不等待"""
        # 有未满足的需求就请求
        if current_demand <= 0:
            return False

        # 检查重复请求间隔
        if time_step - self.last_request_step < self.re_request_delay:
            return False

        # 有可用床位就立即请求
        if available_beds > 0:
            self.last_request_step = time_step
            return True

        # 即使没有床位，也发起请求排队等待
        self.last_request_step = time_step
        return True

    def select_target_beds(self, bed_pool: 'BedPool', request: 'Request') -> List[str]:
        """激进策略：优先选择公共床位，快速抢占"""
        target_beds = []

        # 优先从公共床位选择（公共资源先到先得）
        public_beds = bed_pool.get_beds_by_department("_公共_")
        available_public = [b.bed_id for b in public_beds if b.is_available()]

        # 其次从本科室选择
        dept_beds = bed_pool.get_beds_by_department(self.agent.department)
        available_dept = [b.bed_id for b in dept_beds if b.is_available()]

        # 选择数量
        needed = request.requested_beds - request.fulfilled_beds
        selected = []

        # 先抢公共床位
        for bed_id in available_public[:needed]:
            selected.append(bed_id)
            if len(selected) >= needed:
                break

        # 再补充科室床位
        if len(selected) < needed:
            for bed_id in available_dept[:needed - len(selected)]:
                selected.append(bed_id)

        return selected


class ConservativeStrategy(Strategy):
    """
    保守策略

    特点：
    - 低优先级、延迟请求
    - 等待资源充足后再请求
    - 避免浪费资源，提高满足率
    """

    def __init__(self, agent: 'Agent', config: Optional[Dict] = None):
        super().__init__(agent, config)
        self.strategy_type = StrategyType.CONSERVATIVE.value
        self.min_wait_steps = self.config.get("min_wait_steps", 3)  # 最小等待步数
        self.threshold_utilization = self.config.get("threshold_utilization", 0.7)  # 触发请求的利用率阈值
        self.last_request_step = -999

    def compute_priority(self, time_step: int, all_agents: List['Agent'] = None) -> float:
        """保守策略：基础优先级，无额外加成（有意压低）"""
        base_priority = self.agent.priority

        # 只在等待很久后才略微提升
        pending_requests = self.agent.get_pending_requests()
        if pending_requests:
            oldest_step = min(r.time_step for r in pending_requests)
            waiting_time = time_step - oldest_step
            # 等待很久才稍微提升，且提升幅度小
            if waiting_time > 5:
                return min(1.0, base_priority + (waiting_time - 5) * 0.02)

        # 保守策略：有意压低优先级
        return base_priority * 0.9

    def should_request(self, time_step: int, current_demand: int,
                      available_beds: int, all_agents: List['Agent'] = None) -> bool:
        """保守策略：等待资源充足、需求累积到一定程度才请求"""
        # 没有需求不请求
        if current_demand <= 0:
            return False

        # 检查最小等待间隔
        if time_step - self.last_request_step < self.min_wait_steps:
            return False

        # 检查床位利用率，只有在床位不太紧张时才请求
        # 保守策略避免在资源紧张时加入竞争
        if available_beds <= 2:  # 床位非常紧张时，保守策略不参与
            return False

        self.last_request_step = time_step
        return True

    def select_target_beds(self, bed_pool: 'BedPool', request: 'Request') -> List[str]:
        """保守策略：优先选择本科室床位，保留公共资源"""
        target_beds = []

        # 优先从本科室选择
        dept_beds = bed_pool.get_beds_by_department(self.agent.department)
        available_dept = [b.bed_id for b in dept_beds if b.is_available()]

        # 其次从公共床位选择
        public_beds = bed_pool.get_beds_by_department("_公共_")
        available_public = [b.bed_id for b in public_beds if b.is_available()]

        needed = request.requested_beds - request.fulfilled_beds
        selected = []

        # 先用科室床位
        for bed_id in available_dept[:needed]:
            selected.append(bed_id)
            if len(selected) >= needed:
                break

        # 再补充公共床位
        if len(selected) < needed:
            for bed_id in available_public[:needed - len(selected)]:
                selected.append(bed_id)

        return selected


class FairnessStrategy(Strategy):
    """
    公平策略

    特点：
    - 轮询请求，考虑其他科室
    - 避免过度占用资源
    - 关注整体资源均衡
    """

    def __init__(self, agent: 'Agent', config: Optional[Dict] = None):
        super().__init__(agent, config)
        self.strategy_type = StrategyType.FAIRNESS.value
        self.round_robin_index = 0  # 轮询索引
        self.department_quota = self.config.get("department_quota", 0.3)  # 科室占用比例上限
        self.last_fairness_check = 0
        self.last_request_step = -999  # 上次请求时间步（与其他策略保持一致）

    def compute_priority(self, time_step: int, all_agents: List['Agent'] = None) -> float:
        """公平策略：考虑整体公平性的优先级"""
        base_priority = self.agent.priority

        # 如果有其他Agent，计算相对公平性
        if not all_agents or len(all_agents) <= 1:
            return base_priority

        # 计算本科室当前占用率
        dept_occupied = 0
        dept_total = 0
        global_occupied = 0
        global_total = 0

        for other_agent in all_agents:
            # 统计全局
            global_total += 1
            if other_agent.get_pending_requests():
                global_occupied += len([r for r in other_agent.get_pending_requests() if r.status == "fulfilled"])

        # 公平性调整：如果本科室已占用较多资源，降低优先级
        # 如果本科室占用率高于全局平均，降低优先级
        avg_occupancy = global_occupied / max(1, global_total)
        dept_occupancy_ratio = 0.5  # 默认

        if dept_occupancy_ratio > self.department_quota:
            # 科室占用超限，降低优先级
            penalty = (dept_occupancy_ratio - self.department_quota) * 0.5
            return max(0.1, base_priority - penalty)

        return base_priority

    def should_request(self, time_step: int, current_demand: int,
                      available_beds: int, all_agents: List['Agent'] = None) -> bool:
        """公平策略：轮询机制，避免连续请求"""
        if current_demand <= 0:
            return False

        # 轮询间隔：每3步才允许请求一次
        if time_step - self.last_request_step < 3:
            return False

        # 公平策略：检查是否应该礼让（如果有更紧迫的请求）
        if all_agents and available_beds > 0:
            # 查找是否有等待更久的请求
            has_higher_priority_waiter = False
            for other_agent in all_agents:
                if other_agent.agent_id == self.agent.agent_id:
                    continue
                pending = other_agent.get_pending_requests()
                if pending:
                    oldest = min(r.time_step for r in pending)
                    if (time_step - oldest) > 2:  # 有人等待更久，礼让
                        has_higher_priority_waiter = True
                        break

            if has_higher_priority_waiter:
                return False

        self.last_request_step = time_step
        return True

    def select_target_beds(self, bed_pool: 'BedPool', request: 'Request') -> List[str]:
        """公平策略：轮询选择床位，优先选择长期未使用的"""
        target_beds = []

        # 收集所有可用床位
        all_available = [b for b in bed_pool.beds if b.is_available()]
        if not all_available:
            return []

        needed = request.requested_beds - request.fulfilled_beds

        # 轮询选择：按科室轮询顺序选择
        departments = list(bed_pool.department_beds.keys())

        # 找到本科室在轮询中的位置
        if self.agent.department in departments:
            dept_index = departments.index(self.agent.department)
        else:
            dept_index = 0

        # 从本科室开始轮询
        selected = []
        for offset in range(len(departments)):
            dept_idx = (dept_index + offset) % len(departments)
            dept_name = departments[dept_idx]
            dept_beds = bed_pool.get_beds_by_department(dept_name)
            available = [b.bed_id for b in dept_beds if b.is_available()]

            for bed_id in available:
                if bed_id not in selected:
                    selected.append(bed_id)
                    if len(selected) >= needed:
                        break

            if len(selected) >= needed:
                break

        return selected[:needed]


class StrategyFactory:
    """
    策略工厂

    根据策略类型创建对应的策略实例
    """

    _strategies = {
        StrategyType.AGGRESSIVE.value: AggressiveStrategy,
        StrategyType.CONSERVATIVE.value: ConservativeStrategy,
        StrategyType.FAIRNESS.value: FairnessStrategy,
    }

    @classmethod
    def create_strategy(cls, strategy_type: str, agent: 'Agent',
                       config: Optional[Dict] = None) -> Strategy:
        """
        创建策略实例

        Args:
            strategy_type: 策略类型字符串
            agent: 关联的Agent对象
            config: 策略配置

        Returns:
            Strategy: 策略实例

        Raises:
            ValueError: 未知策略类型
        """
        # 兼容大小写
        normalized_type = strategy_type.lower()
        if normalized_type == "fairness":
            normalized_type = "fairness"  # 标准化

        strategy_class = cls._strategies.get(normalized_type)
        if strategy_class is None:
            available = list(cls._strategies.keys())
            raise ValueError(f"未知策略类型: {strategy_type}，可用策略: {available}")

        return strategy_class(agent, config)

    @classmethod
    def get_available_strategies(cls) -> List[str]:
        """获取可用策略列表"""
        return list(cls._strategies.keys())


class StrategyManager:
    """
    策略管理器

    管理Agent的策略选择、切换和协调
    """

    def __init__(self, config: Optional[Dict] = None):
        """
        初始化策略管理器

        Args:
            config: 全局策略配置
        """
        self.config = config or {}
        self.agent_strategies: Dict[str, Strategy] = {}
        self.strategy_switch_history: Dict[str, List[Tuple[int, str]]] = {}  # agent_id -> [(step, new_strategy)]

    def register_agent(self, agent: 'Agent', strategy_type: Optional[str] = None) -> Strategy:
        """
        注册Agent并分配策略

        Args:
            agent: Agent对象
            strategy_type: 策略类型（如果为None，使用agent默认策略）

        Returns:
            Strategy: 创建的策略实例
        """
        if strategy_type is None:
            strategy_type = agent.strategy_type

        strategy = StrategyFactory.create_strategy(
            strategy_type, agent,
            self.config.get(strategy_type, {})
        )

        self.agent_strategies[agent.agent_id] = strategy
        self.strategy_switch_history[agent.agent_id] = []
        return strategy

    def get_strategy(self, agent_id: str) -> Optional[Strategy]:
        """
        获取Agent的策略

        Args:
            agent_id: Agent ID

        Returns:
            Optional[Strategy]: 策略实例
        """
        return self.agent_strategies.get(agent_id)

    def switch_strategy(self, agent_id: str, new_strategy_type: str,
                       time_step: int) -> bool:
        """
        切换Agent策略

        Args:
            agent_id: Agent ID
            new_strategy_type: 新策略类型
            time_step: 当前时间步

        Returns:
            bool: 切换是否成功
        """
        strategy = self.agent_strategies.get(agent_id)
        if strategy is None:
            return False

        try:
            new_strategy = StrategyFactory.create_strategy(
                new_strategy_type, strategy.agent,
                self.config.get(new_strategy_type, {})
            )
            self.agent_strategies[agent_id] = new_strategy
            self.strategy_switch_history[agent_id].append((time_step, new_strategy_type))
            return True
        except ValueError:
            return False

    def get_all_strategies(self) -> Dict[str, Strategy]:
        """获取所有Agent的策略"""
        return self.agent_strategies.copy()

    def get_strategy_distribution(self) -> Dict[str, int]:
        """
        获取当前策略分布统计

        Returns:
            Dict[str, int]: 各策略类型数量
        """
        distribution = {}
        for strategy in self.agent_strategies.values():
            strategy_type = strategy.strategy_type
            distribution[strategy_type] = distribution.get(strategy_type, 0) + 1
        return distribution

    def auto_adjust_strategies(self, time_step: int, all_agents: List['Agent'],
                              bed_pool: 'BedPool') -> Dict[str, str]:
        """
        自动调整策略（基于当前状态）

        Args:
            time_step: 当前时间步
            all_agents: 所有Agent列表
            bed_pool: 床位资源池

        Returns:
            Dict[str, str]: 调整记录 {agent_id: new_strategy_type}
        """
        adjustments = {}
        available_beds = bed_pool.get_available_count()
        utilization = bed_pool.get_utilization_rate()

        for agent in all_agents:
            strategy = self.agent_strategies.get(agent.agent_id)
            if strategy is None:
                continue

            current_type = strategy.strategy_type

            # 高压力场景：床位紧张
            if available_beds <= 5 and utilization > 0.9:
                if current_type != "aggressive":
                    # 切换到激进策略抢夺资源
                    if self.switch_strategy(agent.agent_id, "aggressive", time_step):
                        adjustments[agent.agent_id] = "aggressive"

            # 低压力场景：资源充足
            elif available_beds > 20 and utilization < 0.6:
                if current_type == "aggressive":
                    # 切回保守策略避免浪费
                    if self.switch_strategy(agent.agent_id, "conservative", time_step):
                        adjustments[agent.agent_id] = "conservative"

            # 中等压力：公平优先
            elif 5 < available_beds <= 20 and current_type not in ["fairness", "conservative"]:
                if self.switch_strategy(agent.agent_id, "fairness", time_step):
                    adjustments[agent.agent_id] = "fairness"

        return adjustments
