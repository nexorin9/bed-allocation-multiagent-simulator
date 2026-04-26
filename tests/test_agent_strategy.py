"""
agent_strategy.py 单元测试
测试策略引擎（AggressiveStrategy / ConservativeStrategy / FairnessStrategy）
"""

import pytest
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent_strategy import (
    Strategy, StrategyType, StrategyFactory, StrategyManager,
    AggressiveStrategy, ConservativeStrategy, FairnessStrategy
)
from models import Agent, Request, BedPool, Bed, BedStatus


class TestAggressiveStrategy:
    """测试 AggressiveStrategy（激进策略）"""

    def test_strategy_creation(self):
        """测试激进策略创建"""
        agent = Agent(agent_id="agent-001", department="内科", priority=0.7, strategy_type="aggressive")
        strategy = AggressiveStrategy(agent)

        assert strategy.strategy_type == StrategyType.AGGRESSIVE.value
        assert strategy.agent == agent
        assert strategy.re_request_delay == 1
        assert strategy.base_urgency_boost == 0.2

    def test_strategy_creation_with_config(self):
        """测试激进策略创建（带配置）"""
        agent = Agent(agent_id="agent-001", department="内科")
        config = {"re_request_delay": 2, "urgency_boost": 0.3}
        strategy = AggressiveStrategy(agent, config)

        assert strategy.re_request_delay == 2
        assert strategy.base_urgency_boost == 0.3

    def test_compute_priority_base(self):
        """测试激进策略优先级计算-基础"""
        agent = Agent(agent_id="agent-001", department="内科", priority=0.5)
        strategy = AggressiveStrategy(agent)

        priority = strategy.compute_priority(time_step=1)

        # 基础优先级 + 激进加成0.1
        assert priority == 0.6

    def test_compute_priority_with_pending_requests(self):
        """测试激进策略优先级计算-有待处理请求"""
        agent = Agent(agent_id="agent-001", department="内科", priority=0.5)
        req = Request(request_id="req-001", agent_id="agent-001", time_step=1, requested_beds=2, urgency=0.8)
        agent.add_to_waiting_queue(req)
        strategy = AggressiveStrategy(agent)

        priority = strategy.compute_priority(time_step=1)

        # 基础0.5 + 紧迫度提升0.8*0.2=0.16 + 激进加成0.1 = 0.76
        assert priority == 0.76

    def test_compute_priority_with_waiting_time(self):
        """测试激进策略优先级计算-有等待时间"""
        agent = Agent(agent_id="agent-001", department="内科", priority=0.5)
        req = Request(request_id="req-001", agent_id="agent-001", time_step=1, requested_beds=2, urgency=0.5)
        agent.add_to_waiting_queue(req)
        strategy = AggressiveStrategy(agent)

        # 等待3个时间步
        priority = strategy.compute_priority(time_step=4)

        # 基础0.5 + 紧迫度提升0.5*0.2=0.1 + 等待加成3*0.05=0.15 + 激进加成0.1 = 0.85
        assert priority == 0.85

    def test_compute_priority_max_cap(self):
        """测试激进策略优先级上限"""
        agent = Agent(agent_id="agent-001", department="内科", priority=0.9)
        req = Request(request_id="req-001", agent_id="agent-001", time_step=1, requested_beds=2, urgency=1.0)
        agent.add_to_waiting_queue(req)
        strategy = AggressiveStrategy(agent)

        priority = strategy.compute_priority(time_step=100)

        # 优先级不应超过1.0
        assert priority == 1.0

    def test_should_request_with_demand_and_beds(self):
        """测试激进策略-有需求有床位"""
        agent = Agent(agent_id="agent-001", department="内科")
        strategy = AggressiveStrategy(agent)

        result = strategy.should_request(time_step=1, current_demand=2, available_beds=5)

        assert result is True
        assert strategy.last_request_step == 1

    def test_should_request_no_demand(self):
        """测试激进策略-无需求"""
        agent = Agent(agent_id="agent-001", department="内科")
        strategy = AggressiveStrategy(agent)

        result = strategy.should_request(time_step=1, current_demand=0, available_beds=5)

        assert result is False

    def test_should_request_repeated_request(self):
        """测试激进策略-重复请求限制"""
        agent = Agent(agent_id="agent-001", department="内科")
        strategy = AggressiveStrategy(agent, config={"re_request_delay": 3})

        result1 = strategy.should_request(time_step=1, current_demand=2, available_beds=5)
        assert result1 is True

        # 3步内再次请求应被拒绝
        result2 = strategy.should_request(time_step=2, current_demand=2, available_beds=5)
        assert result2 is False

        # 超过间隔后可以再次请求
        result3 = strategy.should_request(time_step=5, current_demand=2, available_beds=5)
        assert result3 is True

    def test_should_request_no_beds(self):
        """测试激进策略-无床位仍请求"""
        agent = Agent(agent_id="agent-001", department="内科")
        strategy = AggressiveStrategy(agent)

        # 即使没有床位，也发起请求排队等待
        result = strategy.should_request(time_step=1, current_demand=2, available_beds=0)

        assert result is True

    def test_select_target_beds_prefers_public(self):
        """测试激进策略-优先选择公共床位"""
        agent = Agent(agent_id="agent-001", department="内科")
        pool = BedPool()
        # 添加公共床位
        pool.add_bed(Bed(bed_id="公共-001", department=None, status=BedStatus.AVAILABLE))
        pool.add_bed(Bed(bed_id="公共-002", department=None, status=BedStatus.AVAILABLE))
        # 添加科室床位
        pool.add_bed(Bed(bed_id="内科-001", department="内科", status=BedStatus.AVAILABLE))

        strategy = AggressiveStrategy(agent)
        request = Request(request_id="req-001", agent_id="agent-001", time_step=1, requested_beds=2)

        selected = strategy.select_target_beds(pool, request)

        # 应该优先选择公共床位
        assert "公共-001" in selected
        assert "公共-002" in selected
        assert len(selected) == 2

    def test_select_target_beds_fallback_to_department(self):
        """测试激进策略-公共床位不足时回退到科室"""
        agent = Agent(agent_id="agent-001", department="内科")
        pool = BedPool()
        # 只添加一张公共床位
        pool.add_bed(Bed(bed_id="公共-001", department=None, status=BedStatus.AVAILABLE))
        # 添加科室床位
        pool.add_bed(Bed(bed_id="内科-001", department="内科", status=BedStatus.AVAILABLE))

        strategy = AggressiveStrategy(agent)
        request = Request(request_id="req-001", agent_id="agent-001", time_step=1, requested_beds=2)

        selected = strategy.select_target_beds(pool, request)

        assert "公共-001" in selected
        assert "内科-001" in selected

    def test_record_request_result(self):
        """测试记录请求结果"""
        agent = Agent(agent_id="agent-001", department="内科")
        strategy = AggressiveStrategy(agent)

        strategy.record_request_result(success=False)
        strategy.record_request_result(success=True)
        strategy.record_request_result(success=True)

        assert strategy.request_count == 3
        assert strategy.success_count == 2
        assert strategy.get_success_rate() == 2 / 3

    def test_get_strategy_info(self):
        """测试获取策略信息"""
        agent = Agent(agent_id="agent-001", department="内科")
        strategy = AggressiveStrategy(agent)
        strategy.record_request_result(success=True)

        info = strategy.get_strategy_info()

        assert info["type"] == "aggressive"
        assert info["request_count"] == 1
        assert info["success_count"] == 1


