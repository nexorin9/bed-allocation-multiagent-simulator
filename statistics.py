"""
统计收集器模块
跟踪冲突次数、床位利用率、各科室满足率等指标
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from collections import defaultdict
from enum import Enum


class ConflictType(Enum):
    """冲突类型枚举"""
    PRIORITY_CONFLICT = "priority_conflict"       # 优先级冲突
    DOUBLE_BOOKING = "double_booking"             # 重床（同一床位被多次分配）
    FAIRNESS_VIOLATION = "fairness_violation"     # 公平性违规
    DEADLOCK = "deadlock"                         # 死锁（多个请求相互等待）
    RESOURCE_STARVATION = "resource_starvation"   # 资源饥饿（某科室长期得不到床位）


@dataclass
class ConflictEvent:
    """
    冲突事件记录

    Attributes:
        conflict_id: 冲突唯一标识
        conflict_type: 冲突类型
        time_step: 发生时间步
        involved_requests: 涉及的请求ID列表
        involved_agents: 涉及的Agent ID列表
        description: 冲突描述
        severity: 严重程度（1-5）
    """
    conflict_id: str
    conflict_type: ConflictType
    time_step: int
    involved_requests: List[str] = field(default_factory=list)
    involved_agents: List[str] = field(default_factory=list)
    description: str = ""
    severity: int = 1  # 1-5，5为最严重


@dataclass
class AllocationRecord:
    """
    分配记录

    Attributes:
        time_step: 分配发生的时间步
        request_id: 请求ID
        agent_id: Agent ID
        department: 科室
        beds_allocated: 分配的床位数
        beds_requested: 请求的床位数
        satisfaction_rate: 满足率
    """
    time_step: int
    request_id: str
    agent_id: str
    department: str
    beds_allocated: int
    beds_requested: int
    satisfaction_rate: float = 0.0


@dataclass
class WaitingRecord:
    """
    等待记录

    Attributes:
        time_step: 记录时间步
        request_id: 请求ID
        agent_id: Agent ID
        department: 科室
        beds_waiting: 等待的床位数
        waiting_duration: 已等待的时间步数
        urgency: 紧迫度
    """
    time_step: int
    request_id: str
    agent_id: str
    department: str
    beds_waiting: int
    waiting_duration: int
    urgency: float


class StatisticsCollector:
    """
    统计收集器

    跟踪仿真过程中的各类统计数据，包括冲突、分配、等待等

    Attributes:
        total_time_steps: 总时间步数
        conflicts: 冲突事件列表
        allocations: 分配记录列表
        waiting_records: 等待记录列表
        department_stats: 按科室汇总的统计
        time_step_stats: 按时间步汇总的统计
    """

    def __init__(self):
        """初始化统计收集器"""
        self.total_time_steps = 0

        # 冲突记录
        self.conflicts: List[ConflictEvent] = []
        self.conflict_counts: Dict[ConflictType, int] = defaultdict(int)

        # 分配记录
        self.allocations: List[AllocationRecord] = []

        # 等待记录
        self.waiting_records: List[WaitingRecord] = []

        # 科室统计
        self.department_stats: Dict[str, Dict[str, Any]] = defaultdict(lambda: {
            "total_requests": 0,
            "fulfilled_requests": 0,
            "rejected_requests": 0,
            "total_beds_requested": 0,
            "total_beds_allocated": 0,
            "total_waiting_time": 0,
            "max_waiting_time": 0,
            "conflict_count": 0
        })

        # 时间步统计
        self.time_step_stats: Dict[int, Dict[str, Any]] = defaultdict(lambda: {
            "allocations": 0,
            "rejections": 0,
            "conflicts": 0,
            "pending_requests": 0,
            "utilization_rate": 0.0
        })

        # 全局统计
        self.global_stats = {
            "total_requests": 0,
            "fulfilled_requests": 0,
            "rejected_requests": 0,
            "partial_requests": 0,  # 部分满足的请求
            "total_beds_requested": 0,
            "total_beds_allocated": 0,
            "total_conflicts": 0
        }

        # 床位统计
        self.total_beds = 0
        self.peak_utilization = 0.0
        self.utilization_history: List[float] = []

    def set_total_beds(self, total_beds: int) -> None:
        """
        设置总床位数

        Args:
            total_beds: 总床位数
        """
        self.total_beds = total_beds

    def set_total_time_steps(self, steps: int) -> None:
        """
        设置总时间步数

        Args:
            steps: 总时间步数
        """
        self.total_time_steps = steps

    def track_conflict(self, conflict: ConflictEvent) -> None:
        """
        记录冲突事件

        Args:
            conflict: 冲突事件对象
        """
        self.conflicts.append(conflict)
        self.conflict_counts[conflict.conflict_type] += 1
        self.global_stats["total_conflicts"] += 1

        # 更新涉及Agent的冲突计数
        for agent_id in conflict.involved_agents:
            for dept_stats in self.department_stats.values():
                # 查找该Agent对应的科室统计
                pass

        # 更新科室冲突统计
        for agent_id in conflict.involved_agents:
            if agent_id in self.department_stats:
                self.department_stats[agent_id]["conflict_count"] += 1

    def track_allocation(self, record: AllocationRecord) -> None:
        """
        记录分配结果

        Args:
            record: 分配记录对象
        """
        self.allocations.append(record)

        # 更新全局统计
        self.global_stats["total_requests"] += 1
        self.global_stats["total_beds_requested"] += record.beds_requested
        self.global_stats["total_beds_allocated"] += record.beds_allocated

        if record.beds_allocated >= record.beds_requested:
            self.global_stats["fulfilled_requests"] += 1
        elif record.beds_allocated > 0:
            self.global_stats["partial_requests"] += 1
        else:
            self.global_stats["rejected_requests"] += 1

        # 更新科室统计
        dept = record.department
        self.department_stats[dept]["total_requests"] += 1
        self.department_stats[dept]["total_beds_requested"] += record.beds_requested
        self.department_stats[dept]["total_beds_allocated"] += record.beds_allocated

        if record.beds_allocated >= record.beds_requested:
            self.department_stats[dept]["fulfilled_requests"] += 1
        elif record.beds_allocated > 0:
            self.department_stats[dept]["fulfilled_requests"] += 1  # 部分满足计入
        else:
            self.department_stats[dept]["rejected_requests"] += 1

    def track_waiting(self, record: WaitingRecord) -> None:
        """
        记录等待队列信息

        Args:
            record: 等待记录对象
        """
        self.waiting_records.append(record)

        # 更新科室等待统计
        dept = record.department
        self.department_stats[dept]["total_waiting_time"] += record.waiting_duration
        if record.waiting_duration > self.department_stats[dept]["max_waiting_time"]:
            self.department_stats[dept]["max_waiting_time"] = record.waiting_duration

    def record_time_step_stats(self, time_step: int, pending_count: int,
                               utilization_rate: float, allocation_count: int = 0,
                               rejection_count: int = 0, conflict_count: int = 0) -> None:
        """
        记录指定时间步的统计

        Args:
            time_step: 时间步
            pending_count: 待处理请求数
            utilization_rate: 床位利用率
            allocation_count: 分配数
            rejection_count: 拒绝数
            conflict_count: 冲突数
        """
        self.time_step_stats[time_step] = {
            "allocations": allocation_count,
            "rejections": rejection_count,
            "conflicts": conflict_count,
            "pending_requests": pending_count,
            "utilization_rate": utilization_rate
        }

        # 记录峰值利用率
        if utilization_rate > self.peak_utilization:
            self.peak_utilization = utilization_rate

        # 记录利用率历史
        self.utilization_history.append(utilization_rate)

    def get_conflict_rate(self) -> float:
        """
        计算冲突率

        Returns:
            float: 冲突率（0.0 - 1.0）
        """
        if self.total_time_steps == 0:
            return 0.0

        # 按时间步平均冲突数
        avg_conflicts_per_step = len(self.conflicts) / self.total_time_steps

        # 标准化到 0-1 范围（假设每步超过10个冲突为高冲突）
        conflict_rate = min(1.0, avg_conflicts_per_step / 10.0)
        return conflict_rate

    def get_conflict_rate_by_type(self) -> Dict[ConflictType, float]:
        """
        计算各类型冲突率

        Returns:
            Dict[ConflictType, float]: 各类型冲突占比
        """
        total = len(self.conflicts)
        if total == 0:
            return {ctype: 0.0 for ctype in ConflictType}

        return {
            ctype: count / total
            for ctype, count in self.conflict_counts.items()
        }

    def get_utilization(self, department: Optional[str] = None) -> float:
        """
        获取床位利用率

        Args:
            department: 科室筛选（None表示全局）

        Returns:
            float: 床位利用率（0.0 - 1.0）
        """
        if department:
            stats = self.department_stats.get(department, {})
            requested = stats.get("total_beds_requested", 0)
            allocated = stats.get("total_beds_allocated", 0)
            if requested == 0:
                return 0.0
            return allocated / requested

        # 全局利用率
        if self.global_stats["total_beds_requested"] == 0:
            return 0.0
        return self.global_stats["total_beds_allocated"] / self.global_stats["total_beds_requested"]

    def get_average_utilization(self) -> float:
        """
        获取平均利用率（基于时间序列）

        Returns:
            float: 平均利用率
        """
        if not self.utilization_history:
            return 0.0
        return sum(self.utilization_history) / len(self.utilization_history)

    def get_request_satisfaction_rate(self, department: Optional[str] = None) -> float:
        """
        获取请求满足率

        Args:
            department: 科室筛选（None表示全局）

        Returns:
            float: 请求满足率（0.0 - 1.0）
        """
        if department:
            stats = self.department_stats.get(department, {})
            total = stats.get("total_requests", 0)
            fulfilled = stats.get("fulfilled_requests", 0)
            if total == 0:
                return 0.0
            return fulfilled / total

        # 全局
        total = self.global_stats["total_requests"]
        fulfilled = self.global_stats["fulfilled_requests"]
        if total == 0:
            return 0.0
        return fulfilled / total

    def get_average_waiting_time(self, department: Optional[str] = None) -> float:
        """
        获取平均等待时间

        Args:
            department: 科室筛选（None表示全局）

        Returns:
            float: 平均等待时间步数
        """
        if department:
            stats = self.department_stats.get(department, {})
            total_waiting = stats.get("total_waiting_time", 0)
            total_requests = stats.get("total_requests", 0)
            if total_requests == 0:
                return 0.0
            return total_waiting / total_requests

        # 全局平均等待时间
        if not self.waiting_records:
            return 0.0
        total_waiting = sum(r.waiting_duration for r in self.waiting_records)
        return total_waiting / len(self.waiting_records)

    def get_department_summary(self) -> Dict[str, Dict[str, Any]]:
        """
        获取各科室统计摘要

        Returns:
            Dict[str, Dict[str, Any]]: 各科室统计
        """
        summary = {}
        for dept, stats in self.department_stats.items():
            total_req = stats.get("total_requests", 0)
            fulfilled = stats.get("fulfilled_requests", 0)
            rejected = stats.get("rejected_requests", 0)

            summary[dept] = {
                "total_requests": total_req,
                "fulfilled_requests": fulfilled,
                "rejected_requests": rejected,
                "satisfaction_rate": fulfilled / total_req if total_req > 0 else 0.0,
                "total_beds_requested": stats.get("total_beds_requested", 0),
                "total_beds_allocated": stats.get("total_beds_allocated", 0),
                "utilization": stats.get("total_beds_allocated", 0) / stats.get("total_beds_requested", 1),
                "average_waiting_time": stats.get("total_waiting_time", 0) / total_req if total_req > 0 else 0.0,
                "max_waiting_time": stats.get("max_waiting_time", 0),
                "conflict_count": stats.get("conflict_count", 0)
            }
        return summary

    def get_conflict_timeline(self) -> List[Dict[str, Any]]:
        """
        获取冲突时间线

        Returns:
            List[Dict[str, Any]]: 按时间步组织的冲突列表
        """
        timeline: Dict[int, List[Dict[str, Any]]] = defaultdict(list)

        for conflict in self.conflicts:
            timeline[conflict.time_step].append({
                "conflict_id": conflict.conflict_id,
                "type": conflict.conflict_type.value,
                "involved_requests": conflict.involved_requests,
                "involved_agents": conflict.involved_agents,
                "description": conflict.description,
                "severity": conflict.severity
            })

        return [
            {"time_step": ts, "conflicts": conflicts}
            for ts, conflicts in sorted(timeline.items())
        ]

    def get_allocation_timeline(self) -> List[Dict[str, Any]]:
        """
        获取分配时间线

        Returns:
            List[Dict[str, Any]]: 按时间步组织的分配列表
        """
        timeline: Dict[int, List[Dict[str, Any]]] = defaultdict(list)

        for alloc in self.allocations:
            timeline[alloc.time_step].append({
                "request_id": alloc.request_id,
                "agent_id": alloc.agent_id,
                "department": alloc.department,
                "beds_allocated": alloc.beds_allocated,
                "beds_requested": alloc.beds_requested,
                "satisfaction_rate": alloc.satisfaction_rate
            })

        return [
            {"time_step": ts, "allocations": allocs}
            for ts, allocs in sorted(timeline.items())
        ]

    def get_summary(self) -> Dict[str, Any]:
        """
        生成统计摘要

        Returns:
            Dict[str, Any]: 统计摘要字典
        """
        return {
            "global": {
                "total_requests": self.global_stats["total_requests"],
                "fulfilled_requests": self.global_stats["fulfilled_requests"],
                "partial_requests": self.global_stats["partial_requests"],
                "rejected_requests": self.global_stats["rejected_requests"],
                "request_satisfaction_rate": self.get_request_satisfaction_rate(),
                "total_beds_requested": self.global_stats["total_beds_requested"],
                "total_beds_allocated": self.global_stats["total_beds_allocated"],
                "bed_utilization": self.get_utilization(),
                "average_utilization": self.get_average_utilization(),
                "peak_utilization": self.peak_utilization,
                "total_conflicts": self.global_stats["total_conflicts"],
                "conflict_rate": self.get_conflict_rate(),
                "average_waiting_time": self.get_average_waiting_time(),
                "total_time_steps": self.total_time_steps
            },
            "departments": self.get_department_summary(),
            "conflict_types": {
                ctype.value: count
                for ctype, count in self.conflict_counts.items()
            },
            "conflict_rate_by_type": {
                ctype.value: rate
                for ctype, rate in self.get_conflict_rate_by_type().items()
            }
        }

    def get_fairness_index(self) -> float:
        """
        计算公平性指数（0.0 - 1.0）

        使用基尼系数的简化版本衡量各科室床位分配的公平性
        1.0 表示完全公平，0.0 表示完全不公平

        Returns:
            float: 公平性指数
        """
        if not self.department_stats:
            return 1.0

        # 计算各科室满足率
        satisfaction_rates = []
        for dept, stats in self.department_stats.items():
            total = stats.get("total_requests", 0)
            if total > 0:
                fulfilled = stats.get("fulfilled_requests", 0)
                satisfaction_rates.append(fulfilled / total)

        if not satisfaction_rates:
            return 1.0

        # 计算基尼系数
        n = len(satisfaction_rates)
        if n < 2:
            return 1.0

        sorted_rates = sorted(satisfaction_rates)
        cumulative = []
        running_sum = 0.0
        for rate in sorted_rates:
            running_sum += rate
            cumulative.append(running_sum)

        total_sum = sum(sorted_rates)
        if total_sum == 0:
            return 1.0

        # 基尼系数 = (2 * 累计和 - (n+1) * 平均值) / (n * 平均值)
        mean = total_sum / n
        gini = (2 * cumulative[-1] - (n + 1) * mean) / (n * mean)

        # 转换为公平性指数（1 - 基尼系数）
        fairness = 1.0 - max(0.0, min(1.0, gini))
        return fairness

    def reset(self) -> None:
        """重置所有统计信息"""
        self.total_time_steps = 0
        self.conflicts.clear()
        self.conflict_counts.clear()
        self.allocations.clear()
        self.waiting_records.clear()
        self.department_stats.clear()
        self.time_step_stats.clear()
        self.global_stats = {
            "total_requests": 0,
            "fulfilled_requests": 0,
            "rejected_requests": 0,
            "partial_requests": 0,
            "total_beds_requested": 0,
            "total_beds_allocated": 0,
            "total_conflicts": 0
        }
        self.peak_utilization = 0.0
        self.utilization_history.clear()

    def __repr__(self) -> str:
        return (
            f"StatisticsCollector("
            f"requests={self.global_stats['total_requests']}, "
            f"conflicts={self.global_stats['total_conflicts']}, "
            f"utilization={self.get_utilization():.2%})"
        )
