"""
models.py 单元测试
测试 Bed 和 BedPool 数据模型
"""

import pytest
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import (
    Bed, BedPool, BedStatus, Agent, Request
)


class TestBed:
    """测试 Bed 类"""

    def test_bed_creation(self):
        """测试床位创建"""
        bed = Bed(bed_id="ICU-01", department="ICU", bed_type="ICU")
        assert bed.bed_id == "ICU-01"
        assert bed.department == "ICU"
        assert bed.status == BedStatus.AVAILABLE
        assert bed.occupant_id is None
        assert bed.bed_type == "ICU"

    def test_bed_creation_defaults(self):
        """测试床位默认属性"""
        bed = Bed(bed_id="普通-001")
        assert bed.bed_id == "普通-001"
        assert bed.department is None
        assert bed.status == BedStatus.AVAILABLE
        assert bed.occupant_id is None
        assert bed.bed_type == "普通"

    def test_is_available(self):
        """测试床位可用性检查"""
        bed = Bed(bed_id="测试-001")
        assert bed.is_available() is True

        bed.status = BedStatus.OCCUPIED
        assert bed.is_available() is False

        bed.status = BedStatus.RESERVED
        assert bed.is_available() is False

    def test_allocate_success(self):
        """测试成功分配床位"""
        bed = Bed(bed_id="测试-001")
        result = bed.allocate("patient-001")

        assert result is True
        assert bed.status == BedStatus.OCCUPIED
        assert bed.occupant_id == "patient-001"

    def test_allocate_failure_when_occupied(self):
        """测试分配失败-床位已被占用"""
        bed = Bed(bed_id="测试-001")
        bed.allocate("patient-001")
        result = bed.allocate("patient-002")

        assert result is False
        assert bed.occupant_id == "patient-001"  # 保持原占用者

    def test_allocate_failure_when_reserved(self):
        """测试分配失败-床位已被预留"""
        bed = Bed(bed_id="测试-001")
        bed.reserve("patient-001")
        result = bed.allocate("patient-002")

        assert result is False
        assert bed.occupant_id == "patient-001"  # 保持原预留者

    def test_release_success(self):
        """测试成功释放床位"""
        bed = Bed(bed_id="测试-001")
        bed.allocate("patient-001")
        result = bed.release()

        assert result is True
        assert bed.status == BedStatus.AVAILABLE
        assert bed.occupant_id is None

    def test_release_failure_when_not_occupied(self):
        """测试释放失败-床位未占用"""
        bed = Bed(bed_id="测试-001")
        result = bed.release()

        assert result is False
        assert bed.status == BedStatus.AVAILABLE

    def test_reserve_success(self):
        """测试成功预留床位"""
        bed = Bed(bed_id="测试-001")
        result = bed.reserve("agent-001")

        assert result is True
        assert bed.status == BedStatus.RESERVED
        assert bed.occupant_id == "agent-001"

    def test_reserve_failure_when_occupied(self):
        """测试预留失败-床位已被占用"""
        bed = Bed(bed_id="测试-001")
        bed.allocate("patient-001")
        result = bed.reserve("agent-001")

        assert result is False
        assert bed.occupant_id == "patient-001"

    def test_bed_repr(self):
        """测试床位字符串表示"""
        bed = Bed(bed_id="ICU-01", department="ICU")
        repr_str = repr(bed)
        assert "ICU-01" in repr_str
        assert "ICU" in repr_str
        assert "available" in repr_str