class TestConservativeStrategy:
    """测试 ConservativeStrategy（保守策略）"""

    def test_strategy_creation(self):
        """测试保守策略创建"""
        agent = Agent(agent_id="agent-001", department="外科", priority=0.6, strategy_type="conservative")
        strategy = ConservativeStrategy(agent)

        assert strategy.strategy_type == StrategyType.CONSERVATIVE.value
        assert strategy.agent == agent
        assert strategy.min_wait_steps == 3
        assert strategy.threshold_utilization == 0.7

    def test_strategy_creation_with_config(self):
        """测试保守策略创建（带配置）"""
        agent = Agent(agent_id="agent-001", department="外科")
        config = {"min_wait_steps": 5, "threshold_utilization": 0.8}
        strategy = ConservativeStrategy(agent, config)

        assert strategy.min_wait_steps == 5
        assert strategy.threshold_utilization == 0.8

    def test_compute_priority_base(self):
        """测试保守策略优先级计算-基础"""
        agent = Agent(agent_id="agent-001", department="外科", priority=0.5)
        strategy = ConservativeStrategy(agent)

        priority = strategy.compute_priority(time_step=1)

        # 保守策略压低优先级 0.5 * 0.9 = 0.45
        assert priority == 0.45

    def test_compute_priority_with_long_wait(self):
        """测试保守策略优先级计算-长期等待"""
        agent = Agent(agent_id="agent-001", department="外科", priority=0.5)
        req = Request(request_id="req-001", agent_id="agent-001", time_step=1, requested_beds=2)
        agent.add_to_waiting_queue(req)
        strategy = ConservativeStrategy(agent)

        # 等待超过5步
        priority = strategy.compute_priority(time_step=8)

        # 0.5 + (8-1-5)*0.02 = 0.5 + 0.04 = 0.54
        assert priority == 0.54

    def test_compute_priority_no_waiting(self):
        """测试保守策略优先级计算-无等待"""
        agent = Agent(agent_id="agent-001", department="外科", priority=0.7)
        strategy = ConservativeStrategy(agent)

        priority = strategy.compute_priority(time_step=5)

        # 保守压低 0.7 * 0.9 = 0.63
        assert priority == 0.63

    def test_should_request_with_beds_available(self):
        """测试保守策略-床位充足"""
        agent = Agent(agent_id="agent-001", department="外科")
        strategy = ConservativeStrategy(agent, config={"min_wait_steps": 2})

        result = strategy.should_request(time_step=3, current_demand=2, available_beds=10)

        assert result is True
        assert strategy.last_request_step == 3

    def test_should_request_no_demand(self):
        """测试保守策略-无需求"""
        agent = Agent(agent_id="agent-001", department="外科")
        strategy = ConservativeStrategy(agent)

        result = strategy.should_request(time_step=1, current_demand=0, available_beds=10)

        assert result is False

    def test_should_request_too_soon(self):
        """测试保守策略-请求间隔太短"""
        agent = Agent(agent_id="agent-001", department="外科")
        strategy = ConservativeStrategy(agent, config={"min_wait_steps": 3})

        strategy.should_request(time_step=1, current_demand=2, available_beds=10)
        result = strategy.should_request(time_step=3, current_demand=2, available_beds=10)

        # 间隔3步才能再次请求
        assert result is False

    def test_should_request_low_beds(self):
        """测试保守策略-床位不足时不请求"""
        agent = Agent(agent_id="agent-001", department="外科")
        strategy = ConservativeStrategy(agent)

        # available_beds <= 2 时保守策略不参与
        result = strategy.should_request(time_step=1, current_demand=2, available_beds=2)

        assert result is False

    def test_select_target_beds_prefers_department(self):
        """测试保守策略-优先选择本科室床位"""
        agent = Agent(agent_id="agent-001", department="外科")
        pool = BedPool()
        # 添加公共床位
        pool.add_bed(Bed(bed_id="公共-001", department=None, status=BedStatus.AVAILABLE))
        # 添加科室床位
        pool.add_bed(Bed(bed_id="外科-001", department="外科", status=BedStatus.AVAILABLE))
        pool.add_bed(Bed(bed_id="外科-002", department="外科", status=BedStatus.AVAILABLE))

        strategy = ConservativeStrategy(agent)
        request = Request(request_id="req-001", agent_id="agent-001", time_step=1, requested_beds=2)

        selected = strategy.select_target_beds(pool, request)

        # 应该优先选择科室床位
        assert "外科-001" in selected
        assert "外科-002" in selected

    def test_select_target_beds_fallback_to_public(self):
        """测试保守策略-科室床位不足时回退到公共"""
        agent = Agent(agent_id="agent-001", department="外科")
        pool = BedPool()
        # 只添加一张科室床位
        pool.add_bed(Bed(bed_id="外科-001", department="外科", status=BedStatus.AVAILABLE))
        # 添加公共床位
        pool.add_bed(Bed(bed_id="公共-001", department=None, status=BedStatus.AVAILABLE))

        strategy = ConservativeStrategy(agent)
        request = Request(request_id="req-001", agent_id="agent-001", time_step=1, requested_beds=2)

        selected = strategy.select_target_beds(pool, request)

        assert "外科-001" in selected
        assert "公共-001" in selected


