"""
仿真环境模块
管理床位资源、Agent注册、事件调度
"""

from typing import Dict, List, Optional, Any, Tuple
from collections import defaultdict
import logging

from models import BedPool, Bed, BedStatus, Agent, Request


class SimulationError(Exception):
    """仿真相关异常"""
    pass


class Environment:
    """
    仿真环境类

    管理床位资源池、注册的Agent集合、待处理的请求队列、当前时间步

    Attributes:
        bed_pool: 床位资源池
        agents: 已注册的Agent字典 {agent_id: Agent}
        pending_requests: 待处理的请求队列
        current_time_step: 当前时间步
        config: 配置管理器
        logger: 日志记录器
        allocation_history: 分配历史记录
        rejected_requests: 被拒绝的请求记录
    """

    def __init__(self, config: Any):
        """
        初始化仿真环境

        Args:
            config: ConfigManager配置管理器
        """
        self.config = config
        self.logger = logging.getLogger(__name__)

        # 初始化床位资源池
        total_beds = config.get("beds.total_beds", 100)
        self.bed_pool = BedPool()
        self._initialize_beds(total_beds)

        # Agent管理
        self.agents: Dict[str, Agent] = {}

        # 请求管理
        self.pending_requests: List[Request] = []
        self.fulfilled_requests: List[Request] = []
        self.rejected_requests: List[Request] = []

        # 时间步
        self.current_time_step = 0

        # 统计信息
        self.allocation_history: List[Dict[str, Any]] = []
        self.total_allocations = 0
        self.total_rejections = 0

    def _initialize_beds(self, total_beds: int) -> None:
        """
        初始化床位资源

        Args:
            total_beds: 总床位数
        """
        departments = self.config.get("beds.departments", [])
        initial_occupancy = self.config.get("beds.initial_occupancy_rate", 0.85)

        if not departments:
            # 无科室定义，创建通用床位
            for i in range(total_beds):
                bed = Bed(
                    bed_id=f"BED-{i+1:03d}",
                    bed_type="普通"
                )
                self.bed_pool.add_bed(bed)
        else:
            # 按科室分配床位
            beds_per_dept = total_beds // len(departments)
            extra_beds = total_beds % len(departments)

            for idx, dept in enumerate(departments):
                # 分配基础床位数
                dept_beds = beds_per_dept + (1 if idx < extra_beds else 0)

                for i in range(dept_beds):
                    bed = Bed(
                        bed_id=f"{dept}-{i+1:02d}",
                        department=dept,
                        bed_type=self._get_bed_type(dept)
                    )
                    self.bed_pool.add_bed(bed)

            # 创建公共床位池（用于跨科室调配）
            public_beds = max(5, total_beds // 20)  # 至少5张公共床位
            for i in range(public_beds):
                bed = Bed(
                    bed_id=f"PUBLIC-{i+1:02d}",
                    department=None,
                    bed_type="普通"
                )
                self.bed_pool.add_bed(bed)

        # 应用初始占用率
        self._apply_initial_occupancy(initial_occupancy)

        self.logger.info(f"床位初始化完成: 总计 {self.bed_pool.total_beds} 张")

    def _get_bed_type(self, department: str) -> str:
        """
        根据科室确定床位类型

        Args:
            department: 科室名称

        Returns:
            str: 床位类型
        """
        dept_bed_types = {
            "ICU": "ICU",
            "急诊": "急诊",
            "儿科": "儿科",
            "妇产科": "产科",
            "骨科": "骨科",
            "神经科": "神经科",
            "内科": "普通",
            "外科": "普通",
        }
        return dept_bed_types.get(department, "普通")

    def _apply_initial_occupancy(self, occupancy_rate: float) -> None:
        """
        应用初始占用率

        Args:
            occupancy_rate: 占用率 (0.0-1.0)
        """
        total_beds = self.bed_pool.total_beds
        occupied_count = int(total_beds * occupancy_rate)

        beds_to_occupy = [b for b in self.bed_pool.beds if b.is_available()][:occupied_count]

        for bed in beds_to_occupy:
            bed.allocate(f"INIT-{bed.bed_id}")

        self.logger.debug(f"初始占用率应用: {occupied_count}/{total_beds} 床位被占用")

    def register_agent(self, agent: Agent) -> bool:
        """
        注册Agent到环境

        Args:
            agent: Agent对象

        Returns:
            bool: 注册是否成功（agent_id唯一时成功）
        """
        if agent.agent_id in self.agents:
            self.logger.warning(f"Agent {agent.agent_id} 已存在，注册失败")
            return False

        self.agents[agent.agent_id] = agent
        self.logger.info(f"Agent注册成功: {agent}")
        return True

    def unregister_agent(self, agent_id: str) -> bool:
        """
        注销Agent

        Args:
            agent_id: Agent ID

        Returns:
            bool: 注销是否成功
        """
        if agent_id in self.agents:
            agent = self.agents.pop(agent_id)
            self.logger.info(f"Agent已注销: {agent_id}")
            return True
        return False

    def get_agent(self, agent_id: str) -> Optional[Agent]:
        """
        获取指定Agent

        Args:
            agent_id: Agent ID

        Returns:
            Optional[Agent]: Agent对象，未找到返回None
        """
        return self.agents.get(agent_id)

    def get_all_agents(self) -> List[Agent]:
        """
        获取所有已注册的Agent

        Returns:
            List[Agent]: Agent列表
        """
        return list(self.agents.values())

    def receive_request(self, request: Request) -> bool:
        """
        接收床位请求

        Args:
            request: 请求对象

        Returns:
            bool: 接收是否成功
        """
        if request.agent_id not in self.agents:
            self.logger.warning(f"收到未知Agent的请求: {request.agent_id}")
            return False

        self.pending_requests.append(request)
        self.logger.debug(f"收到请求: {request}")
        return True

    def get_pending_requests(self, agent_id: Optional[str] = None) -> List[Request]:
        """
        获取待处理请求

        Args:
            agent_id: 可选，按Agent筛选

        Returns:
            List[Request]: 请求列表
        """
        if agent_id:
            return [r for r in self.pending_requests if r.agent_id == agent_id]
        return self.pending_requests.copy()

    def allocate_beds(self) -> Dict[str, Any]:
        """
        执行床位分配逻辑

        按优先级排序待处理请求，依次分配床位

        Returns:
            Dict[str, Any]: 分配结果统计
        """
        if not self.pending_requests:
            return {"allocated": 0, "rejected": 0, "remaining": 0}

        # 按紧迫度和时间步排序请求
        sorted_requests = sorted(
            self.pending_requests,
            key=lambda r: (-r.urgency, r.time_step, r.request_id)
        )

        allocation_results = []
        rejected_requests = []
        allocated_count = 0
        rejected_count = 0

        for request in sorted_requests:
            agent = self.agents.get(request.agent_id)
            if not agent:
                rejected_requests.append(request)
                rejected_count += 1
                continue

            # 尝试分配请求的床位数
            beds_needed = request.requested_beds - request.fulfilled_beds
            beds_allocated = 0

            for _ in range(beds_needed):
                bed = self.bed_pool.allocate_bed(
                    occupant_id=request.request_id,
                    department=agent.department
                )
                if bed:
                    beds_allocated += 1
                else:
                    break  # 床位不足

            # 更新请求状态
            request.fulfilled_beds += beds_allocated

            if request.fulfilled_beds >= request.requested_beds:
                request.status = "fulfilled"
                self.pending_requests.remove(request)
                self.fulfilled_requests.append(request)
            else:
                request.status = "waiting"
                # 仍然保留在pending中，等待下一轮

            # 记录分配结果
            if beds_allocated > 0:
                allocation_results.append({
                    "request_id": request.request_id,
                    "agent_id": request.agent_id,
                    "department": agent.department,
                    "beds_allocated": beds_allocated,
                    "time_step": self.current_time_step
                })
                allocated_count += beds_allocated

            self.total_allocations += beds_allocated

        # 处理被拒绝的请求
        for request in rejected_requests:
            self.pending_requests.remove(request)
            request.status = "rejected"
            self.rejected_requests.append(request)
            self.total_rejections += 1

        # 记录分配历史
        self.allocation_history.append({
            "time_step": self.current_time_step,
            "allocations": allocation_results,
            "allocated_count": allocated_count,
            "rejected_count": rejected_count
        })

        self.logger.info(
            f"第 {self.current_time_step} 步分配完成: "
            f"分配 {allocated_count} 床位, 拒绝 {rejected_count} 请求"
        )

        return {
            "allocated": allocated_count,
            "rejected": rejected_count,
            "remaining": len(self.pending_requests)
        }

    def release_beds_by_request(self, request_id: str) -> int:
        """
        释放与指定请求关联的床位

        Args:
            request_id: 请求ID

        Returns:
            int: 释放的床位数
        """
        beds_to_release = [
            bed for bed in self.bed_pool.beds
            if bed.occupant_id == request_id
        ]

        released_count = 0
        for bed in beds_to_release:
            if bed.release():
                released_count += 1

        if released_count > 0:
            self.logger.debug(f"释放请求 {request_id} 的 {released_count} 张床位")

        return released_count

    def release_agent_beds(self, agent_id: str) -> int:
        """
        释放指定Agent占用的所有床位

        Args:
            agent_id: Agent ID

        Returns:
            int: 释放的床位数
        """
        agent = self.agents.get(agent_id)
        if not agent:
            return 0

        released_count = 0
        for request in agent.current_requests:
            released_count += self.release_beds_by_request(request.request_id)

        return released_count

    def advance_time(self) -> int:
        """
        推进仿真时间步

        Returns:
            int: 新时间步编号
        """
        self.current_time_step += 1
        self.logger.debug(f"时间步推进: {self.current_time_step}")
        return self.current_time_step

    def get_state(self) -> Dict[str, Any]:
        """
        查询环境当前状态

        Returns:
            Dict[str, Any]: 环境状态字典
        """
        return {
            "time_step": self.current_time_step,
            "bed_pool": {
                "total_beds": self.bed_pool.total_beds,
                "available": self.bed_pool.get_available_count(),
                "occupied": self.bed_pool.get_occupied_count(),
                "utilization_rate": self.bed_pool.get_utilization_rate()
            },
            "agents": {
                "total": len(self.agents),
                "registered": [
                    {
                        "agent_id": a.agent_id,
                        "department": a.department,
                        "pending_requests": len(a.get_pending_requests())
                    }
                    for a in self.agents.values()
                ]
            },
            "requests": {
                "pending": len(self.pending_requests),
                "fulfilled": len(self.fulfilled_requests),
                "rejected": len(self.rejected_requests)
            },
            "statistics": {
                "total_allocations": self.total_allocations,
                "total_rejections": self.total_rejections
            }
        }

    def get_department_status(self) -> Dict[str, Dict[str, int]]:
        """
        获取各科室床位状态

        Returns:
            Dict[str, Dict[str, int]]: 各科室床位统计
        """
        departments = self.config.get("beds.departments", [])
        status = {}

        for dept in departments:
            beds = self.bed_pool.get_beds_by_department(dept)
            available = sum(1 for b in beds if b.is_available())
            occupied = sum(1 for b in beds if b.status == BedStatus.OCCUPIED)
            status[dept] = {
                "total": len(beds),
                "available": available,
                "occupied": occupied,
                "utilization": len(beds) / self.bed_pool.total_beds if beds else 0
            }

        # 添加公共床位
        public_beds = self.bed_pool.get_beds_by_department("_公共_")
        if public_beds:
            status["_公共_"] = {
                "total": len(public_beds),
                "available": sum(1 for b in public_beds if b.is_available()),
                "occupied": sum(1 for b in public_beds if b.status == BedStatus.OCCUPIED),
                "utilization": 0
            }

        return status

    def get_waiting_queue_summary(self) -> List[Dict[str, Any]]:
        """
        获取等待队列摘要

        Returns:
            List[Dict[str, Any]]: 各Agent等待请求摘要
        """
        summary = []

        for agent in self.agents.values():
            pending = agent.get_pending_requests()
            if pending:
                for request in pending:
                    waiting_time = self.current_time_step - request.time_step
                    summary.append({
                        "agent_id": agent.agent_id,
                        "department": agent.department,
                        "request_id": request.request_id,
                        "beds_needed": request.requested_beds - request.fulfilled_beds,
                        "urgency": request.urgency,
                        "waiting_time": waiting_time
                    })

        # 按紧迫度排序
        summary.sort(key=lambda x: (-x["urgency"], x["waiting_time"]))
        return summary

    def reset(self) -> None:
        """
        重置仿真环境（保持床位结构，重置状态）
        """
        self.current_time_step = 0
        self.pending_requests.clear()
        self.fulfilled_requests.clear()
        self.rejected_requests.clear()
        self.allocation_history.clear()
        self.total_allocations = 0
        self.total_rejections = 0

        # 重置所有床位
        for bed in self.bed_pool.beds:
            if bed.status != BedStatus.AVAILABLE:
                bed.release()

        # 重置所有Agent状态
        for agent in self.agents.values():
            agent.waiting_queue.clear()
            agent.current_requests.clear()

        self.logger.info("环境已重置")

    def __repr__(self) -> str:
        return (
            f"Environment(time_step={self.current_time_step}, "
            f"beds={self.bed_pool}, "
            f"agents={len(self.agents)}, "
            f"pending_requests={len(self.pending_requests)})"
        )