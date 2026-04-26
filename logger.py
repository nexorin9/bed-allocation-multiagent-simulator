"""
日志模块
统一管理仿真系统的日志输出，支持文件和控制台双输出
"""

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional


class Logger:
    """日志管理器"""

    _instances: dict = {}

    def __init__(
        self,
        name: str,
        log_dir: str = "logs",
        level: int = logging.INFO,
        max_bytes: int = 10 * 1024 * 1024,  # 10MB
        backup_count: int = 5,
        console_output: bool = True,
    ):
        """
        初始化日志器

        Args:
            name: 日志器名称
            log_dir: 日志文件目录
            level: 日志级别
            max_bytes: 单个日志文件最大字节数
            backup_count: 保留的备份文件数量
            console_output: 是否输出到控制台
        """
        self.name = name
        self.log_dir = Path(log_dir)
        self.level = level
        self.max_bytes = max_bytes
        self.backup_count = backup_count
        self.console_output = console_output
        self._logger: Optional[logging.Logger] = None

        # 确保日志目录存在
        self.log_dir.mkdir(parents=True, exist_ok=True)

    @property
    def logger(self) -> logging.Logger:
        """获取或创建 logger 实例"""
        if self._logger is not None:
            return self._logger

        self._logger = logging.getLogger(self.name)
        self._logger.setLevel(self.level)
        self._logger.handlers.clear()

        # 日志格式
        formatter = logging.Formatter(
            fmt="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        # 文件处理器（带轮转）
        log_file = self.log_dir / f"{self.name}.log"
        file_handler = RotatingFileHandler(
            filename=str(log_file),
            maxBytes=self.max_bytes,
            backupCount=self.backup_count,
            encoding="utf-8",
        )
        file_handler.setLevel(self.level)
        file_handler.setFormatter(formatter)
        self._logger.addHandler(file_handler)

        # 控制台处理器
        if self.console_output:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(self.level)
            console_handler.setFormatter(formatter)
            self._logger.addHandler(console_handler)

        return self._logger

    def debug(self, message: str) -> None:
        """记录调试日志"""
        self.logger.debug(message)

    def info(self, message: str) -> None:
        """记录信息日志"""
        self.logger.info(message)

    def warning(self, message: str) -> None:
        """记录警告日志"""
        self.logger.warning(message)

    def error(self, message: str) -> None:
        """记录错误日志"""
        self.logger.error(message)

    def critical(self, message: str) -> None:
        """记录严重错误日志"""
        self.logger.critical(message)

    @classmethod
    def get_logger(
        cls,
        name: str = "bed_simulator",
        log_dir: str = "logs",
        level: int = logging.INFO,
    ) -> "Logger":
        """
        获取日志器实例（单例模式）

        Args:
            name: 日志器名称
            log_dir: 日志目录
            level: 日志级别

        Returns:
            Logger 实例
        """
        if name not in cls._instances:
            cls._instances[name] = cls(name=name, log_dir=log_dir, level=level)
        return cls._instances[name]

    @classmethod
    def set_level(cls, name: str, level: int) -> None:
        """设置日志级别"""
        if name in cls._instances:
            cls._instances[name].logger.setLevel(level)

    @classmethod
    def close_all(cls) -> None:
        """关闭所有日志处理器"""
        for logger_instance in cls._instances.values():
            for handler in logger_instance.logger.handlers:
                handler.close()
                logger_instance.logger.removeHandler(handler)
        cls._instances.clear()


def get_logger(
    name: str = "bed_simulator",
    log_dir: str = "logs",
    level: int = logging.INFO,
) -> Logger:
    """
    便捷函数：获取日志器实例

    Args:
        name: 日志器名称
        log_dir: 日志目录
        level: 日志级别

    Returns:
        Logger 实例
    """
    return Logger.get_logger(name=name, log_dir=log_dir, level=level)