class TestBedPool:
    """测试 BedPool 类"""

    def test_bedpool_creation(self):
        """测试床位池创建"""
        pool = BedPool(total_beds=0, beds=[])
        assert pool.total_beds == 0
        assert len(pool.beds) == 0

    def test_add_bed(self):
        """测试添加床位"""
        pool = BedPool()
        bed = Bed(bed_id="内科-001", department="内科")
        pool.add_bed(bed)

        assert pool.total_beds == 1
        assert len(pool.beds) == 1
        assert pool.get_bed_by_id("内科-001") == bed

    def test_add_bed_updates_department_index(self):
        """测试添加床位更新科室索引"""
        pool = BedPool()
        bed1 = Bed(bed_id="内科-001", department="内科")
        bed2 = Bed(bed_id="内科-002", department="内科")
        bed3 = Bed(bed_id="外科-001", department="外科")

        pool.add_bed(bed1)
        pool.add_bed(bed2)
        pool.add_bed(bed3)

        assert len(pool.department_beds["内科"]) == 2
        assert len(pool.department_beds["外科"]) == 1

    def test_add_public_bed(self):
        """测试添加公共床位"""
        pool = BedPool()
        bed = Bed(bed_id="公共-001", department=None)
        pool.add_bed(bed)

        assert pool.total_beds == 1
        assert "_公共_" in pool.department_beds
        assert len(pool.department_beds["_公共_"]) == 1

    def test_allocate_bed_success(self):
        """测试成功分配床位"""
        pool = BedPool()
        bed1 = Bed(bed_id="内科-001", department="内科")
        bed2 = Bed(bed_id="内科-002", department="内科")
        pool.add_bed(bed1)
        pool.add_bed(bed2)

        allocated = pool.allocate_bed("patient-001", department="内科")

        assert allocated == bed1
        assert bed1.status == BedStatus.OCCUPIED
        assert bed1.occupant_id == "patient-001"

    def test_allocate_bed_fallback_to_public(self):
        """测试分配失败时回退到公共床位"""
        pool = BedPool()
        bed1 = Bed(bed_id="内科-001", department="内科")
        bed2 = Bed(bed_id="公共-001", department=None)  # 公共床位
        pool.add_bed(bed1)
        pool.add_bed(bed2)

        # 内科床位全被占用，分配公共床位
        bed1.allocate("patient-001")
        allocated = pool.allocate_bed("patient-002", department="内科")

        assert allocated == bed2
        assert bed2.occupant_id == "patient-002"

    def test_allocate_bed_fallback_to_any(self):
        """测试分配失败时回退到任意可用床位"""
        pool = BedPool()
        bed1 = Bed(bed_id="内科-001", department="内科")
        bed2 = Bed(bed_id="外科-001", department="外科")
        pool.add_bed(bed1)
        pool.add_bed(bed2)

        # 分配时优先同科室，但其他科室也有可用床位
        bed1.allocate("patient-001")
        allocated = pool.allocate_bed("patient-002", department="内科")

        # 应该分配外科的床位（因为内科没有，公共也没有）
        assert allocated == bed2

    def test_allocate_bed_failure_when_full(self):
        """测试分配失败-床位已满"""
        pool = BedPool()
        bed = Bed(bed_id="内科-001", department="内科")
        pool.add_bed(bed)
        bed.allocate("patient-001")

        allocated = pool.allocate_bed("patient-002")

        assert allocated is None

    def test_allocate_bed_empty_pool(self):
        """测试分配失败-空床位池"""
        pool = BedPool()

        allocated = pool.allocate_bed("patient-001")

        assert allocated is None

    def test_allocate_bed_by_type(self):
        """测试按类型分配床位"""
        pool = BedPool()
        bed1 = Bed(bed_id="普通-001", department="内科", bed_type="普通")
        bed2 = Bed(bed_id="ICU-001", department="内科", bed_type="ICU")
        pool.add_bed(bed1)
        pool.add_bed(bed2)

        allocated = pool.allocate_bed("patient-001", department="内科", bed_type="ICU")

        assert allocated == bed2
        assert bed2.bed_type == "ICU"

    def test_release_bed_success(self):
        """测试成功释放床位"""
        pool = BedPool()
        bed = Bed(bed_id="内科-001", department="内科")
        pool.add_bed(bed)
        bed.allocate("patient-001")

        result = pool.release_bed("内科-001")

        assert result is True
        assert bed.status == BedStatus.AVAILABLE
        assert bed.occupant_id is None

    def test_release_bed_failure_not_found(self):
        """测试释放失败-床位不存在"""
        pool = BedPool()

        result = pool.release_bed("不存在的床位")

        assert result is False

    def test_release_bed_by_occupant_success(self):
        """测试根据占用者释放床位"""
        pool = BedPool()
        bed1 = Bed(bed_id="内科-001", department="内科")
        bed2 = Bed(bed_id="内科-002", department="内科")
        pool.add_bed(bed1)
        pool.add_bed(bed2)
        bed1.allocate("patient-001")
        bed2.allocate("patient-002")

        result = pool.release_bed_by_occupant("patient-001")

        assert result is True
        assert bed1.status == BedStatus.AVAILABLE
        assert bed2.status == BedStatus.OCCUPIED  # 另一个不受影响

    def test_release_bed_by_occupant_failure(self):
        """测试根据占用者释放失败"""
        pool = BedPool()

        result = pool.release_bed_by_occupant("不存在的占用者")

        assert result is False

    def test_get_available_count(self):
        """测试获取可用床位数"""
        pool = BedPool()
        bed1 = Bed(bed_id="内科-001", department="内科")
        bed2 = Bed(bed_id="内科-002", department="内科")
        bed3 = Bed(bed_id="外科-001", department="外科")
        pool.add_bed(bed1)
        pool.add_bed(bed2)
        pool.add_bed(bed3)

        bed1.allocate("patient-001")

        assert pool.get_available_count() == 2
        assert pool.get_available_count(department="内科") == 1
        assert pool.get_available_count(department="外科") == 1

    def test_get_occupied_count(self):
        """测试获取已占用床位数"""
        pool = BedPool()
        bed1 = Bed(bed_id="内科-001", department="内科")
        bed2 = Bed(bed_id="内科-002", department="内科")
        bed3 = Bed(bed_id="外科-001", department="外科")
        pool.add_bed(bed1)
        pool.add_bed(bed2)
        pool.add_bed(bed3)

        bed1.allocate("patient-001")
        bed2.allocate("patient-002")

        assert pool.get_occupied_count() == 2
        assert pool.get_occupied_count(department="内科") == 2
        assert pool.get_occupied_count(department="外科") == 0

    def test_get_bed_by_id(self):
        """测试根据ID获取床位"""
        pool = BedPool()
        bed1 = Bed(bed_id="内科-001", department="内科")
        bed2 = Bed(bed_id="内科-002", department="内科")
        pool.add_bed(bed1)
        pool.add_bed(bed2)

        found = pool.get_bed_by_id("内科-001")
        assert found == bed1

        not_found = pool.get_bed_by_id("不存在的ID")
        assert not_found is None

    def test_get_beds_by_department(self):
        """测试获取科室床位列表"""
        pool = BedPool()
        bed1 = Bed(bed_id="内科-001", department="内科")
        bed2 = Bed(bed_id="内科-002", department="内科")
        bed3 = Bed(bed_id="外科-001", department="外科")
        pool.add_bed(bed1)
        pool.add_bed(bed2)
        pool.add_bed(bed3)

        dept_beds = pool.get_beds_by_department("内科")
        assert len(dept_beds) == 2
        assert bed1 in dept_beds
        assert bed2 in dept_beds

        empty_dept = pool.get_beds_by_department("不存在的科室")
        assert len(empty_dept) == 0

    def test_get_beds_by_status(self):
        """测试按状态获取床位"""
        pool = BedPool()
        bed1 = Bed(bed_id="内科-001", department="内科")
        bed2 = Bed(bed_id="内科-002", department="内科")
        bed3 = Bed(bed_id="外科-001", department="外科")
        pool.add_bed(bed1)
        pool.add_bed(bed2)
        pool.add_bed(bed3)

        bed1.allocate("patient-001")
        bed2.reserve("agent-001")

        available_beds = pool.get_beds_by_status(BedStatus.AVAILABLE)
        occupied_beds = pool.get_beds_by_status(BedStatus.OCCUPIED)
        reserved_beds = pool.get_beds_by_status(BedStatus.RESERVED)

        assert bed3 in available_beds
        assert len(available_beds) == 1
        assert bed1 in occupied_beds
        assert len(occupied_beds) == 1
        assert bed2 in reserved_beds
        assert len(reserved_beds) == 1

    def test_get_allocation_map(self):
        """测试获取分配映射"""
        pool = BedPool()
        bed1 = Bed(bed_id="内科-001", department="内科")
        bed2 = Bed(bed_id="内科-002", department="内科")
        pool.add_bed(bed1)
        pool.add_bed(bed2)

        bed1.allocate("patient-001")
        bed2.allocate("patient-002")

        allocation_map = pool.get_allocation_map()

        assert allocation_map == {"内科-001": "patient-001", "内科-002": "patient-002"}

    def test_get_utilization_rate(self):
        """测试获取床位利用率"""
        pool = BedPool()
        bed1 = Bed(bed_id="内科-001", department="内科")
        bed2 = Bed(bed_id="内科-002", department="内科")
        bed3 = Bed(bed_id="外科-001", department="外科")
        bed4 = Bed(bed_id="外科-002", department="外科")
        pool.add_bed(bed1)
        pool.add_bed(bed2)
        pool.add_bed(bed3)
        pool.add_bed(bed4)

        bed1.allocate("patient-001")
        bed2.allocate("patient-002")

        # 总利用率: 2/4 = 0.5
        assert pool.get_utilization_rate() == 0.5

        # 内科利用率: 2/2 = 1.0
        assert pool.get_utilization_rate(department="内科") == 1.0

        # 外科利用率: 0/2 = 0.0
        assert pool.get_utilization_rate(department="外科") == 0.0

    def test_get_utilization_rate_empty_pool(self):
        """测试空床位池利用率"""
        pool = BedPool()

        assert pool.get_utilization_rate() == 0.0

    def test_get_status_summary(self):
        """测试获取状态汇总"""
        pool = BedPool()
        bed1 = Bed(bed_id="内科-001", department="内科")
        bed2 = Bed(bed_id="内科-002", department="内科")
        bed3 = Bed(bed_id="外科-001", department="外科")
        pool.add_bed(bed1)
        pool.add_bed(bed2)
        pool.add_bed(bed3)

        bed1.allocate("patient-001")
        bed2.reserve("agent-001")

        summary = pool.get_status_summary()

        assert summary["available"] == 1  # 外科-001
        assert summary["occupied"] == 1  # 内科-001
        assert summary["reserved"] == 1  # 内科-002
        assert summary["maintenance"] == 0
        assert summary["blocked"] == 0

    def test_bedpool_repr(self):
        """测试床位池字符串表示"""
        pool = BedPool()
        bed1 = Bed(bed_id="内科-001", department="内科")
        bed2 = Bed(bed_id="内科-002", department="内科")
        pool.add_bed(bed1)
        pool.add_bed(bed2)

        repr_str = repr(pool)
        assert "total=2" in repr_str


