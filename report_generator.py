"""
报告生成器模块
生成文本、HTML、冲突时间线、科室汇总等报告
"""

from typing import Dict, List, Optional, Any
from datetime import datetime
import os


class ReportGenerator:
    """
    报告生成器

    根据仿真结果生成多种格式的报告：
    - 文本报告（CLI友好）
    - HTML报告（可视化）
    - 冲突时间线
    - 科室汇总

    Attributes:
        statistics: 统计收集器
        conflict_detector: 冲突检测器
        config: 配置字典
        output_dir: 输出目录
    """

    def __init__(self, statistics: Any, conflict_detector: Any,
                 config: Optional[Dict] = None, output_dir: str = "output"):
        """
        初始化报告生成器

        Args:
            statistics: 统计收集器对象
            conflict_detector: 冲突检测器对象
            config: 配置字典
            output_dir: 输出目录路径
        """
        self.statistics = statistics
        self.conflict_detector = conflict_detector
        self.config = config or {}
        self.output_dir = output_dir

        # 确保输出目录存在
        os.makedirs(output_dir, exist_ok=True)

    def generate_text_report(self, include_details: bool = True) -> str:
        """
        生成CLI友好的文本格式报告

        Args:
            include_details: 是否包含详细科室信息

        Returns:
            str: 文本格式报告
        """
        lines = []
        lines.append("=" * 70)
        lines.append("住院床位多智能体博弈仿真报告")
        lines.append("=" * 70)
        lines.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("")

        # 全局统计摘要
        summary = self.statistics.get_summary()
        global_stats = summary.get("global", {})

        lines.append("【全局统计】")
        lines.append("-" * 40)
        lines.append(f"  总时间步数:        {global_stats.get('total_time_steps', 0)}")
        lines.append(f"  总请求数:          {global_stats.get('total_requests', 0)}")
        lines.append(f"  已满足请求数:      {global_stats.get('fulfilled_requests', 0)}")
        lines.append(f"  部分满足请求数:    {global_stats.get('partial_requests', 0)}")
        lines.append(f"  被拒绝请求数:      {global_stats.get('rejected_requests', 0)}")
        lines.append(f"  请求满足率:        {global_stats.get('request_satisfaction_rate', 0):.1%}")
        lines.append(f"  总床位请求数:      {global_stats.get('total_beds_requested', 0)}")
        lines.append(f"  总床位分配数:      {global_stats.get('total_beds_allocated', 0)}")
        lines.append(f"  床位利用率:        {global_stats.get('bed_utilization', 0):.1%}")
        lines.append(f"  平均利用率:        {global_stats.get('average_utilization', 0):.1%}")
        lines.append(f"  峰值利用率:        {global_stats.get('peak_utilization', 0):.1%}")
        lines.append(f"  平均等待时间:      {global_stats.get('average_waiting_time', 0):.2f} 步")
        lines.append(f"  总冲突数:          {global_stats.get('total_conflicts', 0)}")
        lines.append(f"  冲突率:           {global_stats.get('conflict_rate', 0):.1%}")
        lines.append(f"  公平性指数:        {self.statistics.get_fairness_index():.2f}")
        lines.append("")

        # 冲突统计
        conflict_types = summary.get("conflict_types", {})
        if conflict_types:
            lines.append("【冲突类型统计】")
            lines.append("-" * 40)
            for ctype, count in conflict_types.items():
                lines.append(f"  {ctype}: {count}")
            lines.append("")

        # 科室汇总
        if include_details:
            dept_summary = summary.get("departments", {})
            if dept_summary:
                lines.append("【科室汇总】")
                lines.append("-" * 40)
                lines.append(f"{'科室':<15} {'总请求':>8} {'满足':>8} {'拒绝':>8} "
                           f"{'满足率':>10} {'平均等待':>10} {'冲突数':>8}")
                lines.append("-" * 70)
                for dept, stats in sorted(dept_summary.items()):
                    lines.append(
                        f"{dept:<15} "
                        f"{stats.get('total_requests', 0):>8} "
                        f"{stats.get('fulfilled_requests', 0):>8} "
                        f"{stats.get('rejected_requests', 0):>8} "
                        f"{stats.get('satisfaction_rate', 0):>10.1%} "
                        f"{stats.get('average_waiting_time', 0):>10.2f} "
                        f"{stats.get('conflict_count', 0):>8}"
                    )
                lines.append("")

        # 冲突报告
        conflict_report = self.conflict_detector.generate_conflict_report()
        if conflict_report.get("total_conflicts", 0) > 0:
            lines.append("【冲突详情】")
            lines.append("-" * 40)
            lines.append(f"  总冲突数: {conflict_report['total_conflicts']}")

            recommendations = conflict_report.get("recommendations", [])
            if recommendations:
                lines.append("  建议:")
                for rec in recommendations:
                    lines.append(f"    - {rec}")
            lines.append("")

        # 严重度分布
        severity_dist = conflict_report.get("severity_distribution", {})
        if any(severity_dist.values()):
            lines.append("【冲突严重度分布】")
            lines.append("-" * 40)
            for sev, count in severity_dist.items():
                if count > 0:
                    lines.append(f"  {sev}: {count}")
            lines.append("")

        lines.append("=" * 70)
        lines.append("报告结束")
        lines.append("=" * 70)

        return "\n".join(lines)

    def generate_html_report(self, title: str = "住院床位仿真报告") -> str:
        """
        生成可视化HTML报告（支持交互）

        Args:
            title: 报告标题

        Returns:
            str: HTML报告内容
        """
        summary = self.statistics.get_summary()
        global_stats = summary.get("global", {})
        conflict_report = self.conflict_detector.generate_conflict_report()
        dept_summary = summary.get("departments", {})
        fairness = self.statistics.get_fairness_index()
        total_steps = global_stats.get('total_time_steps', 100)

        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: "Microsoft YaHei", "PingFang SC", sans-serif; background: #f5f7fa; color: #333; }}
        .container {{ max-width: 1200px; margin: 0 auto; padding: 20px; }}
        .header {{ background: linear-gradient(135deg, #1a73e8, #0d47a1); color: white; padding: 30px; border-radius: 10px; margin-bottom: 20px; }}
        .header h1 {{ font-size: 28px; margin-bottom: 10px; }}
        .header .subtitle {{ opacity: 0.9; font-size: 14px; }}
        .card {{ background: white; border-radius: 10px; padding: 20px; margin-bottom: 20px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); }}
        .card h2 {{ color: #1a73e8; font-size: 18px; margin-bottom: 15px; border-left: 4px solid #1a73e8; padding-left: 10px; cursor: pointer; display: flex; justify-content: space-between; align-items: center; }}
        .card h2::after {{ content: "▼"; font-size: 12px; transition: transform 0.3s; }}
        .card h2.collapsed::after {{ transform: rotate(-90deg); }}
        .card h2:hover {{ color: #0d47a1; }}
        .card-content {{ overflow: hidden; transition: max-height 0.3s, opacity 0.3s; max-height: 5000px; opacity: 1; }}
        .card-content.collapsed {{ max-height: 0; opacity: 0; }}
        .stats-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; }}
        .stat-box {{ background: #f8f9fa; padding: 15px; border-radius: 8px; text-align: center; position: relative; }}
        .stat-box .value {{ font-size: 28px; font-weight: bold; color: #1a73e8; }}
        .stat-box .label {{ font-size: 12px; color: #666; margin-top: 5px; }}
        .stat-box .tooltip {{ display: none; position: absolute; bottom: 100%; left: 50%; transform: translateX(-50%); background: #333; color: white; padding: 8px 12px; border-radius: 6px; font-size: 12px; white-space: nowrap; z-index: 100; }}
        .stat-box:hover .tooltip {{ display: block; }}
        .stat-box.success .value {{ color: #34a853; }}
        .stat-box.warning .value {{ color: #fbbc04; }}
        .stat-box.danger .value {{ color: #ea4335; }}
        table {{ width: 100%; border-collapse: collapse; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #eee; }}
        th {{ background: #f8f9fa; font-weight: 600; color: #555; }}
        tr:hover {{ background: #f8f9fa; }}
        .progress-bar {{ height: 8px; background: #e0e0e0; border-radius: 4px; overflow: hidden; }}
        .progress-bar-fill {{ height: 100%; border-radius: 4px; transition: width 0.3s; }}
        .badge {{ display: inline-block; padding: 2px 8px; border-radius: 10px; font-size: 11px; }}
        .badge-critical {{ background: #ea4335; color: white; }}
        .badge-high {{ background: #fbbc04; color: #333; }}
        .badge-medium {{ background: #ff9800; color: white; }}
        .badge-low {{ background: #34a853; color: white; }}
        .two-col {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }}
        @media (max-width: 768px) {{ .two-col {{ grid-template-columns: 1fr; }} }}
        .footer {{ text-align: center; padding: 20px; color: #888; font-size: 12px; }}

        /* 交互功能样式 */
        .filter-bar {{ display: flex; gap: 15px; margin-bottom: 15px; flex-wrap: wrap; align-items: center; }}
        .filter-bar label {{ font-weight: 600; color: #555; }}
        .filter-bar select, .filter-bar input {{ padding: 8px 12px; border: 1px solid #ddd; border-radius: 6px; font-size: 14px; }}
        .filter-bar select {{ cursor: pointer; }}
        .filter-bar input[type="range"] {{ width: 150px; cursor: pointer; }}
        .filter-bar .range-val {{ font-weight: bold; color: #1a73e8; min-width: 40px; display: inline-block; text-align: center; }}
        .dept-filter {{ display: flex; gap: 8px; flex-wrap: wrap; }}
        .dept-filter .dept-btn {{ padding: 6px 12px; border: 1px solid #ddd; border-radius: 20px; background: #f8f9fa; cursor: pointer; font-size: 13px; transition: all 0.2s; }}
        .dept-filter .dept-btn:hover {{ background: #e8f0fe; border-color: #1a73e8; }}
        .dept-filter .dept-btn.active {{ background: #1a73e8; color: white; border-color: #1a73e8; }}
        .table-container {{ overflow-x: auto; }}
        tbody tr.dept-hidden {{ display: none; }}
        tbody tr.dept-highlighted {{ background: #e8f0fe; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>{title}</h1>
            <div class="subtitle">生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</div>
        </div>

        <div class="card">
            <h2 onclick="toggleSection(this)">全局统计</h2>
            <div class="card-content">
                <div class="filter-bar">
                    <label>时间范围:</label>
                    <input type="range" id="timeRange" min="0" max="{total_steps}" value="{total_steps}" oninput="updateTimeRange(this.value)">
                    <span class="range-val" id="timeRangeVal">{total_steps}</span>
                    <span>步</span>
                </div>
                <div class="stats-grid">
                    <div class="stat-box">
                        <div class="value">{global_stats.get('total_time_steps', 0)}</div>
                        <div class="label">总时间步数</div>
                        <div class="tooltip">仿真运行的总步数</div>
                    </div>
                    <div class="stat-box success">
                        <div class="value">{global_stats.get('request_satisfaction_rate', 0):.1%}</div>
                        <div class="label">请求满足率</div>
                        <div class="tooltip">已满足请求占总请求的比例</div>
                    </div>
                    <div class="stat-box">
                        <div class="value">{global_stats.get('bed_utilization', 0):.1%}</div>
                        <div class="label">床位利用率</div>
                        <div class="tooltip">当前占用床位占总床位的比例</div>
                    </div>
                    <div class="stat-box warning">
                        <div class="value">{global_stats.get('total_conflicts', 0)}</div>
                        <div class="label">总冲突数</div>
                        <div class="tooltip">床位争夺和优先级冲突的总次数</div>
                    </div>
                    <div class="stat-box">
                        <div class="value">{global_stats.get('average_waiting_time', 0):.1f}</div>
                        <div class="label">平均等待时间</div>
                        <div class="tooltip">请求从提交到满足的平均等待步数</div>
                    </div>
                    <div class="stat-box success">
                        <div class="value">{fairness:.2f}</div>
                        <div class="label">公平性指数</div>
                        <div class="tooltip">衡量床位分配的公平程度（0-1，越高越公平）</div>
                    </div>
                </div>
            </div>
        </div>

        <div class="two-col">
            <div class="card">
                <h2 onclick="toggleSection(this)">请求统计</h2>
                <div class="card-content">
                    <table>
                        <tr><td>总请求数</td><td><strong>{global_stats.get('total_requests', 0)}</strong></td></tr>
                        <tr><td>已满足</td><td><strong style="color:#34a853">{global_stats.get('fulfilled_requests', 0)}</strong></td></tr>
                        <tr><td>部分满足</td><td><strong style="color:#fbbc04">{global_stats.get('partial_requests', 0)}</strong></td></tr>
                        <tr><td>被拒绝</td><td><strong style="color:#ea4335">{global_stats.get('rejected_requests', 0)}</strong></td></tr>
                        <tr><td>床位请求数</td><td>{global_stats.get('total_beds_requested', 0)}</td></tr>
                        <tr><td>床位分配数</td><td>{global_stats.get('total_beds_allocated', 0)}</td></tr>
                    </table>
                </div>
            </div>

            <div class="card">
                <h2 onclick="toggleSection(this)">冲突统计</h2>
                <div class="card-content">
                    <table>
"""
        conflict_types = summary.get("conflict_types", {})
        if conflict_types:
            for ctype, count in conflict_types.items():
                html += f"                        <tr><td>{ctype}</td><td><strong>{count}</strong></td></tr>\n"
        else:
            html += "                        <tr><td colspan='2'>无冲突</td></tr>\n"

        html += """                    </table>
                </div>
            </div>
        </div>

        <div class="card">
            <h2 onclick="toggleSection(this)">科室汇总</h2>
            <div class="card-content">
                <div class="filter-bar">
                    <label>筛选科室:</label>
                    <div class="dept-filter" id="deptFilter">
"""

        # 生成科室筛选按钮
        for dept in sorted(dept_summary.keys()):
            html += "                        <span class=\"dept-btn active\" data-dept=\"" + dept + "\" onclick=\"toggleDept(this, &apos;" + dept + "&apos;)\">" + dept + "</span>\n"

        html += """                    </div>
                </div>
                <div class="table-container">
                    <table id="deptTable">
                        <thead>
                            <tr>
                                <th>科室</th>
                                <th>总请求</th>
                                <th>满足</th>
                                <th>拒绝</th>
                                <th>满足率</th>
                                <th>平均等待</th>
                                <th>冲突数</th>
                            </tr>
                        </thead>
                        <tbody>
"""

        for dept, stats in sorted(dept_summary.items()):
            satisfaction = stats.get('satisfaction_rate', 0)
            color = "#34a853" if satisfaction >= 0.7 else "#fbbc04" if satisfaction >= 0.4 else "#ea4335"
            html += f"""                            <tr data-dept="{dept}">
                                <td>{dept}</td>
                                <td>{stats.get('total_requests', 0)}</td>
                                <td>{stats.get('fulfilled_requests', 0)}</td>
                                <td>{stats.get('rejected_requests', 0)}</td>
                                <td>
                                    <div style="display:flex;align-items:center;gap:8px;">
                                        <div class="progress-bar" style="flex:1;"><div class="progress-bar-fill" style="width:{satisfaction*100}%;background:{color};"></div></div>
                                        <span>{satisfaction:.1%}</span>
                                    </div>
                                </td>
                                <td>{stats.get('average_waiting_time', 0):.1f}</td>
                                <td>{stats.get('conflict_count', 0)}</td>
                            </tr>
"""

        html += """                        </tbody>
                    </table>
                </div>
            </div>
        </div>
"""

        # 冲突详情
        if conflict_report.get("total_conflicts", 0) > 0:
            recommendations = conflict_report.get("recommendations", [])
            if recommendations:
                html += """        <div class="card">
            <h2 onclick="toggleSection(this)">优化建议</h2>
            <div class="card-content">
                <ul style="padding-left: 20px; line-height: 2;">
"""
                for rec in recommendations:
                    html += f"                    <li>{rec}</li>\n"
                html += """                </ul>
            </div>
        </div>
"""

        html += f"""        <div class="footer">
            住院床位多智能体博弈仿真与冲突预警系统 | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        </div>
    </div>

    <script>
        // 折叠面板切换
        function toggleSection(header) {{
            header.classList.toggle('collapsed');
            const content = header.nextElementSibling;
            content.classList.toggle('collapsed');
        }}

        // 科室筛选切换
        function toggleDept(btn, dept) {{
            btn.classList.toggle('active');
            const rows = document.querySelectorAll('#deptTable tbody tr[data-dept="' + dept + '"]');
            rows.forEach(row => {{
                row.classList.toggle('dept-hidden');
            }});
        }}

        // 时间范围滑块（示意，实际数据绑定需后端配合）
        function updateTimeRange(value) {{
            document.getElementById('timeRangeVal').textContent = value;
        }}

        // 显示所有科室
        function showAllDepts() {{
            document.querySelectorAll('.dept-btn').forEach(btn => btn.classList.add('active'));
            document.querySelectorAll('#deptTable tbody tr').forEach(row => row.classList.remove('dept-hidden'));
        }}

        // 隐藏所有科室
        function hideAllDepts() {{
            document.querySelectorAll('.dept-btn').forEach(btn => btn.classList.remove('active'));
            document.querySelectorAll('#deptTable tbody tr').forEach(row => row.classList.add('dept-hidden'));
        }}
    </script>
</body>
</html>
"""
        return html

    def generate_conflict_timeline(self) -> str:
        """
        生成冲突时间线文本格式

        Returns:
            str: 冲突时间线文本
        """
        lines = []
        lines.append("=" * 70)
        lines.append("冲突时间线")
        lines.append("=" * 70)
        lines.append("")

        timeline = self.statistics.get_conflict_timeline()

        if not timeline:
            lines.append("无冲突记录")
            lines.append("")
            lines.append("=" * 70)
            return "\n".join(lines)

        for entry in timeline:
            time_step = entry.get("time_step", 0)
            conflicts = entry.get("conflicts", [])

            lines.append(f"【时间步 {time_step}】")
            lines.append("-" * 40)

            if not conflicts:
                lines.append("  无冲突")
            else:
                for conflict in conflicts:
                    conflict_id = conflict.get("conflict_id", "")
                    ctype = conflict.get("type", "")
                    severity = conflict.get("severity", 1)
                    description = conflict.get("description", "")
                    involved_agents = conflict.get("involved_agents", [])

                    severity_label = {1: "信息", 2: "低", 3: "中", 4: "高", 5: "严重"}.get(severity, "未知")

                    lines.append(f"  [{conflict_id}] {ctype}")
                    lines.append(f"    严重度: {severity_label}({severity})")
                    if involved_agents:
                        lines.append(f"    涉及科室: {', '.join(involved_agents)}")
                    if description:
                        lines.append(f"    说明: {description}")
            lines.append("")

        lines.append("=" * 70)
        return "\n".join(lines)

    def generate_department_summary(self) -> str:
        """
        生成科室汇总文本格式

        Returns:
            str: 科室汇总文本
        """
        lines = []
        lines.append("=" * 70)
        lines.append("科室汇总报告")
        lines.append("=" * 70)
        lines.append("")

        dept_summary = self.statistics.get_department_summary()

        if not dept_summary:
            lines.append("无科室数据")
            lines.append("")
            lines.append("=" * 70)
            return "\n".join(lines)

        for dept, stats in sorted(dept_summary.items()):
            lines.append(f"【{dept}】")
            lines.append("-" * 40)
            lines.append(f"  总请求数:        {stats.get('total_requests', 0)}")
            lines.append(f"  已满足请求数:    {stats.get('fulfilled_requests', 0)}")
            lines.append(f"  被拒绝请求数:    {stats.get('rejected_requests', 0)}")
            lines.append(f"  请求满足率:      {stats.get('satisfaction_rate', 0):.1%}")
            lines.append(f"  总床位请求数:    {stats.get('total_beds_requested', 0)}")
            lines.append(f"  总床位分配数:    {stats.get('total_beds_allocated', 0)}")
            lines.append(f"  床位利用率:      {stats.get('utilization', 0):.1%}")
            lines.append(f"  平均等待时间:    {stats.get('average_waiting_time', 0):.2f} 步")
            lines.append(f"  最大等待时间:    {stats.get('max_waiting_time', 0)} 步")
            lines.append(f"  冲突数:         {stats.get('conflict_count', 0)}")
            lines.append("")

        # 添加公平性比较
        lines.append("【科室公平性对比】")
        lines.append("-" * 40)
        fairness = self.statistics.get_fairness_index()
        lines.append(f"  公平性指数: {fairness:.2f}")
        if fairness >= 0.8:
            lines.append("  评价: 分配较为公平")
        elif fairness >= 0.5:
            lines.append("  评价: 存在一定不公平")
        else:
            lines.append("  评价: 分配存在明显不公平")
        lines.append("")

        lines.append("=" * 70)
        return "\n".join(lines)

    def save_text_report(self, filename: str = "report.txt",
                         include_details: bool = True) -> str:
        """
        保存文本报告到文件

        Args:
            filename: 文件名
            include_details: 是否包含详细科室信息

        Returns:
            str: 保存的文件路径
        """
        report = self.generate_text_report(include_details)
        filepath = os.path.join(self.output_dir, filename)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(report)
        return filepath

    def save_html_report(self, filename: str = "report.html",
                         title: str = "住院床位仿真报告") -> str:
        """
        保存HTML报告到文件

        Args:
            filename: 文件名
            title: 报告标题

        Returns:
            str: 保存的文件路径
        """
        report = self.generate_html_report(title)
        filepath = os.path.join(self.output_dir, filename)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(report)
        return filepath

    def save_conflict_timeline(self, filename: str = "conflict_timeline.txt") -> str:
        """
        保存冲突时间线到文件

        Args:
            filename: 文件名

        Returns:
            str: 保存的文件路径
        """
        timeline = self.generate_conflict_timeline()
        filepath = os.path.join(self.output_dir, filename)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(timeline)
        return filepath

    def save_department_summary(self, filename: str = "department_summary.txt") -> str:
        """
        保存科室汇总到文件

        Args:
            filename: 文件名

        Returns:
            str: 保存的文件路径
        """
        summary = self.generate_department_summary()
        filepath = os.path.join(self.output_dir, filename)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(summary)
        return filepath

    def save_all_reports(self) -> Dict[str, str]:
        """
        保存所有报告

        Returns:
            Dict[str, str]: 文件路径字典
        """
        paths = {}
        paths["text"] = self.save_text_report()
        paths["html"] = self.save_html_report()
        paths["timeline"] = self.save_conflict_timeline()
        paths["department"] = self.save_department_summary()
        return paths

    def __repr__(self) -> str:
        return f"ReportGenerator(output_dir='{self.output_dir}')"
