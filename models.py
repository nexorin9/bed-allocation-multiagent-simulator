"""
床位数据模型模块
定义床位（Bed）和床位资源池（BedPool）的核心数据结构
"""

from enum import Enum
from typing import Optional, List, Dict
from dataclasses import dataclass, field
import copy


class BedStatus(Enum):
    """床位状态枚举"""
    AVAILABLE = "available"      # 可用
    OCCUPIED = "occupied"       # 占用
    RESERVED = "reserved"       # 预留
    MAINTENANCE = "maintenance"  # 维护中
    BLOCKED = "blocked"         # 封锁


@dataclass
class Bed:
    """
    单张床位数据模型

    Attributes:
        bed_id: 床位唯一标识（如 "ICU-01"、"内科-015"）
        department: 所属科室（None表示公共床位）
        status: 当前状态
        occupant_id: 占用人ID（患者ID或AgentID）
        bed_type: 床位类型（如 "普通"、"ICU"、"儿科"）
    """
    bed_id: str
    department: Optional[str] = None
    status: BedStatus = BedStatus.AVAILABLE
    occupant_id: Optional[str] = None
    bed_type: str = "普通"

    def is_available(self) -> bool:
        """检查床位是否可用"""
        return self.status == BedStatus.AVAILABLE

    def allocate(self, occupant_id: str) -> bool:
        """
        分配床位给指定占用者

        Args:
            occupant_id: 占用者ID

        Returns:
            bool: 分配是否成功（床位可用时才能分配）
        """
        if self.is_available():
            self.status = BedStatus.OCCUPIED
            self.occupant_id = occupant_id
            return True
        return False

    def release(self) -> bool:
        """
        释放床位

        Returns:
            bool: 释放是否成功（床位占用时才能释放）
        """
        if self.status == BedStatus.OCCUPIED:
            self.status = BedStatus.AVAILABLE
            self.occupant_id = None
            return True
        return False

    def reserve(self, occupant_id: str) -> bool:
        """
        预留床位

        Args:
            occupant_id: 预留者ID

        Returns:
            bool: 预留是否成功
        """
        if self.is_available():
            self.status = BedStatus.RESERVED
            self.occupant_id = occupant_id
            return True
        return False

    def __repr__(self) -> str:
        return f"Bed({self.bed_id}, dept={self.department}, status={self.status.value}, occupant={self.occupant_id})"