class TestFairnessStrategy:
    """测试 FairnessStrategy（公平策略）"""

    def test_strategy_creation(self):
        """测试公平策略创建"""
        agent = Agent(agent_id="agent-001", department="儿科", priority=0.6, strategy_type="fairness")
        strategy = FairnessStrategy(agent)

        assert strategy.strategy_type == StrategyType.FAIRNESS.value
        assert strategy.agent == agent
        assert strategy.department_quota == 0.3
        assert strategy.round_robin_index == 0

    def test_strategy_creation_with_config(self):
        """测试公平策略创建（带配置）"""
        agent = Agent(agent_id="agent-001", department="儿科")
        config = {"department_quota": 0.5}
        strategy = FairnessStrategy(agent, config)

        assert strategy.department_quota == 0.5

    def test_compute_priority_base(self):
        """测试公平策略优先级计算-基础"""
        agent = Agent(agent_id="agent-001", department="儿科", priority=0.6)
        strategy = FairnessStrategy(agent)

        priority = strategy.compute_priority(time_step=1)

        assert priority == 0.6

    def test_compute_priority_single_agent(self):
        """测试公平策略优先级计算-单个Agent"""
        agent = Agent(agent_id="agent-001", department="儿科", priority=0.6)
        strategy = FairnessStrategy(agent)

        priority = strategy.compute_priority(time_step=1, all_agents=[agent])

        assert priority == 0.6

    def test_should_request_no_demand(self):
        """测试公平策略-无需求"""
        agent = Agent(agent_id="agent-001", department="儿科")
        strategy = FairnessStrategy(agent)

        result = strategy.should_request(time_step=1, current_demand=0, available_beds=5)

        assert result is False

    def test_should_request_interval(self):
        """测试公平策略-轮询间隔"""
        agent = Agent(agent_id="agent-001", department="儿科")
        strategy = FairnessStrategy(agent)

        result1 = strategy.should_request(time_step=1, current_demand=2, available_beds=5)
        assert result1 is True

        # 每3步才能请求一次
        result2 = strategy.should_request(time_step=2, current_demand=2, available_beds=5)
        assert result2 is False

        result3 = strategy.should_request(time_step=5, current_demand=2, available_beds=5)
        assert result3 is True

    def test_should_request_courtesy(self):
        """测试公平策略-礼让更紧迫请求"""
        agent1 = Agent(agent_id="agent-001", department="儿科", priority=0.6)
        agent2 = Agent(agent_id="agent-002", department="内科", priority=0.5)
        # agent2 的请求等待更久
        req2 = Request(request_id="req-002", agent_id="agent-002", time_step=1, requested_beds=2)
        agent2.add_to_waiting_queue(req2)

        strategy1 = FairnessStrategy(agent1)

        # agent1 在 step 4 请求，此时 agent2 已等待 3 步 > 2，应该礼让
        result = strategy1.should_request(time_step=4, current_demand=2, available_beds=5, all_agents=[agent1, agent2])

        assert result is False

    def test_should_request_no_courtesy_needed(self):
        """测试公平策略-无需礼让"""
        agent1 = Agent(agent_id="agent-001", department="儿科", priority=0.6)
        agent2 = Agent(agent_id="agent-002", department="内科", priority=0.5)
        # agent2 的请求是刚提出的
        req2 = Request(request_id="req-002", agent_id="agent-002", time_step=3, requested_beds=2)
        agent2.add_to_waiting_queue(req2)

        strategy1 = FairnessStrategy(agent1)

        # agent1 在 step 4 请求，agent2 只等待 1 步，不需要礼让
        result = strategy1.should_request(time_step=4, current_demand=2, available_beds=5, all_agents=[agent1, agent2])

        assert result is True

    def test_select_target_beds_round_robin(self):
        """测试公平策略-轮询选择床位"""
        agent = Agent(agent_id="agent-001", department="儿科")
        pool = BedPool()
        pool.add_bed(Bed(bed_id="内科-001", department="内科", status=BedStatus.AVAILABLE))
        pool.add_bed(Bed(bed_id="儿科-001", department="儿科", status=BedStatus.AVAILABLE))
        pool.add_bed(Bed(bed_id="外科-001", department="外科", status=BedStatus.AVAILABLE))

        strategy = FairnessStrategy(agent)
        request = Request(request_id="req-001", agent_id="agent-001", time_step=1, requested_beds=2)

        selected = strategy.select_target_beds(pool, request)

        # 轮询从本科室开始
        assert "儿科-001" in selected
        assert len(selected) == 2


