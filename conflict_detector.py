"""
冲突检测模块
实现床位争夺、优先级冲突、公平性违规等检测逻辑
"""

from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass, field
from collections import defaultdict
import logging

from models import Agent, Request, BedPool, Bed, BedStatus
from statistics import ConflictType, ConflictEvent


class ConflictDetector:
    """
    冲突检测器

    检测床位分配过程中的各类冲突：
    - 重床（double booking）：同一床位被多次分配
    - 优先级冲突（priority conflict）：低优先级请求先于高优先级被处理
    - 公平性违规（fairness violation）：某科室长期得不到床位
    - 死锁（deadlock）：多个请求相互等待
    - 资源饥饿（resource starvation）：某科室请求长期不被满足

    Attributes:
        environment: 仿真环境
        agents: Agent列表
        config: 配置
        conflict_history: 冲突历史记录
        fairness_threshold: 公平性违规阈值
    """

    def __init__(self, environment: Any, agents: List[Agent], config: Optional[Dict] = None):
        """
        初始化冲突检测器

        Args:
            environment: 仿真环境对象
            agents: Agent列表
            config: 配置字典
        """
        self.environment = environment
        self.agents = agents
        self.config = config or {}
        self.logger = logging.getLogger(__name__)

        # 公平性阈值：科室满足率低于此值视为不公平
        self.fairness_threshold = self.config.get("fairness_threshold", 0.3)

        # 饥饿检测阈值：等待超过此步数视为饥饿
        self.starvation_threshold = self.config.get("starvation_threshold", 10)

        # 冲突计数器
        self.conflict_counts: Dict[ConflictType, int] = defaultdict(int)

        # 历史记录
        self.conflict_history: List[ConflictEvent] = []

        # 冲突ID计数器
        self._conflict_id_counter = 0

        # 各科室分配计数（用于公平性跟踪）
        self.department_allocation_count: Dict[str, int] = defaultdict(int)

        # 各科室请求计数
        self.department_request_count: Dict[str, int] = defaultdict(int)

    def _generate_conflict_id(self) -> str:
        """生成唯一冲突ID"""
        self._conflict_id_counter += 1
        return f"CONF-{self._conflict_id_counter:06d}"

    def detect_double_booking(self) -> List[ConflictEvent]:
        """
        检测重床（double booking）

        同一床位被分配给多个请求者的情况

        Returns:
            List[ConflictEvent]: 检测到的重床冲突列表
        """
        conflicts = []
        bed_pool = self.environment.bed_pool

        # 构建床位分配映射：bed_id -> occupant_id
        allocation_map: Dict[str, str] = {}

        for bed in bed_pool.beds:
            if bed.status == BedStatus.OCCUPIED and bed.occupant_id:
                if bed.occupant_id in allocation_map:
                    # 发现重床：同一occupant_id已分配给另一床位，
                    # 这说明同一请求被分配了多张床，是正常行为
                    # 真正的重床是：一个床位有多个occupant
                    pass
                else:
                    allocation_map[bed.occupant_id] = bed.bed_id

        # 检查是否有床位被多次分配
        # 通过检查occupant_id是否有重复
        occupant_to_beds: Dict[str, List[str]] = defaultdict(list)
        for bed in bed_pool.beds:
            if bed.status == BedStatus.OCCUPIED and bed.occupant_id:
                occupant_to_beds[bed.occupant_id].append(bed.bed_id)

        for occupant_id, bed_ids in occupant_to_beds.items():
            if len(bed_ids) > 1:
                # 正常情况：一个请求可能需要多张床
                # 但如果occupant_id不是request格式，可能有问题
                if not occupant_id.startswith("REQ-") and not occupant_id.startswith("INIT-"):
                    conflict = ConflictEvent(
                        conflict_id=self._generate_conflict_id(),
                        conflict_type=ConflictType.DOUBLE_BOOKING,
                        time_step=self.environment.current_time_step,
                        involved_requests=[occupant_id],
                        involved_agents=[],
                        description=f"异常占用者 {occupant_id} 同时占用多张床位: {bed_ids}",
                        severity=3
                    )
                    conflicts.append(conflict)
                    self.conflict_history.append(conflict)
                    self.conflict_counts[ConflictType.DOUBLE_BOOKING] += 1

        # 检查pending_requests中是否有请求ID与实际占用不符
        pending_request_ids = {r.request_id for r in self.environment.pending_requests}
        for bed in bed_pool.beds:
            if bed.status == BedStatus.OCCUPIED and bed.occupant_id:
                # 如果床位被一个request占用，但该request不在pending列表中
                # 说明可能被错误分配
                if bed.occupant_id.startswith("REQ-") and bed.occupant_id not in pending_request_ids:
                    fulfilled_request_ids = {
                        r.request_id for r in self.environment.fulfilled_requests
                    }
                    if bed.occupant_id not in fulfilled_request_ids:
                        conflict = ConflictEvent(
                            conflict_id=self._generate_conflict_id(),
                            conflict_type=ConflictType.DOUBLE_BOOKING,
                            time_step=self.environment.current_time_step,
                            involved_requests=[bed.occupant_id],
                            involved_agents=[],
                            description=f"床位 {bed.bed_id} 被请求 {bed.occupant_id} 占用，但该请求既不在pending也不在fulfilled列表中",
                            severity=2
                        )
                        conflicts.append(conflict)
                        self.conflict_history.append(conflict)
                        self.conflict_counts[ConflictType.DOUBLE_BOOKING] += 1

        return conflicts

    def detect_priority_conflict(self) -> List[ConflictEvent]:
        """
        检测优先级冲突

        当低优先级请求先于高优先级请求被处理时触发

        Returns:
            List[ConflictEvent]: 检测到的优先级冲突列表
        """
        conflicts = []
        current_step = self.environment.current_time_step
        pending_requests = self.environment.pending_requests

        if not pending_requests or len(pending_requests) < 2:
            return conflicts

        # 按紧迫度排序
        sorted_requests = sorted(
            pending_requests,
            key=lambda r: (-r.urgency, r.time_step, r.request_id)
        )

        # 检查是否有请求的实际处理顺序与优先级不符
        # 记录已处理的请求（fulfilled或waiting但已有部分满足）
        processed_requests: Set[str] = set()

        # 检查fulfilled_requests中是否有低优先级先于高优先级完成的情况
        fulfilled_sorted = sorted(
            self.environment.fulfilled_requests,
            key=lambda r: r.time_step
        )

        # 追踪各时间步的处理情况
        for request in fulfilled_sorted:
            agent = self.environment.get_agent(request.agent_id)
            if not agent:
                continue

            # 查找是否有更高优先级的请求还在等待
            higher_priority_waiters = []
            for pending in pending_requests:
                if pending.request_id == request.request_id:
                    continue
                pending_agent = self.environment.get_agent(pending.agent_id)
                if not pending_agent:
                    continue

                # 比较优先级：考虑等待时间提升
                pending_priority = pending_agent.get_effective_priority(current_step)
                request_priority = agent.get_effective_priority(current_step)

                if pending_priority > request_priority:
                    # 发现高优先级请求在等待，低优先级请求却先被满足
                    higher_priority_waiters.append(pending)

            if higher_priority_waiters:
                # 计算优先级差距
                request_priority = agent.get_effective_priority(current_step)
                avg_waiting_priority = sum(
                    self.environment.get_agent(p.agent_id).get_effective_priority(current_step)
                    for p in higher_priority_waiters
                    if self.environment.get_agent(p.agent_id)
                ) / len(higher_priority_waiters)

                priority_gap = avg_waiting_priority - request_priority

                if priority_gap > 0.1:  # 优先级差距超过0.1
                    conflict = ConflictEvent(
                        conflict_id=self._generate_conflict_id(),
                        conflict_type=ConflictType.PRIORITY_CONFLICT,
                        time_step=current_step,
                        involved_requests=[request.request_id],
                        involved_agents=[r.agent_id for r in higher_priority_waiters],
                        description=(
                            f"优先级冲突：请求 {request.request_id}(优先级={request_priority:.2f}) "
                            f"被满足，但 {len(higher_priority_waiters)} 个更高优先级请求仍在等待"
                        ),
                        severity=min(5, int(priority_gap * 10))
                    )
                    conflicts.append(conflict)
                    self.conflict_history.append(conflict)
                    self.conflict_counts[ConflictType.PRIORITY_CONFLICT] += 1

        return conflicts

    def detect_fairness_violation(self) -> List[ConflictEvent]:
        """
        检测公平性违规

        当某科室的床位满足率持续低于公平性阈值时触发

        Returns:
            List[ConflictEvent]: 检测到的公平性违规列表
        """
        conflicts = []
        current_step = self.environment.current_time_step

        # 收集各科室统计
        dept_stats: Dict[str, Dict[str, int]] = defaultdict(lambda: {
            "requests": 0,
            "fulfilled": 0,
            "waiting": 0
        })

        # 统计fulfilled_requests
        for request in self.environment.fulfilled_requests:
            agent = self.environment.get_agent(request.agent_id)
            if agent:
                dept = agent.department
                dept_stats[dept]["fulfilled"] += 1

        # 统计pending_requests
        for request in self.environment.pending_requests:
            agent = self.environment.get_agent(request.agent_id)
            if agent:
                dept = agent.department
                dept_stats[dept]["waiting"] += 1

        # 统计rejected_requests
        for request in self.environment.rejected_requests:
            agent = self.environment.get_agent(request.agent_id)
            if agent:
                dept = agent.department
                dept_stats[dept]["requests"] += 1

        # 计算各科室满足率
        for dept, stats in dept_stats.items():
            total_requests = stats["fulfilled"] + stats["waiting"] + stats["requests"]
            if total_requests == 0:
                continue

            stats["total"] = total_requests
            satisfaction_rate = stats["fulfilled"] / total_requests

            # 检查是否低于公平性阈值
            if satisfaction_rate < self.fairness_threshold and stats["waiting"] > 0:
                # 查找该科室等待最久的请求
                dept_pending = [
                    r for r in self.environment.pending_requests
                    if self.environment.get_agent(r.agent_id).department == dept
                ]

                if dept_pending:
                    longest_wait = current_step - min(r.time_step for r in dept_pending)

                    conflict = ConflictEvent(
                        conflict_id=self._generate_conflict_id(),
                        conflict_type=ConflictType.FAIRNESS_VIOLATION,
                        time_step=current_step,
                        involved_requests=[r.request_id for r in dept_pending],
                        involved_agents=[r.agent_id for r in dept_pending],
                        description=(
                            f"公平性违规：科室 {dept} 满足率 {satisfaction_rate:.1%} "
                            f"低于阈值 {self.fairness_threshold:.1%}，"
                            f"等待请求数 {stats['waiting']}，最长等待 {longest_wait} 步"
                        ),
                        severity=min(5, int((self.fairness_threshold - satisfaction_rate) * 20) + 1)
                    )
                    conflicts.append(conflict)
                    self.conflict_history.append(conflict)
                    self.conflict_counts[ConflictType.FAIRNESS_VIOLATION] += 1

        return conflicts

    def detect_deadlock(self) -> List[ConflictEvent]:
        """
        检测死锁

        多个请求相互等待形成循环依赖的情况

        Returns:
            List[ConflictEvent]: 检测到的死锁列表
        """
        conflicts = []
        current_step = self.environment.current_time_step
        pending_requests = self.environment.pending_requests

        # 简化死锁检测：查找等待时间超长且请求之间形成环的情况
        # 构建请求等待图：request -> 等待的床位数

        if len(pending_requests) < 2:
            return conflicts

        # 查找超长等待的请求
        very_old_requests = [
            r for r in pending_requests
            if (current_step - r.time_step) > self.starvation_threshold * 2
        ]

        if len(very_old_requests) >= 2:
            # 检查这些请求是否都来自不同科室但都在等待
            departments = set()
            for r in very_old_requests:
                agent = self.environment.get_agent(r.agent_id)
                if agent:
                    departments.add(agent.department)

            if len(departments) >= 2:
                conflict = ConflictEvent(
                    conflict_id=self._generate_conflict_id(),
                    conflict_type=ConflictType.DEADLOCK,
                    time_step=current_step,
                    involved_requests=[r.request_id for r in very_old_requests],
                    involved_agents=[r.agent_id for r in very_old_requests],
                    description=(
                        f"疑似死锁：{len(very_old_requests)} 个请求等待超 "
                        f"{self.starvation_threshold * 2} 步，涉及 {len(departments)} 个科室"
                    ),
                    severity=4
                )
                conflicts.append(conflict)
                self.conflict_history.append(conflict)
                self.conflict_counts[ConflictType.DEADLOCK] += 1

        return conflicts

    def detect_resource_starvation(self) -> List[ConflictEvent]:
        """
        检测资源饥饿

        当某科室请求长期得不到满足时触发

        Returns:
            List[ConflictEvent]: 检测到的资源饥饿列表
        """
        conflicts = []
        current_step = self.environment.current_time_step

        for agent in self.agents:
            pending_requests = agent.get_pending_requests()

            for request in pending_requests:
                waiting_time = current_step - request.time_step

                if waiting_time > self.starvation_threshold:
                    # 计算紧迫度
                    urgency = request.urgency * (1.0 + waiting_time / 20.0)

                    conflict = ConflictEvent(
                        conflict_id=self._generate_conflict_id(),
                        conflict_type=ConflictType.RESOURCE_STARVATION,
                        time_step=current_step,
                        involved_requests=[request.request_id],
                        involved_agents=[agent.agent_id],
                        description=(
                            f"资源饥饿：科室 {agent.department} 的请求 "
                            f"{request.request_id} 已等待 {waiting_time} 步"
                            f"（阈值={self.starvation_threshold}），"
                            f"紧迫度={urgency:.2f}"
                        ),
                        severity=min(5, int(waiting_time / self.starvation_threshold))
                    )
                    conflicts.append(conflict)
                    self.conflict_history.append(conflict)
                    self.conflict_counts[ConflictType.RESOURCE_STARVATION] += 1

        return conflicts

    def detect_all(self) -> List[ConflictEvent]:
        """
        执行所有冲突检测

        Returns:
            List[ConflictEvent]: 所有检测到的冲突列表
        """
        all_conflicts = []

        # 重床检测
        all_conflicts.extend(self.detect_double_booking())

        # 优先级冲突检测
        all_conflicts.extend(self.detect_priority_conflict())

        # 公平性违规检测
        all_conflicts.extend(self.detect_fairness_violation())

        # 死锁检测
        all_conflicts.extend(self.detect_deadlock())

        # 资源饥饿检测
        all_conflicts.extend(self.detect_resource_starvation())

        return all_conflicts

    def generate_conflict_report(self, conflicts: Optional[List[ConflictEvent]] = None) -> Dict[str, Any]:
        """
        生成冲突报告

        Args:
            conflicts: 冲突列表（如果为None，使用历史记录）

        Returns:
            Dict[str, Any]: 冲突报告字典
        """
        if conflicts is None:
            conflicts = self.conflict_history

        if not conflicts:
            return {
                "summary": "无冲突记录",
                "total_conflicts": 0,
                "by_type": {},
                "by_severity": {},
                "timeline": [],
                "recommendations": ["继续保持当前分配策略"]
            }

        # 按类型统计
        by_type: Dict[str, int] = defaultdict(int)
        by_severity: Dict[int, List[str]] = defaultdict(list)
        by_time_step: Dict[int, List[Dict[str, Any]]] = defaultdict(list)

        for conflict in conflicts:
            by_type[conflict.conflict_type.value] += 1
            by_severity[conflict.severity].append(conflict.conflict_id)
            by_time_step[conflict.time_step].append({
                "conflict_id": conflict.conflict_id,
                "type": conflict.conflict_type.value,
                "description": conflict.description,
                "severity": conflict.severity,
                "involved_agents": conflict.involved_agents
            })

        # 生成时间线
        timeline = [
            {"time_step": ts, "conflicts": confs}
            for ts, confs in sorted(by_time_step.items())
        ]

        # 生成建议
        recommendations = []
        total_conflicts = len(conflicts)

        if by_type.get(ConflictType.PRIORITY_CONFLICT.value, 0) > total_conflicts * 0.3:
            recommendations.append(
                "优先级冲突较多，考虑调整Agent优先级计算策略，"
                "或增加优先级提升幅度以减少低优先级请求等待时间"
            )

        if by_type.get(ConflictType.FAIRNESS_VIOLATION.value, 0) > 3:
            recommendations.append(
                "公平性违规频发，建议引入公平策略（FairnessStrategy），"
                "或调整科室间床位分配权重"
            )

        if by_type.get(ConflictType.RESOURCE_STARVATION.value, 0) > 5:
            recommendations.append(
                "资源饥饿严重，建议增加公共床位池容量，"
                "或提高饥饿请求的优先级上限"
            )

        if by_type.get(ConflictType.DEADLOCK.value, 0) > 0:
            recommendations.append(
                "检测到疑似死锁，建议增加床位释放机制的灵活性，"
                "或实现请求超时自动取消功能"
            )

        if by_type.get(ConflictType.DOUBLE_BOOKING.value, 0) > 0:
            recommendations.append(
                "检测到重床异常，建议检查床位分配逻辑的原子性"
            )

        if not recommendations:
            recommendations.append("当前系统运行平稳，无明显冲突")

        report = {
            "summary": f"共检测到 {total_conflicts} 个冲突",
            "total_conflicts": total_conflicts,
            "by_type": dict(by_type),
            "by_severity": {
                sev: len(ids) for sev, ids in by_severity.items()
            },
            "timeline": timeline,
            "recommendations": recommendations,
            "severity_distribution": {
                "critical (5)": len(by_severity.get(5, [])),
                "high (4)": len(by_severity.get(4, [])),
                "medium (3)": len(by_severity.get(3, [])),
                "low (2)": len(by_severity.get(2, [])),
                "info (1)": len(by_severity.get(1, []))
            }
        }

        return report

    def get_conflict_summary(self) -> Dict[str, Any]:
        """
        获取冲突统计摘要

        Returns:
            Dict[str, Any]: 冲突统计摘要
        """
        return {
            "total_conflicts": len(self.conflict_history),
            "by_type": dict(self.conflict_counts),
            "by_type_percentage": {
                ctype.value: count / len(self.conflict_history) * 100
                if self.conflict_history else 0
                for ctype, count in self.conflict_counts.items()
            },
            "severity_stats": {
                "avg_severity": sum(c.severity for c in self.conflict_history) / len(self.conflict_history)
                if self.conflict_history else 0,
                "max_severity": max((c.severity for c in self.conflict_history), default=0),
                "critical_count": sum(1 for c in self.conflict_history if c.severity >= 4)
            }
        }

    def reset(self) -> None:
        """重置冲突检测器状态"""
        self.conflict_history.clear()
        self.conflict_counts.clear()
        self.department_allocation_count.clear()
        self.department_request_count.clear()
        self._conflict_id_counter = 0

    def __repr__(self) -> str:
        return (
            f"ConflictDetector("
            f"total_conflicts={len(self.conflict_history)}, "
            f"by_type={dict(self.conflict_counts)})"
        )