@dataclass
class BedPool:
    """
    床位资源池

    管理一组床位资源，提供分配、释放、查询等功能

    Attributes:
        total_beds: 总床位数
        beds: 床位列表
        department_beds: 按科室索引的床位映射
    """
    total_beds: int = 0
    beds: List[Bed] = field(default_factory=list)
    department_beds: Dict[str, List[Bed]] = field(default_factory=dict)

    def __post_init__(self):
        """初始化科室索引"""
        self._rebuild_department_index()

    def _rebuild_department_index(self):
        """重建科室索引"""
        self.department_beds.clear()
        for bed in self.beds:
            dept = bed.department if bed.department else "_公共_"
            if dept not in self.department_beds:
                self.department_beds[dept] = []
            self.department_beds[dept].append(bed)

    def add_bed(self, bed: Bed) -> None:
        """
        添加床位到资源池

        Args:
            bed: 床位对象
        """
        self.beds.append(bed)
        self.total_beds += 1
        dept = bed.department if bed.department else "_公共_"
        if dept not in self.department_beds:
            self.department_beds[dept] = []
        self.department_beds[dept].append(bed)

    def allocate_bed(self, occupant_id: str, department: Optional[str] = None,
                     bed_type: Optional[str] = None) -> Optional[Bed]:
        """
        分配一张床位给占用者

        Args:
            occupant_id: 占用者ID
            department: 偏好科室（None表示任意科室）
            bed_type: 偏好床位类型（None表示任意类型）

        Returns:
            Optional[Bed]: 分配的床位对象，分配失败返回None
        """
        # 优先查找同科室床位
        candidate_beds = []
        if department:
            dept_beds = self.department_beds.get(department, [])
            candidate_beds = [b for b in dept_beds if b.is_available()]
            if bed_type:
                candidate_beds = [b for b in candidate_beds if b.bed_type == bed_type]

        # 如果同科室没有，查找公共床位
        if not candidate_beds:
            public_beds = self.department_beds.get("_公共_", [])
            candidate_beds = [b for b in public_beds if b.is_available()]
            if bed_type:
                candidate_beds = [b for b in candidate_beds if b.bed_type == bed_type]

        # 如果还没有，查找任意可用床位
        if not candidate_beds:
            all_available = [b for b in self.beds if b.is_available()]
            if bed_type:
                candidate_beds = [b for b in all_available if b.bed_type == bed_type]
            else:
                candidate_beds = all_available

        # 分配第一张可用床位
        for bed in candidate_beds:
            if bed.allocate(occupant_id):
                return bed
        return None

    def release_bed(self, bed_id: str) -> bool:
        """
        释放指定床位

        Args:
            bed_id: 床位ID

        Returns:
            bool: 释放是否成功
        """
        for bed in self.beds:
            if bed.bed_id == bed_id:
                return bed.release()
        return False

    def release_bed_by_occupant(self, occupant_id: str) -> bool:
        """
        根据占用者ID释放床位

        Args:
            occupant_id: 占用者ID

        Returns:
            bool: 释放是否成功
        """
        for bed in self.beds:
            if bed.occupant_id == occupant_id:
                return bed.release()
        return False

    def get_available_count(self, department: Optional[str] = None) -> int:
        """
        获取可用床位数量

        Args:
            department: 科室筛选（None表示所有科室）

        Returns:
            int: 可用床位数量
        """
        if department:
            beds = self.department_beds.get(department, [])
            return sum(1 for b in beds if b.is_available())
        return sum(1 for b in self.beds if b.is_available())

    def get_occupied_count(self, department: Optional[str] = None) -> int:
        """
        获取已占用床位数量

        Args:
            department: 科室筛选（None表示所有科室）

        Returns:
            int: 已占用床位数量
        """
        if department:
            beds = self.department_beds.get(department, [])
            return sum(1 for b in beds if b.status == BedStatus.OCCUPIED)
        return sum(1 for b in self.beds if b.status == BedStatus.OCCUPIED)

    def get_bed_by_id(self, bed_id: str) -> Optional[Bed]:
        """
        根据ID查找床位

        Args:
            bed_id: 床位ID

        Returns:
            Optional[Bed]: 床位对象，未找到返回None
        """
        for bed in self.beds:
            if bed.bed_id == bed_id:
                return bed
        return None

    def get_beds_by_department(self, department: str) -> List[Bed]:
        """
        获取指定科室的所有床位

        Args:
            department: 科室名称

        Returns:
            List[Bed]: 床位列表
        """
        return self.department_beds.get(department, []).copy()

    def get_beds_by_status(self, status: BedStatus) -> List[Bed]:
        """
        获取指定状态的所有床位

        Args:
            status: 床位状态

        Returns:
            List[Bed]: 床位列表
        """
        return [b for b in self.beds if b.status == status]

    def get_allocation_map(self) -> Dict[str, str]:
        """
        获取床位分配映射（床位ID -> 占用者ID）

        Returns:
            Dict[str, str]: 分配映射
        """
        return {bed.bed_id: bed.occupant_id
                for bed in self.beds
                if bed.status == BedStatus.OCCUPIED}

    def get_utilization_rate(self, department: Optional[str] = None) -> float:
        """
        获取床位利用率

        Args:
            department: 科室筛选（None表示所有科室）

        Returns:
            float: 利用率（0.0 - 1.0）
        """
        if department:
            beds = self.department_beds.get(department, [])
            total = len(beds)
            occupied = sum(1 for b in beds if b.status == BedStatus.OCCUPIED)
        else:
            total = self.total_beds
            occupied = self.get_occupied_count()

        if total == 0:
            return 0.0
        return occupied / total

    def get_status_summary(self) -> Dict[str, int]:
        """
        获取床位状态汇总

        Returns:
            Dict[str, int]: 各状态床位数量
        """
        summary = {status.value: 0 for status in BedStatus}
        for bed in self.beds:
            summary[bed.status.value] += 1
        return summary

    def __repr__(self) -> str:
        available = self.get_available_count()
        occupied = self.get_occupied_count()
        return f"BedPool(total={self.total_beds}, available={available}, occupied={occupied})"