class TestStrategyFactory:
    """测试 StrategyFactory（策略工厂）"""

    def test_create_aggressive_strategy(self):
        """测试创建激进策略"""
        agent = Agent(agent_id="agent-001", department="内科", strategy_type="aggressive")

        strategy = StrategyFactory.create_strategy("aggressive", agent)

        assert isinstance(strategy, AggressiveStrategy)
        assert strategy.strategy_type == "aggressive"

    def test_create_conservative_strategy(self):
        """测试创建保守策略"""
        agent = Agent(agent_id="agent-001", department="内科", strategy_type="conservative")

        strategy = StrategyFactory.create_strategy("conservative", agent)

        assert isinstance(strategy, ConservativeStrategy)
        assert strategy.strategy_type == "conservative"

    def test_create_fairness_strategy(self):
        """测试创建公平策略"""
        agent = Agent(agent_id="agent-001", department="内科", strategy_type="fairness")

        strategy = StrategyFactory.create_strategy("fairness", agent)

        assert isinstance(strategy, FairnessStrategy)
        assert strategy.strategy_type == "fairness"

    def test_create_strategy_case_insensitive(self):
        """测试策略创建大小写不敏感"""
        agent = Agent(agent_id="agent-001", department="内科")

        strategy = StrategyFactory.create_strategy("AGGRESSIVE", agent)

        assert isinstance(strategy, AggressiveStrategy)

    def test_create_unknown_strategy_raises(self):
        """测试创建未知策略抛出异常"""
        agent = Agent(agent_id="agent-001", department="内科")

        with pytest.raises(ValueError) as excinfo:
            StrategyFactory.create_strategy("unknown", agent)

        assert "未知策略类型" in str(excinfo.value)

    def test_get_available_strategies(self):
        """测试获取可用策略列表"""
        strategies = StrategyFactory.get_available_strategies()

        assert "aggressive" in strategies
        assert "conservative" in strategies
        assert "fairness" in strategies


