"""
可视化模块
生成仿真结果的可视化图表（时间线图、科室对比图、热力图）
"""

import os
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
import matplotlib
matplotlib.use('Agg')  # 非交互式后端
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib.colors import LinearSegmentedColormap
import numpy as np

# 尝试设置中文字体
try:
    plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'WenQuanYi Micro Hei', 'Arial Unicode MS', 'DejaVu Sans']
    plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题
except Exception:
    pass

# 尝试找到可用的中文字体
def _get_chinese_font():
    """获取可用的中文字体"""
    font_paths = [
        'C:/Windows/Fonts/msyh.ttc',  # 微软雅黑
        'C:/Windows/Fonts/simhei.ttf',  # 黑体
        'C:/Windows/Fonts/simsun.ttc',  # 宋体
        '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc',
        '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',
    ]
    for path in font_paths:
        if os.path.exists(path):
            try:
                return fm.FontProperties(fname=path)
            except Exception:
                pass
    return None

CHINESE_FONT = _get_chinese_font()


@dataclass
class PlotConfig:
    """图表配置"""
    title_size: int = 14
    label_size: int = 12
    tick_size: int = 10
    figure_size: Tuple[int, int] = (12, 6)
    dpi: int = 100
    color_scheme: str = "hospital"  # 医院场景配色


# 医院场景配色方案
HOSPITAL_COLORS = {
    "primary": "#2E7D32",      # 深绿色 - 主要色
    "secondary": "#1565C0",    # 蓝色 - 次要色
    "warning": "#F57C00",       # 橙色 - 警告
    "danger": "#C62828",        # 红色 - 危险/冲突
    "success": "#43A047",      # 浅绿色 - 成功
    "info": "#0288D1",         # 浅蓝色 - 信息
    "neutral": "#757575",      # 灰色 - 中性
    "background": "#FAFAFA",   # 浅灰背景
}


