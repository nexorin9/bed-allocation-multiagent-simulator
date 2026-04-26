"""
environment.py 单元测试
测试仿真环境类
"""

import pytest
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from environment import Environment
from models import Agent, Request, Bed, BedPool, BedStatus
from config_manager import ConfigManager


class MockConfig:
    """模拟配置类，用于测试"""

    def __init__(self, config_dict=None):
        self._config = config_dict or self._default_config()

    def _default_config(self):
        return {
            "beds": {
                "total_beds": 10,
                "departments": ["内科", "外科"],
                "initial_occupancy_rate": 0.0,
            },
        }

    def get(self, key, default=None):
        keys = key.split(".")
        value = self._config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value


def make_config(beds=None, departments=None, occupancy_rate=None):
    """创建测试用配置"""
    config = {
        "beds": {
            "total_beds": beds if beds is not None else 10,
            "departments": departments if departments is not None else [],
            "initial_occupancy_rate": occupancy_rate if occupancy_rate is not None else 0.0,
        }
    }
    return MockConfig(config)


class TestEnvironmentInit:
    """测试环境初始化"""

    def test_environment_creation_without_departments(self):
        """测试环境创建-无科室定义"""
        env = Environment(make_config(beds=5, departments=[], occupancy_rate=0.0))

        assert env.current_time_step == 0
        assert env.bed_pool.total_beds == 5
        assert len(env.agents) == 0
        assert len(env.pending_requests) == 0

    def test_environment_creation_with_departments(self):
        """测试环境创建-有科室定义"""
        env = Environment(make_config(beds=10, departments=["内科", "外科"], occupancy_rate=0.0))

        # 按科室分配 + 公共床位
        assert env.bed_pool.total_beds == 10 + max(5, 10 // 20)  # 10 + 5 = 15
        assert len(env.agents) == 0

    def test_environment_initial_occupancy(self):
        """测试初始占用率"""
        env = Environment(make_config(beds=10, departments=[], occupancy_rate=0.5))

        # 50% 占用率
        assert env.bed_pool.get_occupied_count() == 5
        assert env.bed_pool.get_available_count() == 5

    def test_environment_repr(self):
        """测试环境字符串表示"""
        env = Environment(make_config(beds=5, departments=[], occupancy_rate=0.0))

        repr_str = repr(env)
        assert "time_step=0" in repr_str
        assert "beds=" in repr_str
        assert "agents=0" in repr_str


class TestAgentRegistration:
    """测试Agent注册"""

    def test_register_agent_success(self):
        """测试成功注册Agent"""
        env = Environment(make_config())
        agent = Agent(agent_id="agent-001", department="内科")

        result = env.register_agent(agent)

        assert result is True
        assert "agent-001" in env.agents
        assert env.get_agent("agent-001") == agent
        assert env.get_all_agents() == [agent]

    def test_register_agent_duplicate_failure(self):
        """测试注册失败-重复ID"""
        env = Environment(make_config())
        agent1 = Agent(agent_id="agent-001", department="内科")
        agent2 = Agent(agent_id="agent-001", department="外科")

        env.register_agent(agent1)
        result = env.register_agent(agent2)

        assert result is False
        assert len(env.agents) == 1

    def test_unregister_agent_success(self):
        """测试成功注销Agent"""
        env = Environment(make_config())
        agent = Agent(agent_id="agent-001", department="内科")
        env.register_agent(agent)

        result = env.unregister_agent("agent-001")

        assert result is True
        assert "agent-001" not in env.agents
        assert env.get_agent("agent-001") is None

    def test_unregister_agent_not_found(self):
        """测试注销失败-不存在"""
        env = Environment(make_config())

        result = env.unregister_agent("不存在的agent")

        assert result is False

    def test_get_all_agents(self):
        """测试获取所有Agent"""
        env = Environment(make_config())
        agent1 = Agent(agent_id="agent-001", department="内科")
        agent2 = Agent(agent_id="agent-002", department="外科")
        env.register_agent(agent1)
        env.register_agent(agent2)

        agents = env.get_all_agents()

        assert len(agents) == 2
        assert agent1 in agents
        assert agent2 in agents


class TestRequestHandling:
    """测试请求处理"""

    def test_receive_request_success(self):
        """测试成功接收请求"""
        env = Environment(make_config())
        agent = Agent(agent_id="agent-001", department="内科")
        env.register_agent(agent)
        request = Request(
            request_id="req-001",
            agent_id="agent-001",
            time_step=1,
            requested_beds=2
        )

        result = env.receive_request(request)

        assert result is True
        assert request in env.pending_requests

    def test_receive_request_unknown_agent_failure(self):
        """测试接收请求失败-未知Agent"""
        env = Environment(make_config())
        request = Request(
            request_id="req-001",
            agent_id="unknown-agent",
            time_step=1,
            requested_beds=2
        )

        result = env.receive_request(request)

        assert result is False
        assert request not in env.pending_requests

    def test_get_pending_requests_all(self):
        """测试获取所有待处理请求"""
        env = Environment(make_config())
        agent = Agent(agent_id="agent-001", department="内科")
        env.register_agent(agent)
        req1 = Request(request_id="req-001", agent_id="agent-001", time_step=1, requested_beds=1)
        req2 = Request(request_id="req-002", agent_id="agent-001", time_step=1, requested_beds=1)
        env.receive_request(req1)
        env.receive_request(req2)

        pending = env.get_pending_requests()

        assert len(pending) == 2

    def test_get_pending_requests_by_agent(self):
        """测试按Agent筛选待处理请求"""
        env = Environment(make_config())
        agent1 = Agent(agent_id="agent-001", department="内科")
        agent2 = Agent(agent_id="agent-002", department="外科")
        env.register_agent(agent1)
        env.register_agent(agent2)
        req1 = Request(request_id="req-001", agent_id="agent-001", time_step=1, requested_beds=1)
        req2 = Request(request_id="req-002", agent_id="agent-002", time_step=1, requested_beds=1)
        env.receive_request(req1)
        env.receive_request(req2)

        pending_agent1 = env.get_pending_requests("agent-001")
        pending_agent2 = env.get_pending_requests("agent-002")

        assert len(pending_agent1) == 1
        assert pending_agent1[0].request_id == "req-001"
        assert len(pending_agent2) == 1
        assert pending_agent2[0].request_id == "req-002"


class TestBedAllocation:
    """测试床位分配"""

    def test_allocate_beds_success(self):
        """测试成功分配床位"""
        env = Environment(make_config())
        agent = Agent(agent_id="agent-001", department="内科")
        env.register_agent(agent)
        request = Request(
            request_id="req-001",
            agent_id="agent-001",
            time_step=1,
            requested_beds=2
        )
        env.receive_request(request)

        result = env.allocate_beds()

        assert result["allocated"] == 2
        assert result["rejected"] == 0
        assert result["remaining"] == 0
        assert request.status == "fulfilled"
        assert request.fulfilled_beds == 2

    def test_allocate_beds_partial(self):
        """测试部分分配床位"""
        # 3 beds, 66% occupancy = int(3 * 0.66) = int(1.98) = 1 bed occupied, 2 available
        env = Environment(make_config(beds=3, departments=[], occupancy_rate=0.66))
        agent = Agent(agent_id="agent-001", department="内科")
        env.register_agent(agent)
        request = Request(
            request_id="req-001",
            agent_id="agent-001",
            time_step=1,
            requested_beds=5
        )
        env.receive_request(request)

        result = env.allocate_beds()

        # 1 bed occupied (int(1.98)=1), 2 available
        assert result["allocated"] == 2  # 2 beds available
        assert result["rejected"] == 0
        assert result["remaining"] == 1
        assert request.status == "waiting"
        assert request.fulfilled_beds == 2

    def test_allocate_beds_no_pending_requests(self):
        """测试分配床位-无待处理请求"""
        env = Environment(make_config())

        result = env.allocate_beds()

        assert result["allocated"] == 0
        assert result["rejected"] == 0
        assert result["remaining"] == 0

    def test_allocate_beds_by_urgency(self):
        """测试按紧迫度排序分配"""
        env = Environment(make_config(beds=5, departments=[], occupancy_rate=0.0))
        agent1 = Agent(agent_id="agent-001", department="内科", priority=0.3)
        agent2 = Agent(agent_id="agent-002", department="外科", priority=0.9)
        env.register_agent(agent1)
        env.register_agent(agent2)

        # 低紧迫度请求
        req1 = Request(request_id="req-001", agent_id="agent-001", time_step=1, requested_beds=2, urgency=0.3)
        # 高紧迫度请求
        req2 = Request(request_id="req-002", agent_id="agent-002", time_step=1, requested_beds=2, urgency=0.9)
        env.receive_request(req1)
        env.receive_request(req2)

        # 5 beds available, 4 needed total. High urgency first (req2), then low (req1)
        result = env.allocate_beds()

        assert result["allocated"] == 4  # All 4 requested beds allocated
        # High urgency request (req2) fulfilled first
        assert req2.status == "fulfilled"
        assert req2.fulfilled_beds == 2
        # Low urgency request (req1) also fulfilled (enough beds)
        assert req1.status == "fulfilled"
        assert req1.fulfilled_beds == 2

    def test_allocate_beds_updates_statistics(self):
        """测试分配床位更新统计"""
        env = Environment(make_config())
        agent = Agent(agent_id="agent-001", department="内科")
        env.register_agent(agent)
        request = Request(
            request_id="req-001",
            agent_id="agent-001",
            time_step=1,
            requested_beds=3
        )
        env.receive_request(request)

        env.allocate_beds()

        assert env.total_allocations == 3
        assert len(env.allocation_history) == 1

    def test_release_beds_by_request(self):
        """测试释放与请求关联的床位"""
        env = Environment(make_config())
        agent = Agent(agent_id="agent-001", department="内科")
        env.register_agent(agent)
        request = Request(
            request_id="req-001",
            agent_id="agent-001",
            time_step=1,
            requested_beds=2
        )
        env.receive_request(request)
        env.allocate_beds()

        released = env.release_beds_by_request("req-001")

        assert released == 2
        assert env.bed_pool.get_available_count() == 10

    def test_release_agent_beds(self):
        """测试释放指定Agent的所有床位"""
        env = Environment(make_config())
        agent = Agent(agent_id="agent-001", department="内科")
        env.register_agent(agent)
        request = agent.generate_request(time_step=1, request_id="req-001")
        agent.add_to_waiting_queue(request)
        env.receive_request(request)
        env.allocate_beds()

        released = env.release_agent_beds("agent-001")

        assert released == 1
        assert env.bed_pool.get_available_count() == 10


class TestTimeStep:
    """测试时间步推进"""

    def test_advance_time(self):
        """测试时间步推进"""
        env = Environment(make_config())

        assert env.current_time_step == 0

        new_step = env.advance_time()
        assert new_step == 1
        assert env.current_time_step == 1

        new_step = env.advance_time()
        assert new_step == 2
        assert env.current_time_step == 2


class TestEnvironmentState:
    """测试环境状态查询"""

    def test_get_state(self):
        """测试获取环境状态"""
        env = Environment(make_config(beds=10, departments=[], occupancy_rate=0.5))
        agent = Agent(agent_id="agent-001", department="内科")
        env.register_agent(agent)
        request = Request(
            request_id="req-001",
            agent_id="agent-001",
            time_step=1,
            requested_beds=2
        )
        env.receive_request(request)

        state = env.get_state()

        assert state["time_step"] == 0
        assert state["bed_pool"]["total_beds"] == 10
        assert state["bed_pool"]["available"] == 5
        assert state["bed_pool"]["occupied"] == 5
        assert state["agents"]["total"] == 1
        assert state["requests"]["pending"] == 1
        assert state["requests"]["fulfilled"] == 0
        assert state["requests"]["rejected"] == 0

    def test_get_department_status(self):
        """测试获取科室状态"""
        env = Environment(make_config(beds=10, departments=["内科", "外科"], occupancy_rate=0.0))

        status = env.get_department_status()

        assert "内科" in status
        assert "外科" in status
        assert status["内科"]["total"] == 5  # 10 // 2
        assert status["内科"]["available"] == 5
        assert status["内科"]["occupied"] == 0

    def test_get_waiting_queue_summary(self):
        """测试获取等待队列摘要"""
        env = Environment(make_config(beds=10, departments=[], occupancy_rate=0.9))
        agent = Agent(agent_id="agent-001", department="内科")
        env.register_agent(agent)
        request = Request(
            request_id="req-001",
            agent_id="agent-001",
            time_step=1,
            requested_beds=3,
            urgency=0.8
        )
        env.receive_request(request)
        # Also add to agent's waiting queue (as would happen in real usage)
        agent.add_to_waiting_queue(request)
        env.advance_time()  # time_step = 1
        env.allocate_beds()  # Only 1 bed available

        summary = env.get_waiting_queue_summary()

        assert len(summary) == 1
        assert summary[0]["agent_id"] == "agent-001"
        assert summary[0]["beds_needed"] == 2  # 3 requested - 1 fulfilled
        assert summary[0]["urgency"] == 0.8
        # waiting_time = current_time_step - request.time_step = 1 - 1 = 0
        assert summary[0]["waiting_time"] == 0


class TestEnvironmentReset:
    """测试环境重置"""

    def test_reset(self):
        """测试环境重置"""
        env = Environment(make_config(beds=10, departments=[], occupancy_rate=0.5))
        agent = Agent(agent_id="agent-001", department="内科")
        env.register_agent(agent)
        request = Request(
            request_id="req-001",
            agent_id="agent-001",
            time_step=1,
            requested_beds=2
        )
        env.receive_request(request)
        env.allocate_beds()
        env.advance_time()
        env.advance_time()

        env.reset()

        assert env.current_time_step == 0
        assert len(env.pending_requests) == 0
        assert len(env.fulfilled_requests) == 0
        assert len(env.rejected_requests) == 0
        assert env.total_allocations == 0
        assert env.total_rejections == 0
        # 床位应该全部释放
        assert env.bed_pool.get_available_count() == 10


class TestEdgeCases:
    """边界情况测试"""

    def test_allocate_beds_unknown_agent(self):
        """测试分配床位-未知Agent"""
        env = Environment(make_config())
        # 不注册Agent，直接创建请求
        request = Request(
            request_id="req-001",
            agent_id="agent-001",  # 未注册
            time_step=1,
            requested_beds=2
        )
        # receive_request returns False for unknown agent
        result_receive = env.receive_request(request)

        # Request was NOT added to pending_requests
        assert result_receive is False
        assert len(env.pending_requests) == 0

        # allocate_beds returns early since no pending requests
        result = env.allocate_beds()
        assert result["allocated"] == 0
        assert result["rejected"] == 0

    def test_release_beds_no_beds_to_release(self):
        """测试释放床位-无床位可释放"""
        env = Environment(make_config())

        released = env.release_beds_by_request("不存在的请求")

        assert released == 0

    def test_release_agent_beds_no_such_agent(self):
        """测试释放Agent床位-无此Agent"""
        env = Environment(make_config())

        released = env.release_agent_beds("不存在的agent")

        assert released == 0

    def test_allocation_history(self):
        """测试分配历史记录"""
        env = Environment(make_config())
        agent = Agent(agent_id="agent-001", department="内科")
        env.register_agent(agent)
        request1 = Request(
            request_id="req-001",
            agent_id="agent-001",
            time_step=1,
            requested_beds=2
        )
        request2 = Request(
            request_id="req-002",
            agent_id="agent-001",
            time_step=2,
            requested_beds=2
        )
        env.receive_request(request1)
        env.allocate_beds()  # First allocation at time_step 0
        env.advance_time()
        env.receive_request(request2)
        env.allocate_beds()  # Second allocation at time_step 1

        assert len(env.allocation_history) == 2
        assert env.allocation_history[0]["time_step"] == 0
        assert env.allocation_history[1]["time_step"] == 1

    def test_empty_department_status(self):
        """测试空科室状态"""
        env = Environment(make_config(beds=10, departments=[], occupancy_rate=0.0))

        status = env.get_department_status()

        # 无科室定义时，所有床位都是公共床位（department=None）
        # 公共床位被索引为 "_公共_"
        assert "_公共_" in status
        assert status["_公共_"]["total"] == 10
        assert status["_公共_"]["available"] == 10
        assert status["_公共_"]["occupied"] == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])