class TestStrategyManager:
    """测试 StrategyManager（策略管理器）"""

    def test_manager_creation(self):
        """测试策略管理器创建"""
        manager = StrategyManager()

        assert manager.config == {}
        assert manager.agent_strategies == {}

    def test_register_agent(self):
        """测试注册Agent"""
        manager = StrategyManager()
        agent = Agent(agent_id="agent-001", department="内科", strategy_type="aggressive")

        strategy = manager.register_agent(agent)

        assert isinstance(strategy, AggressiveStrategy)
        assert manager.get_strategy("agent-001") == strategy
        assert "agent-001" in manager.strategy_switch_history

    def test_register_agent_with_explicit_type(self):
        """测试注册Agent时指定策略类型"""
        manager = StrategyManager()
        agent = Agent(agent_id="agent-001", department="内科", strategy_type="aggressive")

        strategy = manager.register_agent(agent, strategy_type="conservative")

        assert isinstance(strategy, ConservativeStrategy)

    def test_get_strategy_not_found(self):
        """测试获取不存在的策略"""
        manager = StrategyManager()

        strategy = manager.get_strategy("nonexistent")

        assert strategy is None

    def test_switch_strategy(self):
        """测试切换策略"""
        manager = StrategyManager()
        agent = Agent(agent_id="agent-001", department="内科", strategy_type="aggressive")
        manager.register_agent(agent)

        result = manager.switch_strategy("agent-001", "conservative", time_step=5)

        assert result is True
        assert isinstance(manager.get_strategy("agent-001"), ConservativeStrategy)
        assert (5, "conservative") in manager.strategy_switch_history["agent-001"]

    def test_switch_strategy_not_found(self):
        """测试切换不存在的Agent策略"""
        manager = StrategyManager()

        result = manager.switch_strategy("nonexistent", "conservative", time_step=5)

        assert result is False

    def test_switch_strategy_invalid_type(self):
        """测试切换到无效策略类型"""
        manager = StrategyManager()
        agent = Agent(agent_id="agent-001", department="内科", strategy_type="aggressive")
        manager.register_agent(agent)

        result = manager.switch_strategy("agent-001", "invalid_type", time_step=5)

        assert result is False

    def test_get_all_strategies(self):
        """测试获取所有策略"""
        manager = StrategyManager()
        agent1 = Agent(agent_id="agent-001", department="内科", strategy_type="aggressive")
        agent2 = Agent(agent_id="agent-002", department="外科", strategy_type="conservative")
        manager.register_agent(agent1)
        manager.register_agent(agent2)

        all_strategies = manager.get_all_strategies()

        assert len(all_strategies) == 2
        assert "agent-001" in all_strategies
        assert "agent-002" in all_strategies

    def test_get_strategy_distribution(self):
        """测试获取策略分布"""
        manager = StrategyManager()
        agent1 = Agent(agent_id="agent-001", department="内科", strategy_type="aggressive")
        agent2 = Agent(agent_id="agent-002", department="外科", strategy_type="aggressive")
        agent3 = Agent(agent_id="agent-003", department="儿科", strategy_type="conservative")
        manager.register_agent(agent1)
        manager.register_agent(agent2)
        manager.register_agent(agent3)

        distribution = manager.get_strategy_distribution()

        assert distribution["aggressive"] == 2
        assert distribution["conservative"] == 1

    def test_auto_adjust_strategies_high_pressure(self):
        """测试自动调整-高压力场景"""
        manager = StrategyManager()
        agent = Agent(agent_id="agent-001", department="内科", strategy_type="fairness")
        manager.register_agent(agent)

        pool = BedPool()
        # 添加床位模拟高压力
        for i in range(10):
            bed = Bed(bed_id=f"内科-{i:03d}", department="内科")
            pool.add_bed(bed)
            bed.allocate(f"patient-{i:03d}")  # 全部占用

        adjustments = manager.auto_adjust_strategies(
            time_step=10,
            all_agents=[agent],
            bed_pool=pool
        )

        # 高压力场景应该切换到激进
        assert "agent-001" in adjustments
        assert adjustments["agent-001"] == "aggressive"

    def test_auto_adjust_strategies_low_pressure(self):
        """测试自动调整-低压力场景"""
        manager = StrategyManager()
        agent = Agent(agent_id="agent-001", department="内科", strategy_type="aggressive")
        manager.register_agent(agent)

        pool = BedPool()
        # 添加床位模拟低压力（30张床，8张被占用）
        # 22可用 > 20，27%利用率 < 0.6，满足低压力条件
        for i in range(30):
            bed = Bed(bed_id=f"内科-{i:03d}", department="内科")
            pool.add_bed(bed)
            if i < 8:
                bed.allocate(f"patient-{i:03d}")

        adjustments = manager.auto_adjust_strategies(
            time_step=10,
            all_agents=[agent],
            bed_pool=pool
        )

        # 低压力场景应该切换到保守
        assert "agent-001" in adjustments
        assert adjustments["agent-001"] == "conservative"


