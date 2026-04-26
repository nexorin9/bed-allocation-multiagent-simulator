"""
异常类定义
定义仿真系统专用异常类
"""


class SimulationError(Exception):
    """仿真运行时异常"""

    def __init__(self, message: str, step: int = None, **kwargs):
        self.step = step
        self.extra = kwargs
        msg = f"仿真错误 (步骤 {step}): {message}" if step else f"仿真错误: {message}"
        super().__init__(msg)


class ConfigurationError(Exception):
    """配置相关异常"""

    def __init__(self, message: str, config_key: str = None, **kwargs):
        self.config_key = config_key
        self.extra = kwargs
        msg = f"配置错误 [{config_key}]: {message}" if config_key else f"配置错误: {message}"
        super().__init__(msg)


class AgentError(Exception):
    """Agent 相关异常"""

    def __init__(self, message: str, agent_id: str = None, **kwargs):
        self.agent_id = agent_id
        self.extra = kwargs
        msg = f"Agent错误 [{agent_id}]: {message}" if agent_id else f"Agent错误: {message}"
        super().__init__(msg)


class BedAllocationError(Exception):
    """床位分配异常"""

    def __init__(self, message: str, bed_id: str = None, department: str = None, **kwargs):
        self.bed_id = bed_id
        self.department = department
        self.extra = kwargs
        parts = []
        if bed_id:
            parts.append(f"床位 {bed_id}")
        if department:
            parts.append(f"科室 {department}")
        prefix = " ".join(parts)
        msg = f"{prefix}: {message}" if parts else message
        super().__init__(msg)


class ConflictError(Exception):
    """冲突检测异常"""

    def __init__(self, message: str, conflict_type: str = None, entities: list = None, **kwargs):
        self.conflict_type = conflict_type
        self.entities = entities or []
        self.extra = kwargs
        msg = f"冲突 [{conflict_type}]: {message}" if conflict_type else f"冲突: {message}"
        super().__init__(msg)