class TestRequest:
    """测试 Request 类"""

    def test_request_creation(self):
        """测试请求创建"""
        request = Request(
            request_id="req-001",
            agent_id="agent-001",
            time_step=1,
            requested_beds=3,
            urgency=0.8
        )

        assert request.request_id == "req-001"
        assert request.agent_id == "agent-001"
        assert request.time_step == 1
        assert request.requested_beds == 3
        assert request.urgency == 0.8
        assert request.status == "pending"
        assert request.fulfilled_beds == 0

    def test_request_defaults(self):
        """测试请求默认属性"""
        request = Request(
            request_id="req-001",
            agent_id="agent-001",
            time_step=1,
            requested_beds=1
        )

        assert request.urgency == 0.5
        assert request.status == "pending"
        assert request.fulfilled_beds == 0

    def test_is_fulfilled(self):
        """测试请求是否满足"""
        request = Request(
            request_id="req-001",
            agent_id="agent-001",
            time_step=1,
            requested_beds=3,
            fulfilled_beds=3
        )
        assert request.is_fulfilled() is True

        request.fulfilled_beds = 2
        assert request.is_fulfilled() is False

        request.status = "fulfilled"
        assert request.is_fulfilled() is True

    def test_is_pending(self):
        """测试请求是否等待中"""
        request = Request(
            request_id="req-001",
            agent_id="agent-001",
            time_step=1,
            requested_beds=1,
            status="pending"
        )
        assert request.is_pending() is True

        request.status = "waiting"
        assert request.is_pending() is True

        request.status = "fulfilled"
        assert request.is_pending() is False

    def test_get_satisfaction_rate(self):
        """测试请求满足率"""
        request = Request(
            request_id="req-001",
            agent_id="agent-001",
            time_step=1,
            requested_beds=4,
            fulfilled_beds=2
        )
        assert request.get_satisfaction_rate() == 0.5

        request.fulfilled_beds = 6
        assert request.get_satisfaction_rate() == 1.0  # 最多100%

        request.requested_beds = 0
        request.fulfilled_beds = 0
        assert request.get_satisfaction_rate() == 1.0  # 无请求时满足率100%

    def test_request_repr(self):
        """测试请求字符串表示"""
        request = Request(
            request_id="req-001",
            agent_id="agent-001",
            time_step=1,
            requested_beds=3,
            urgency=0.8
        )
        repr_str = repr(request)
        assert "req-001" in repr_str
        assert "agent-001" in repr_str
        assert "3" in repr_str