@dataclass
class Request:
    """
    床位请求数据模型

    Attributes:
        request_id: 请求唯一标识
        agent_id: 请求发起者Agent ID
        time_step: 请求发起的时间步
        requested_beds: 请求的床位数量
        urgency: 紧迫度（0.0-1.0，1.0为最高）
        status: 请求状态（pending/fulfilled/rejected/waiting）
        fulfilled_beds: 已满足的床位数
    """
    request_id: str
    agent_id: str
    time_step: int
    requested_beds: int
    urgency: float = 0.5
    status: str = "pending"
    fulfilled_beds: int = 0

    def is_fulfilled(self) -> bool:
        """检查请求是否完全满足"""
        return self.status == "fulfilled" or self.fulfilled_beds >= self.requested_beds

    def is_pending(self) -> bool:
        """检查请求是否处于等待状态"""
        return self.status == "pending" or self.status == "waiting"

    def get_satisfaction_rate(self) -> float:
        """获取床位请求满足率"""
        if self.requested_beds == 0:
            return 1.0
        return min(1.0, self.fulfilled_beds / self.requested_beds)

    def __repr__(self) -> str:
        return f"Request({self.request_id}, agent={self.agent_id}, step={self.time_step}, beds={self.requested_beds}, urgency={self.urgency:.2f}, status={self.status})"


@dataclass
class Agent:
    """
    科室护士长智能体（Agent）

    代表科室护士长发起床位请求，参与床位争夺博弈

    Attributes:
        agent_id: Agent唯一标识
        department: 科室名称
        priority: 基础优先级（0.0-1.0，1.0为最高）
        requested_beds: 每次请求的床位数量
        waiting_queue: 待处理的请求队列
        current_requests: 当前正在等待的请求
        strategy_type: 策略类型（aggressive/conservative/fair）
    """
    agent_id: str
    department: str
    priority: float = 0.5
    requested_beds: int = 1
    waiting_queue: List[Request] = field(default_factory=list)
    current_requests: List[Request] = field(default_factory=list)
    strategy_type: str = "fair"

    def generate_request(self, time_step: int, request_id: str) -> Request:
        """
        生成新的床位请求

        Args:
            time_step: 当前时间步
            request_id: 请求ID

        Returns:
            Request: 生成的请求对象
        """
        request = Request(
            request_id=request_id,
            agent_id=self.agent_id,
            time_step=time_step,
            requested_beds=self.requested_beds,
            urgency=self.priority
        )
        self.current_requests.append(request)
        return request

    def add_to_waiting_queue(self, request: Request) -> None:
        """
        将请求添加到等待队列

        Args:
            request: 请求对象
        """
        self.waiting_queue.append(request)

    def remove_from_waiting_queue(self, request: Request) -> bool:
        """
        从等待队列移除请求

        Args:
            request: 请求对象

        Returns:
            bool: 移除是否成功
        """
        if request in self.waiting_queue:
            self.waiting_queue.remove(request)
            return True
        return False

    def get_pending_requests(self) -> List[Request]:
        """
        获取所有待处理请求

        Returns:
            List[Request]: 待处理请求列表
        """
        return [r for r in self.waiting_queue if r.is_pending()]

    def update_request_status(self, request_id: str, status: str,
                             fulfilled_beds: int = 0) -> bool:
        """
        更新请求状态

        Args:
            request_id: 请求ID
            status: 新状态
            fulfilled_beds: 已满足床位数

        Returns:
            bool: 更新是否成功
        """
        for request in self.current_requests:
            if request.request_id == request_id:
                request.status = status
                request.fulfilled_beds = fulfilled_beds
                return True
        return False

    def get_effective_priority(self, time_step: int) -> float:
        """
        计算有效优先级（考虑等待时间衰减）

        等待时间越长，优先级逐渐提升，避免无限等待

        Args:
            time_step: 当前时间步

        Returns:
            float: 有效优先级
        """
        if not self.waiting_queue:
            return self.priority

        # 找到等待最久的请求
        oldest_request = min(self.waiting_queue, key=lambda r: r.time_step)
        waiting_time = time_step - oldest_request.time_step

        # 每等待3个时间步，优先级提升0.1，最高不超过1.0
        priority_boost = min(0.3, (waiting_time / 3) * 0.1)
        return min(1.0, self.priority + priority_boost)

    def compare_priority(self, other: 'Agent', time_step: int) -> int:
        """
        比较两个Agent的优先级

        Args:
            other: 另一个Agent
            time_step: 当前时间步

        Returns:
            int: 1表示self优先，-1表示other优先，0表示相同
        """
        self_priority = self.get_effective_priority(time_step)
        other_priority = other.get_effective_priority(time_step)

        if self_priority > other_priority:
            return 1
        elif self_priority < other_priority:
            return -1
        else:
            # 优先级相同时，按agent_id字典序排序
            if self.agent_id < other.agent_id:
                return 1
            elif self.agent_id > other.agent_id:
                return -1
            return 0

    def __repr__(self) -> str:
        pending = len(self.get_pending_requests())
        return f"Agent({self.agent_id}, dept={self.department}, priority={self.priority:.2f}, strategy={self.strategy_type}, pending={pending})"