class Visualizer:
    """
    仿真结果可视化器

    生成冲突时间线、科室利用率柱状图、床位热力图、等待队列趋势图等

    Attributes:
        output_dir: 图表输出目录
        config: 图表配置
    """

    def __init__(self, output_dir: str = "output"):
        """
        初始化可视化器

        Args:
            output_dir: 图表输出目录
        """
        self.output_dir = output_dir
        self.config = PlotConfig()

        # 创建输出目录
        os.makedirs(output_dir, exist_ok=True)

        # 预设配色方案
        self.colors = HOSPITAL_COLORS.copy()

    def _ensure_font(self, ax: plt.Axes) -> None:
        """确保图表支持中文显示"""
        if CHINESE_FONT:
            for label in ax.get_xticklabels() + ax.get_yticklabels():
                label.set_fontproperties(CHINESE_FONT)
            if ax.get_title():
                ax.set_title(ax.get_title(), fontproperties=CHINESE_FONT)
            if ax.get_xlabel():
                ax.set_xlabel(ax.get_xlabel(), fontproperties=CHINESE_FONT)
            if ax.get_ylabel():
                ax.set_ylabel(ax.get_ylabel(), fontproperties=CHINESE_FONT)
            # 处理图例
            if ax.get_legend():
                for text in ax.get_legend().get_texts():
                    text.set_fontproperties(CHINESE_FONT)

    def _save_figure(self, fig: plt.Figure, filename: str,
                     formats: List[str] = None) -> List[str]:
        """
        保存图表

        Args:
            fig: 图表对象
            filename: 文件名（不含扩展名）
            formats: 格式列表，默认保存 PNG 和 SVG

        Returns:
            List[str]: 保存的文件路径列表
        """
        if formats is None:
            formats = ["png", "svg"]

        saved_paths = []
        for fmt in formats:
            filepath = os.path.join(self.output_dir, f"{filename}.{fmt}")
            fig.savefig(filepath, dpi=self.config.dpi, bbox_inches='tight',
                       facecolor='white', edgecolor='none')
            saved_paths.append(filepath)

        plt.close(fig)
        return saved_paths

    def plot_conflict_timeline(self, conflict_timeline: List[Dict[str, Any]],
                               total_time_steps: int,
                               title: str = "冲突时间线",
                               filename: str = "conflict_timeline") -> List[str]:
        """
        绘制冲突时间线图

        Args:
            conflict_timeline: 冲突时间线数据
            total_time_steps: 总时间步数
            title: 图表标题
            filename: 保存文件名

        Returns:
            List[str]: 保存的文件路径列表
        """
        # 构建时间步到冲突数量的映射
        conflict_counts = [0] * total_time_steps
        conflict_severity = [0] * total_time_steps

        for entry in conflict_timeline:
            time_step = entry.get("time_step", 0)
            if 0 <= time_step < total_time_steps:
                conflict_counts[time_step] = len(entry.get("conflicts", []))

                # 计算该时间步的最高严重度
                for conflict in entry.get("conflicts", []):
                    severity = conflict.get("severity", 1)
                    if severity > conflict_severity[time_step]:
                        conflict_severity[time_step] = severity

        # 创建图表
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=self.config.figure_size,
                                        gridspec_kw={'height_ratios': [2, 1]})

        time_steps = range(total_time_steps)

        # 上图：冲突次数柱状图
        bars = ax1.bar(time_steps, conflict_counts, color=self.colors["danger"],
                       alpha=0.7, edgecolor=self.colors["danger"])
        ax1.set_ylabel('冲突次数', fontsize=self.config.label_size)
        ax1.set_title(title, fontsize=self.config.title_size, fontweight='bold')
        ax1.grid(axis='y', alpha=0.3)
        ax1.set_xlim(-0.5, total_time_steps - 0.5)

        # 标注高冲突时间步
        max_count = max(conflict_counts) if conflict_counts else 0
        if max_count > 0:
            threshold = max_count * 0.7
            for i, count in enumerate(conflict_counts):
                if count >= threshold:
                    ax1.annotate(f'{count}', xy=(i, count),
                               xytext=(0, 5), textcoords='offset points',
                               ha='center', fontsize=8,
                               color=self.colors["danger"])

        # 下图：冲突严重度折线
        ax2.fill_between(time_steps, conflict_severity,
                        color=self.colors["warning"], alpha=0.5)
        ax2.plot(time_steps, conflict_severity,
                color=self.colors["warning"], linewidth=2)
        ax2.set_xlabel('时间步', fontsize=self.config.label_size)
        ax2.set_ylabel('最高严重度', fontsize=self.config.label_size)
        ax2.set_ylim(0, 6)
        ax2.grid(alpha=0.3)
        ax2.set_xlim(-0.5, total_time_steps - 0.5)

        plt.tight_layout()
        self._ensure_font(ax1)
        self._ensure_font(ax2)

        return self._save_figure(fig, filename)

    def plot_department_utilization(self, department_stats: Dict[str, Dict[str, Any]],
                                    title: str = "各科室床位利用率",
                                    filename: str = "department_utilization") -> List[str]:
        """
        绘制科室床位利用率对比柱状图

        Args:
            department_stats: 科室统计数据
            title: 图表标题
            filename: 保存文件名

        Returns:
            List[str]: 保存的文件路径列表
        """
        if not department_stats:
            # 创建空图表
            fig, ax = plt.subplots(figsize=self.config.figure_size)
            ax.text(0.5, 0.5, "无科室数据", ha='center', va='center',
                   fontsize=self.config.title_size)
            ax.axis('off')
            return self._save_figure(fig, filename)

        # 提取数据
        departments = list(department_stats.keys())
        utilization_rates = []
        satisfaction_rates = []

        for dept in departments:
            stats = department_stats[dept]
            # 利用率 = 分配床位 / 请求床位
            requested = stats.get("total_beds_requested", 0)
            allocated = stats.get("total_beds_allocated", 0)
            util = allocated / requested if requested > 0 else 0.0
            utilization_rates.append(util * 100)  # 转换为百分比

            # 满足率
            total = stats.get("total_requests", 0)
            fulfilled = stats.get("fulfilled_requests", 0)
            sat = fulfilled / total if total > 0 else 0.0
            satisfaction_rates.append(sat * 100)

        # 创建图表
        fig, ax = plt.subplots(figsize=self.config.figure_size)

        x = np.arange(len(departments))
        width = 0.35

        bars1 = ax.bar(x - width/2, utilization_rates, width,
                       label='床位利用率', color=self.colors["primary"], alpha=0.8)
        bars2 = ax.bar(x + width/2, satisfaction_rates, width,
                       label='请求满足率', color=self.colors["secondary"], alpha=0.8)

        ax.set_xlabel('科室', fontsize=self.config.label_size)
        ax.set_ylabel('百分比 (%)', fontsize=self.config.label_size)
        ax.set_title(title, fontsize=self.config.title_size, fontweight='bold')
        ax.set_xticks(x)
        ax.set_xticklabels(departments, rotation=45, ha='right')
        ax.legend(loc='upper right')
        ax.set_ylim(0, 110)
        ax.grid(axis='y', alpha=0.3)

        # 添加数值标签
        def add_labels(bars):
            for bar in bars:
                height = bar.get_height()
                ax.annotate(f'{height:.1f}%',
                           xy=(bar.get_x() + bar.get_width() / 2, height),
                           xytext=(0, 3), textcoords='offset points',
                           ha='center', va='bottom', fontsize=8)

        add_labels(bars1)
        add_labels(bars2)

        plt.tight_layout()
        self._ensure_font(ax)

        return self._save_figure(fig, filename)

    def plot_bed_heatmap(self, bed_history: List[Dict[int, str]],
                         departments: List[str],
                         total_beds: int,
                         title: str = "床位热力图",
                         filename: str = "bed_heatmap") -> List[str]:
        """
        绘制床位使用热力图

        Args:
            bed_history: 床位使用历史，每元素为 {bed_id: status} 字典
            departments: 科室列表
            total_beds: 总床位数
            title: 图表标题
            filename: 保存文件名

        Returns:
            List[str]: 保存的文件路径列表
        """
        if not bed_history:
            # 创建空图表
            fig, ax = plt.subplots(figsize=self.config.figure_size)
            ax.text(0.5, 0.5, "无床位数据", ha='center', va='center',
                   fontsize=self.config.title_size)
            ax.axis('off')
            return self._save_figure(fig, filename)

        time_steps = len(bed_history)

        # 创建床位状态矩阵
        # 状态编码: 0=可用, 1=占用, 2=预留, 3=维护, 4=封锁
        status_map = {
            "available": 0,
            "occupied": 1,
            "reserved": 2,
            "maintenance": 3,
            "blocked": 4
        }

        # 简化处理：按时间步统计各类状态床位数
        status_over_time = {
            "available": [],
            "occupied": [],
            "reserved": [],
            "maintenance": [],
            "blocked": []
        }

        for snapshot in bed_history:
            for status in status_over_time.keys():
                count = sum(1 for s in snapshot.values() if s == status)
                status_over_time[status].append(count)

        # 创建堆叠面积图代替热力图
        fig, ax = plt.subplots(figsize=self.config.figure_size)

        time_points = range(time_steps)

        # 定义颜色
        status_colors = {
            "available": self.colors["success"],
            "occupied": self.colors["primary"],
            "reserved": self.colors["warning"],
            "maintenance": self.colors["neutral"],
            "blocked": self.colors["danger"]
        }

        # 绘制堆叠面积图
        bottom = np.zeros(time_steps)
        for status, counts in status_over_time.items():
            if any(c > 0 for c in counts):
                ax.fill_between(time_points, bottom,
                              bottom + np.array(counts),
                              label=status, color=status_colors[status],
                              alpha=0.7)
                bottom += np.array(counts)

        ax.set_xlabel('时间步', fontsize=self.config.label_size)
        ax.set_ylabel('床位数', fontsize=self.config.label_size)
        ax.set_title(title, fontsize=self.config.title_size, fontweight='bold')
        ax.legend(loc='upper right', labels=['可用', '占用', '预留', '维护', '封锁'])
        ax.grid(alpha=0.3)
        ax.set_xlim(0, time_steps - 1)
        ax.set_ylim(0, max(bottom) + 1 if max(bottom) > 0 else total_beds)

        plt.tight_layout()
        self._ensure_font(ax)

        return self._save_figure(fig, filename)

    def plot_waiting_queue(self, waiting_history: List[Dict[str, Any]],
                           departments: List[str],
                           title: str = "等待队列趋势",
                           filename: str = "waiting_queue") -> List[str]:
        """
        绘制等待队列趋势图

        Args:
            waiting_history: 等待队列历史
            departments: 科室列表
            title: 图表标题
            filename: 保存文件名

        Returns:
            List[str]: 保存的文件路径列表
        """
        if not waiting_history:
            # 创建空图表
            fig, ax = plt.subplots(figsize=self.config.figure_size)
            ax.text(0.5, 0.5, "无等待数据", ha='center', va='center',
                   fontsize=self.config.title_size)
            ax.axis('off')
            return self._save_figure(fig, filename)

        time_steps = len(waiting_history)

        # 创建科室等待人数矩阵
        dept_waiting = {dept: [] for dept in departments}
        total_waiting = []

        for snapshot in waiting_history:
            total = 0
            for dept in departments:
                # 从快照中获取该科室的等待人数
                count = snapshot.get(dept, 0)
                dept_waiting[dept].append(count)
                total += count
            total_waiting.append(total)

        # 创建图表
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=self.config.figure_size,
                                        gridspec_kw={'height_ratios': [2, 1]})

        time_points = range(time_steps)

        # 上图：各科室等待人数
        colors = plt.cm.Set2(np.linspace(0, 1, len(departments)))
        for i, dept in enumerate(departments):
            if any(c > 0 for c in dept_waiting[dept]):
                ax1.plot(time_points, dept_waiting[dept],
                        label=dept, linewidth=2, color=colors[i])

        ax1.set_ylabel('等待人数', fontsize=self.config.label_size)
        ax1.set_title(title, fontsize=self.config.title_size, fontweight='bold')
        ax1.legend(loc='upper right', ncol=2)
        ax1.grid(alpha=0.3)
        ax1.set_xlim(0, time_steps - 1)

        # 下图：总等待人数
        ax2.fill_between(time_points, total_waiting,
                        color=self.colors["warning"], alpha=0.5)
        ax2.plot(time_points, total_waiting,
                color=self.colors["warning"], linewidth=2, label='总等待人数')
        ax2.set_xlabel('时间步', fontsize=self.config.label_size)
        ax2.set_ylabel('总等待', fontsize=self.config.label_size)
        ax2.legend(loc='upper right')
        ax2.grid(alpha=0.3)
        ax2.set_xlim(0, time_steps - 1)

        plt.tight_layout()
        self._ensure_font(ax1)
        self._ensure_font(ax2)

        return self._save_figure(fig, filename)

    def plot_conflict_type_distribution(self, conflict_counts: Dict[str, int],
                                        title: str = "冲突类型分布",
                                        filename: str = "conflict_distribution") -> List[str]:
        """
        绘制冲突类型分布饼图

        Args:
            conflict_counts: 冲突类型计数
            title: 图表标题
            filename: 保存文件名

        Returns:
            List[str]: 保存的文件路径列表
        """
        if not conflict_counts or sum(conflict_counts.values()) == 0:
            fig, ax = plt.subplots(figsize=self.config.figure_size)
            ax.text(0.5, 0.5, "无冲突数据", ha='center', va='center',
                   fontsize=self.config.title_size)
            ax.axis('off')
            return self._save_figure(fig, filename)

        # 映射中文标签
        conflict_labels = {
            "priority_conflict": "优先级冲突",
            "double_booking": "重床",
            "fairness_violation": "公平性违规",
            "deadlock": "死锁",
            "resource_starvation": "资源饥饿"
        }

        labels = [conflict_labels.get(k, k) for k in conflict_counts.keys()]
        sizes = list(conflict_counts.values())

        # 创建饼图
        fig, ax = plt.subplots(figsize=(8, 8))

        colors = [
            self.colors["danger"],
            self.colors["warning"],
            self.colors["secondary"],
            self.colors["primary"],
            self.colors["neutral"]
        ]

        wedges, texts, autotexts = ax.pie(
            sizes, labels=labels, autopct='%1.1f%%',
            colors=colors[:len(sizes)], startangle=90,
            textprops={'fontsize': self.config.label_size}
        )

        # 设置中文
        for text in texts:
            text.set_fontproperties(CHINESE_FONT)

        ax.set_title(title, fontsize=self.config.title_size, fontweight='bold',
                    pad=20)

        plt.tight_layout()
        self._ensure_font(ax)

        return self._save_figure(fig, filename)

    def plot_time_step_summary(self, time_step_stats: Dict[int, Dict[str, Any]],
                               title: str = "时间步统计汇总",
                               filename: str = "timestep_summary") -> List[str]:
        """
        绘制时间步统计汇总图

        Args:
            time_step_stats: 时间步统计数据
            title: 图表标题
            filename: 保存文件名

        Returns:
            List[str]: 保存的文件路径列表
        """
        if not time_step_stats:
            fig, ax = plt.subplots(figsize=self.config.figure_size)
            ax.text(0.5, 0.5, "无时间步数据", ha='center', va='center',
                   fontsize=self.config.title_size)
            ax.axis('off')
            return self._save_figure(fig, filename)

        time_steps = sorted(time_step_stats.keys())
        allocations = [time_step_stats[ts].get("allocations", 0) for ts in time_steps]
        rejections = [time_step_stats[ts].get("rejections", 0) for ts in time_steps]
        conflicts = [time_step_stats[ts].get("conflicts", 0) for ts in time_steps]
        utilization = [time_step_stats[ts].get("utilization_rate", 0.0) * 100
                      for ts in time_steps]

        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=self.config.figure_size,
                                        gridspec_kw={'height_ratios': [1, 1]})

        # 上图：分配/拒绝/冲突次数
        x = range(len(time_steps))
        ax1.bar(x, allocations, label='分配', color=self.colors["success"],
               alpha=0.8, width=0.8)
        ax1.bar(x, [-r for r in rejections], label='拒绝', color=self.colors["danger"],
               alpha=0.8, width=0.8)
        ax1.plot(x, conflicts, label='冲突', color=self.colors["warning"],
                 linewidth=2, marker='o', markersize=4)

        ax1.set_ylabel('次数', fontsize=self.config.label_size)
        ax1.set_title(title, fontsize=self.config.title_size, fontweight='bold')
        ax1.legend(loc='upper right')
        ax1.grid(alpha=0.3)
        ax1.set_xticks(list(x))
        ax1.set_xticklabels(time_steps)

        # 下图：床位利用率
        ax2.fill_between(x, utilization, color=self.colors["primary"], alpha=0.5)
        ax2.plot(x, utilization, color=self.colors["primary"], linewidth=2)
        ax2.set_xlabel('时间步', fontsize=self.config.label_size)
        ax2.set_ylabel('利用率 (%)', fontsize=self.config.label_size)
        ax2.set_ylim(0, 110)
        ax2.grid(alpha=0.3)
        ax2.set_xticks(list(x))
        ax2.set_xticklabels(time_steps)

        plt.tight_layout()
        self._ensure_font(ax1)
        self._ensure_font(ax2)

        return self._save_figure(fig, filename)

    def generate_all_charts(self, statistics,
                           output_dir: str = None) -> Dict[str, List[str]]:
        """
        根据统计对象生成所有图表

        Args:
            statistics: StatisticsCollector 对象
            output_dir: 输出目录（覆盖默认目录）

        Returns:
            Dict[str, List[str]]: 图表文件路径字典
        """
        if output_dir:
            self.output_dir = output_dir
            os.makedirs(output_dir, exist_ok=True)

        results = {}

        # 获取统计数据
        summary = statistics.get_summary()
        conflict_timeline = statistics.get_conflict_timeline()
        department_stats = summary.get("departments", {})
        time_step_stats = statistics.time_step_stats
        total_time_steps = statistics.total_time_steps

        # 生成各类图表
        if conflict_timeline:
            try:
                paths = self.plot_conflict_timeline(
                    conflict_timeline, total_time_steps,
                    title="冲突时间线",
                    filename="conflict_timeline"
                )
                results["conflict_timeline"] = paths
            except Exception as e:
                results["conflict_timeline"] = [f"Error: {str(e)}"]

        if department_stats:
            try:
                paths = self.plot_department_utilization(
                    department_stats,
                    title="各科室床位利用率",
                    filename="department_utilization"
                )
                results["department_utilization"] = paths
            except Exception as e:
                results["department_utilization"] = [f"Error: {str(e)}"]

        if time_step_stats:
            try:
                paths = self.plot_time_step_summary(
                    time_step_stats,
                    title="时间步统计汇总",
                    filename="timestep_summary"
                )
                results["timestep_summary"] = paths
            except Exception as e:
                results["timestep_summary"] = [f"Error: {str(e)}"]

        # 冲突类型分布
        conflict_types = summary.get("conflict_types", {})
        if conflict_types:
            try:
                paths = self.plot_conflict_type_distribution(
                    conflict_types,
                    title="冲突类型分布",
                    filename="conflict_distribution"
                )
                results["conflict_distribution"] = paths
            except Exception as e:
                results["conflict_distribution"] = [f"Error: {str(e)}"]

        return results

    def __repr__(self) -> str:
        return f"Visualizer(output_dir='{self.output_dir}')"