class TestAgent:
    """测试 Agent 类"""

    def test_agent_creation(self):
        """测试Agent创建"""
        agent = Agent(
            agent_id="agent-001",
            department="内科",
            priority=0.7,
            requested_beds=2,
            strategy_type="aggressive"
        )

        assert agent.agent_id == "agent-001"
        assert agent.department == "内科"
        assert agent.priority == 0.7
        assert agent.requested_beds == 2
        assert agent.strategy_type == "aggressive"
        assert len(agent.waiting_queue) == 0
        assert len(agent.current_requests) == 0

    def test_agent_defaults(self):
        """测试Agent默认属性"""
        agent = Agent(agent_id="agent-001", department="内科")

        assert agent.priority == 0.5
        assert agent.requested_beds == 1
        assert agent.strategy_type == "fair"

    def test_generate_request(self):
        """测试生成请求"""
        agent = Agent(
            agent_id="agent-001",
            department="内科",
            priority=0.7,
            requested_beds=2
        )

        request = agent.generate_request(time_step=1, request_id="req-001")

        assert request.request_id == "req-001"
        assert request.agent_id == "agent-001"
        assert request.time_step == 1
        assert request.requested_beds == 2
        assert request.urgency == 0.7
        assert request in agent.current_requests

    def test_add_to_waiting_queue(self):
        """测试添加到等待队列"""
        agent = Agent(agent_id="agent-001", department="内科")
        request = Request(
            request_id="req-001",
            agent_id="agent-001",
            time_step=1,
            requested_beds=1
        )

        agent.add_to_waiting_queue(request)

        assert request in agent.waiting_queue

    def test_remove_from_waiting_queue(self):
        """测试从等待队列移除"""
        agent = Agent(agent_id="agent-001", department="内科")
        request = Request(
            request_id="req-001",
            agent_id="agent-001",
            time_step=1,
            requested_beds=1
        )
        agent.add_to_waiting_queue(request)

        result = agent.remove_from_waiting_queue(request)

        assert result is True
        assert request not in agent.waiting_queue

    def test_remove_from_waiting_queue_not_found(self):
        """测试从等待队列移除失败"""
        agent = Agent(agent_id="agent-001", department="内科")
        request = Request(
            request_id="req-001",
            agent_id="agent-001",
            time_step=1,
            requested_beds=1
        )

        result = agent.remove_from_waiting_queue(request)

        assert result is False

    def test_get_pending_requests(self):
        """测试获取待处理请求"""
        agent = Agent(agent_id="agent-001", department="内科")
        req1 = Request(request_id="req-001", agent_id="agent-001", time_step=1, requested_beds=1, status="pending")
        req2 = Request(request_id="req-002", agent_id="agent-001", time_step=1, requested_beds=1, status="waiting")
        req3 = Request(request_id="req-003", agent_id="agent-001", time_step=1, requested_beds=1, status="fulfilled")

        agent.waiting_queue.extend([req1, req2, req3])

        pending = agent.get_pending_requests()

        assert len(pending) == 2
        assert req1 in pending
        assert req2 in pending
        assert req3 not in pending

    def test_update_request_status(self):
        """测试更新请求状态"""
        agent = Agent(agent_id="agent-001", department="内科")
        request = agent.generate_request(time_step=1, request_id="req-001")

        result = agent.update_request_status("req-001", "fulfilled", fulfilled_beds=2)

        assert result is True
        assert request.status == "fulfilled"
        assert request.fulfilled_beds == 2

    def test_update_request_status_not_found(self):
        """测试更新请求状态失败"""
        agent = Agent(agent_id="agent-001", department="内科")
        agent.generate_request(time_step=1, request_id="req-001")

        result = agent.update_request_status("不存在的请求", "fulfilled")

        assert result is False

    def test_get_effective_priority_no_waiting(self):
        """测试有效优先级-无等待"""
        agent = Agent(agent_id="agent-001", department="内科", priority=0.5)

        effective_priority = agent.get_effective_priority(time_step=1)

        assert effective_priority == 0.5

    def test_get_effective_priority_with_waiting(self):
        """测试有效优先级-有等待"""
        agent = Agent(agent_id="agent-001", department="内科", priority=0.5)
        req = Request(request_id="req-001", agent_id="agent-001", time_step=1, requested_beds=1)
        agent.add_to_waiting_queue(req)

        # 等待3个时间步后，优先级应提升0.1
        effective_priority = agent.get_effective_priority(time_step=4)

        assert effective_priority == 0.6

    def test_get_effective_priority_max_cap(self):
        """测试有效优先级上限"""
        agent = Agent(agent_id="agent-001", department="内科", priority=0.9)
        req = Request(request_id="req-001", agent_id="agent-001", time_step=1, requested_beds=1)
        agent.add_to_waiting_queue(req)

        # 等待很长时间，优先级不应超过1.0
        effective_priority = agent.get_effective_priority(time_step=100)

        assert effective_priority == 1.0

    def test_compare_priority(self):
        """测试优先级比较"""
        agent1 = Agent(agent_id="agent-001", department="内科", priority=0.7)
        agent2 = Agent(agent_id="agent-002", department="外科", priority=0.5)

        result = agent1.compare_priority(agent2, time_step=1)

        assert result == 1  # agent1 优先级更高

    def test_compare_priority_equal(self):
        """测试优先级比较-相等时按agent_id排序"""
        agent1 = Agent(agent_id="agent-001", department="内科", priority=0.5)
        agent2 = Agent(agent_id="agent-002", department="外科", priority=0.5)

        result = agent1.compare_priority(agent2, time_step=1)

        assert result == 1  # agent-001 < agent-002 字典序

    def test_agent_repr(self):
        """测试Agent字符串表示"""
        agent = Agent(
            agent_id="agent-001",
            department="内科",
            priority=0.7,
            strategy_type="aggressive"
        )

        repr_str = repr(agent)
        assert "agent-001" in repr_str
        assert "内科" in repr_str
        assert "aggressive" in repr_str