class TestEdgeCases:
    """边界情况测试"""

    def test_aggressive_select_no_available_beds(self):
        """测试激进策略-无可用床位"""
        agent = Agent(agent_id="agent-001", department="内科")
        pool = BedPool()
        # 所有床位都被占用
        pool.add_bed(Bed(bed_id="公共-001", department=None, status=BedStatus.OCCUPIED))

        strategy = AggressiveStrategy(agent)
        request = Request(request_id="req-001", agent_id="agent-001", time_step=1, requested_beds=2)

        selected = strategy.select_target_beds(pool, request)

        assert selected == []

    def test_conservative_select_no_available_beds(self):
        """测试保守策略-无可用床位"""
        agent = Agent(agent_id="agent-001", department="外科")
        pool = BedPool()
        pool.add_bed(Bed(bed_id="外科-001", department="外科", status=BedStatus.OCCUPIED))

        strategy = ConservativeStrategy(agent)
        request = Request(request_id="req-001", agent_id="agent-001", time_step=1, requested_beds=2)

        selected = strategy.select_target_beds(pool, request)

        assert selected == []

    def test_fairness_select_no_available_beds(self):
        """测试公平策略-无可用床位"""
        agent = Agent(agent_id="agent-001", department="儿科")
        pool = BedPool()
        pool.add_bed(Bed(bed_id="儿科-001", department="儿科", status=BedStatus.OCCUPIED))

        strategy = FairnessStrategy(agent)
        request = Request(request_id="req-001", agent_id="agent-001", time_step=1, requested_beds=2)

        selected = strategy.select_target_beds(pool, request)

        assert selected == []

    def test_empty_agent_list_all_strategies(self):
        """测试空Agent列表"""
        manager = StrategyManager()

        distribution = manager.get_strategy_distribution()
        all_strategies = manager.get_all_strategies()

        assert distribution == {}
        assert all_strategies == {}

    def test_zero_success_rate(self):
        """测试零成功率"""
        agent = Agent(agent_id="agent-001", department="内科")
        strategy = AggressiveStrategy(agent)

        assert strategy.get_success_rate() == 0.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])