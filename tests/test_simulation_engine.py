"""
simulation_engine.py 单元测试
测试仿真引擎
"""

import pytest
import sys
import os
import time
import threading

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from simulation_engine import SimulationEngine
from environment import Environment, SimulationError
from models import Agent, Request, BedPool, BedStatus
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
            "agents": {
                "strategy_distribution": {
                    "aggressive": 0.3,
                    "conservative": 0.4,
                    "fairness": 0.3,
                },
                "priority_base": 50,
                "priority_range": 50,
            },
            "simulation": {
                "total_steps": 10,
                "discharge_rate": 0.05,
                "random_seed": 42,
            },
            "requests": {
                "arrival_rate": 0.2,
                "urgency_distribution": [0.3, 0.4, 0.2, 0.1],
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


def make_config(config_dict=None):
    """创建测试用配置"""
    return MockConfig(config_dict)


class TestSimulationEngineInit:
    """测试仿真引擎初始化"""

    def test_simulation_engine_creation(self):
        """测试仿真引擎创建"""
        config = make_config()
        engine = SimulationEngine(config)

        assert engine.config == config
        assert engine.current_step == 0
        assert engine.is_running is False
        assert engine.is_paused is False
        assert engine.should_stop is False
        assert engine.request_id_counter == 0
        assert len(engine.event_history) == 0

    def test_simulation_engine_initializes_agents(self):
        """测试仿真引擎初始化Agent"""
        config = make_config()
        engine = SimulationEngine(config)

        agents = engine.environment.get_all_agents()
        assert len(agents) == 2  # 内科、外科

    def test_simulation_engine_environment_created(self):
        """测试仿真引擎创建环境"""
        config = make_config()
        engine = SimulationEngine(config)

        assert isinstance(engine.environment, Environment)
        assert engine.environment.bed_pool is not None

    def test_simulation_engine_repr(self):
        """测试仿真引擎字符串表示"""
        config = make_config()
        engine = SimulationEngine(config)

        repr_str = repr(engine)
        assert "step=0" in repr_str
        assert "running=False" in repr_str
        assert "agents=2" in repr_str


class TestSingleStepExecution:
    """测试单步执行"""

    def test_single_step(self):
        """测试单步执行"""
        config = make_config({
            "beds": {
                "total_beds": 10,
                "departments": ["内科"],
                "initial_occupancy_rate": 0.0,
            },
            "agents": {
                "strategy_distribution": {"aggressive": 1.0},
                "priority_base": 80,
                "priority_range": 20,
            },
            "simulation": {
                "total_steps": 10,
                "discharge_rate": 0.0,  # 禁用出院，简化测试
                "random_seed": 42,
            },
            "requests": {
                "arrival_rate": 1.0,  # 100% 请求率
                "urgency_distribution": [1.0, 0.0, 0.0, 0.0],
            },
        })
        engine = SimulationEngine(config)
        engine.is_running = True  # 手动设置运行状态

        result = engine.step()

        assert result is not None
        assert "step" in result
        assert "timestamp" in result
        assert "events" in result
        assert "statistics" in result

    def test_step_increments_time(self):
        """测试步执行推进时间"""
        config = make_config({
            "beds": {
                "total_beds": 10,
                "departments": ["内科"],
                "initial_occupancy_rate": 0.0,
            },
            "agents": {
                "strategy_distribution": {"aggressive": 1.0},
                "priority_base": 50,
                "priority_range": 50,
            },
            "simulation": {
                "total_steps": 100,
                "discharge_rate": 0.0,
                "random_seed": 42,
            },
            "requests": {
                "arrival_rate": 0.0,  # 无请求
                "urgency_distribution": [0.3, 0.4, 0.2, 0.1],
            },
        })
        engine = SimulationEngine(config)

        initial_step = engine.current_step
        engine.is_running = True
        engine.step()

        assert engine.current_step == initial_step + 1

    def test_step_generates_requests(self):
        """测试步执行生成请求"""
        config = make_config({
            "beds": {
                "total_beds": 10,
                "departments": ["内科"],
                "initial_occupancy_rate": 0.0,
            },
            "agents": {
                "strategy_distribution": {"aggressive": 1.0},
                "priority_base": 80,
                "priority_range": 20,
            },
            "simulation": {
                "total_steps": 100,
                "discharge_rate": 0.0,
                "random_seed": 42,
            },
            "requests": {
                "arrival_rate": 1.0,  # 100% 请求率
                "urgency_distribution": [1.0, 0.0, 0.0, 0.0],
            },
        })
        engine = SimulationEngine(config)
        engine.is_running = True

        result = engine.step()

        # 由于随机种子，可能有请求
        assert "new_requests" in result

    def test_multiple_steps(self):
        """测试多步执行"""
        config = make_config({
            "beds": {
                "total_beds": 10,
                "departments": ["内科"],
                "initial_occupancy_rate": 0.0,
            },
            "agents": {
                "strategy_distribution": {"aggressive": 1.0},
                "priority_base": 50,
                "priority_range": 50,
            },
            "simulation": {
                "total_steps": 100,
                "discharge_rate": 0.0,
                "random_seed": 42,
            },
            "requests": {
                "arrival_rate": 0.0,
                "urgency_distribution": [0.3, 0.4, 0.2, 0.1],
            },
        })
        engine = SimulationEngine(config)

        engine.run(max_steps=5)

        assert engine.current_step >= 4
        assert len(engine.event_history) >= 4


class TestFullSimulationRun:
    """测试完整仿真运行"""

    def test_run_with_max_steps(self):
        """测试运行指定步数"""
        config = make_config({
            "beds": {
                "total_beds": 10,
                "departments": ["内科", "外科"],
                "initial_occupancy_rate": 0.0,
            },
            "agents": {
                "strategy_distribution": {
                    "aggressive": 0.5,
                    "conservative": 0.5,
                },
                "priority_base": 50,
                "priority_range": 50,
            },
            "simulation": {
                "total_steps": 20,
                "discharge_rate": 0.1,
                "random_seed": 42,
            },
            "requests": {
                "arrival_rate": 0.3,
                "urgency_distribution": [0.3, 0.4, 0.2, 0.1],
            },
        })
        engine = SimulationEngine(config)

        result = engine.run(max_steps=10)

        assert engine.current_step >= 9
        assert "statistics" in result
        assert "final_state" in result
        assert "config" in result

    def test_run_stops_at_max_steps(self):
        """测试运行在最大步数停止"""
        config = make_config({
            "beds": {
                "total_beds": 10,
                "departments": ["内科"],
                "initial_occupancy_rate": 0.0,
            },
            "agents": {
                "strategy_distribution": {"aggressive": 1.0},
                "priority_base": 50,
                "priority_range": 50,
            },
            "simulation": {
                "total_steps": 5,
                "discharge_rate": 0.0,
                "random_seed": 42,
            },
            "requests": {
                "arrival_rate": 0.0,
                "urgency_distribution": [0.3, 0.4, 0.2, 0.1],
            },
        })
        engine = SimulationEngine(config)

        engine.run(max_steps=5)

        assert engine.current_step == 5
        assert engine.is_running is False

    def test_run_with_progress_callback(self):
        """测试带进度回调的运行"""
        config = make_config({
            "beds": {
                "total_beds": 10,
                "departments": ["内科"],
                "initial_occupancy_rate": 0.0,
            },
            "agents": {
                "strategy_distribution": {"aggressive": 1.0},
                "priority_base": 50,
                "priority_range": 50,
            },
            "simulation": {
                "total_steps": 5,
                "discharge_rate": 0.0,
                "random_seed": 42,
            },
            "requests": {
                "arrival_rate": 0.0,
                "urgency_distribution": [0.3, 0.4, 0.2, 0.1],
            },
        })
        engine = SimulationEngine(config)

        progress_calls = []

        def progress_callback(current, total):
            progress_calls.append((current, total))

        engine.run(max_steps=5, progress_callback=progress_callback)

        assert len(progress_calls) >= 4

    def test_get_simulation_result(self):
        """测试获取仿真结果"""
        config = make_config({
            "beds": {
                "total_beds": 10,
                "departments": ["内科", "外科"],
                "initial_occupancy_rate": 0.0,
            },
            "agents": {
                "strategy_distribution": {"aggressive": 1.0},
                "priority_base": 50,
                "priority_range": 50,
            },
            "simulation": {
                "total_steps": 10,
                "discharge_rate": 0.0,
                "random_seed": 42,
            },
            "requests": {
                "arrival_rate": 0.0,
                "urgency_distribution": [0.3, 0.4, 0.2, 0.1],
            },
        })
        engine = SimulationEngine(config)

        engine.run(max_steps=3)
        result = engine.get_simulation_result()

        assert "statistics" in result
        assert "final_state" in result
        assert "department_statistics" in result
        assert "config" in result
        assert "overall_satisfaction" in result
        assert "event_history_count" in result

    def test_get_state(self):
        """测试获取仿真状态"""
        config = make_config()
        engine = SimulationEngine(config)

        state = engine.get_state()

        assert "current_step" in state
        assert "is_running" in state
        assert "is_paused" in state
        assert "should_stop" in state
        assert "environment" in state


class TestPauseResume:
    """测试暂停/恢复功能"""

    def test_pause(self):
        """测试暂停仿真"""
        config = make_config({
            "beds": {
                "total_beds": 10,
                "departments": ["内科"],
                "initial_occupancy_rate": 0.0,
            },
            "agents": {
                "strategy_distribution": {"aggressive": 1.0},
                "priority_base": 50,
                "priority_range": 50,
            },
            "simulation": {
                "total_steps": 100,
                "discharge_rate": 0.0,
                "random_seed": 42,
            },
            "requests": {
                "arrival_rate": 0.0,
                "urgency_distribution": [0.3, 0.4, 0.2, 0.1],
            },
        })
        engine = SimulationEngine(config)
        engine.is_running = True

        engine.pause()

        assert engine.is_paused is True

    def test_resume(self):
        """测试恢复仿真"""
        config = make_config({
            "beds": {
                "total_beds": 10,
                "departments": ["内科"],
                "initial_occupancy_rate": 0.0,
            },
            "agents": {
                "strategy_distribution": {"aggressive": 1.0},
                "priority_base": 50,
                "priority_range": 50,
            },
            "simulation": {
                "total_steps": 100,
                "discharge_rate": 0.0,
                "random_seed": 42,
            },
            "requests": {
                "arrival_rate": 0.0,
                "urgency_distribution": [0.3, 0.4, 0.2, 0.1],
            },
        })
        engine = SimulationEngine(config)
        engine.is_running = True
        engine.is_paused = True

        engine.resume()

        assert engine.is_paused is False

    def test_pause_resume_sequence(self):
        """测试暂停恢复序列"""
        config = make_config({
            "beds": {
                "total_beds": 10,
                "departments": ["内科"],
                "initial_occupancy_rate": 0.0,
            },
            "agents": {
                "strategy_distribution": {"aggressive": 1.0},
                "priority_base": 50,
                "priority_range": 50,
            },
            "simulation": {
                "total_steps": 100,
                "discharge_rate": 0.0,
                "random_seed": 42,
            },
            "requests": {
                "arrival_rate": 0.0,
                "urgency_distribution": [0.3, 0.4, 0.2, 0.1],
            },
        })
        engine = SimulationEngine(config)

        # 手动启动仿真并执行几步
        engine.is_running = True
        engine.step()
        initial_step = engine.current_step

        # 暂停
        engine.pause()
        assert engine.is_paused is True

        # 恢复后继续运行
        engine.resume()
        assert engine.is_paused is False

        # 再运行几步
        engine.step()
        assert engine.current_step > initial_step

    def test_stop(self):
        """测试停止仿真"""
        config = make_config({
            "beds": {
                "total_beds": 10,
                "departments": ["内科"],
                "initial_occupancy_rate": 0.0,
            },
            "agents": {
                "strategy_distribution": {"aggressive": 1.0},
                "priority_base": 50,
                "priority_range": 50,
            },
            "simulation": {
                "total_steps": 100,
                "discharge_rate": 0.0,
                "random_seed": 42,
            },
            "requests": {
                "arrival_rate": 0.0,
                "urgency_distribution": [0.3, 0.4, 0.2, 0.1],
            },
        })
        engine = SimulationEngine(config)
        engine.is_running = True

        engine.stop()

        assert engine.should_stop is True


class TestCallbacks:
    """测试回调函数"""

    def test_register_callback(self):
        """测试注册回调"""
        config = make_config()
        engine = SimulationEngine(config)

        callback_called = {"count": 0}

        def my_callback(*args, **kwargs):
            callback_called["count"] += 1

        engine.register_callback("on_step_end", my_callback)
        engine.is_running = True
        engine.step()

        assert callback_called["count"] > 0

    def test_multiple_callbacks(self):
        """测试多个回调"""
        config = make_config()
        engine = SimulationEngine(config)

        counts = {"step_start": 0, "step_end": 0}

        def step_start_callback(*args, **kwargs):
            counts["step_start"] += 1

        def step_end_callback(*args, **kwargs):
            counts["step_end"] += 1

        engine.register_callback("on_step_start", step_start_callback)
        engine.register_callback("on_step_end", step_end_callback)
        engine.is_running = True
        engine.step()

        assert counts["step_start"] > 0
        assert counts["step_end"] > 0


class TestReset:
    """测试重置功能"""

    def test_reset(self):
        """测试重置仿真引擎"""
        config = make_config()
        engine = SimulationEngine(config)

        engine.run(max_steps=5)
        assert engine.current_step > 0
        assert len(engine.event_history) > 0

        engine.reset()

        assert engine.current_step == 0
        assert engine.is_running is False
        assert engine.is_paused is False
        assert engine.should_stop is False
        assert len(engine.event_history) == 0
        assert engine.request_id_counter == 0


class TestEdgeCases:
    """边界情况测试"""

    def test_run_with_zero_max_steps(self):
        """测试零步运行"""
        config = make_config()
        engine = SimulationEngine(config)

        result = engine.run(max_steps=0)

        assert engine.current_step == 0
        assert "statistics" in result

    def test_generate_request_id(self):
        """测试请求ID生成"""
        config = make_config()
        engine = SimulationEngine(config)

        id1 = engine._generate_request_id()
        id2 = engine._generate_request_id()

        assert id1 != id2
        assert "REQ-" in id1
        assert "REQ-" in id2

    def test_select_strategy_by_distribution(self):
        """测试策略分布选择"""
        config = make_config({
            "beds": {
                "total_beds": 10,
                "departments": ["内科"],
                "initial_occupancy_rate": 0.0,
            },
            "agents": {
                "strategy_distribution": {
                    "aggressive": 0.0,
                    "conservative": 1.0,
                    "fairness": 0.0,
                },
                "priority_base": 50,
                "priority_range": 50,
            },
            "simulation": {
                "total_steps": 10,
                "discharge_rate": 0.0,
                "random_seed": 42,
            },
            "requests": {
                "arrival_rate": 0.0,
                "urgency_distribution": [0.3, 0.4, 0.2, 0.1],
            },
        })
        engine = SimulationEngine(config)

        strategy = engine._select_strategy_by_distribution({"aggressive": 0.0, "conservative": 1.0, "fairness": 0.0})

        assert strategy == "conservative"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])