class TestEdgeCases:
    """边界情况测试"""

    def test_allocate_multiple_beds_same_occupant(self):
        """测试同一占用者分配多张床位"""
        pool = BedPool()
        bed1 = Bed(bed_id="内科-001", department="内科")
        bed2 = Bed(bed_id="内科-002", department="内科")
        pool.add_bed(bed1)
        pool.add_bed(bed2)

        pool.allocate_bed("patient-001")
        pool.allocate_bed("patient-001")

        assert pool.get_occupied_count() == 2

    def test_release_then_allocate(self):
        """测试释放后再分配"""
        pool = BedPool()
        bed = Bed(bed_id="内科-001", department="内科")
        pool.add_bed(bed)

        bed.allocate("patient-001")
        bed.release()
        pool.allocate_bed("patient-002")

        assert bed.occupant_id == "patient-002"

    def test_bed_status_transitions(self):
        """测试床位状态转换"""
        bed = Bed(bed_id="测试-001")

        # AVAILABLE -> OCCUPIED -> AVAILABLE
        bed.allocate("patient-001")
        assert bed.status == BedStatus.OCCUPIED

        bed.release()
        assert bed.status == BedStatus.AVAILABLE

        # AVAILABLE -> RESERVED -> OCCUPIED
        bed.reserve("agent-001")
        assert bed.status == BedStatus.RESERVED

        bed.status = BedStatus.AVAILABLE  # 模拟预留后释放
        bed.allocate("patient-001")
        assert bed.status == BedStatus.OCCUPIED

    def test_empty_pool_operations(self):
        """测试空床位池操作"""
        pool = BedPool()

        assert pool.get_available_count() == 0
        assert pool.get_occupied_count() == 0
        assert pool.get_utilization_rate() == 0.0
        assert pool.get_allocation_map() == {}
        assert pool.get_status_summary()["available"] == 0

    def test_large_scale_allocation(self):
        """测试大规模床位分配"""
        pool = BedPool()

        # 创建100张床位
        for i in range(100):
            bed = Bed(bed_id=f"内科-{i:03d}", department="内科")
            pool.add_bed(bed)

        assert pool.total_beds == 100

        # 分配50张床位
        for i in range(50):
            pool.allocate_bed(f"patient-{i:03d}")

        assert pool.get_available_count() == 50
        assert pool.get_occupied_count() == 50
        assert pool.get_utilization_rate() == 0.5


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
