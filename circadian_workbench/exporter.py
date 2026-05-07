"""Markdown and JSON exporters for ProtocolOutput."""

from __future__ import annotations

import json


def to_json(protocol_output):
    return json.dumps(protocol_output.to_dict(), indent=2, ensure_ascii=False)


def to_markdown(protocol_output):
    lines = []
    use_case_name = {
        "analyze_week": "分析本周作息",
        "pre_shift": "倒班前相位调整",
        "pre_trip": "跨时区出行计划",
        "pre_dst": "夏令时渐进切换",
    }.get(protocol_output.use_case, protocol_output.use_case)
    lines.append(f"# 个人昼夜节律相位协议")
    lines.append("")
    lines.append(f"**使用场景:** {use_case_name}")
    lines.append("")
    pe = protocol_output.phase_estimate
    lines.append("## 当前相位估算")
    lines.append(f"- DLMO(暗光褪黑素起始): 约 {_h_str(pe.dlmo_hours_since_midnight)} (置信度: {pe.confidence},标准误 ±{pe.standard_error_hours} 小时)")
    lines.append("")
    lines.append("## 相位偏差")
    lines.append(f"- 方向: {protocol_output.misalignment_direction}")
    lines.append(f"- 幅度: {protocol_output.misalignment_magnitude_hours} 小时")
    lines.append("")
    lines.append("## 多日光照协议")
    lines.append("")
    lines.append("| 日期 | 亮光时段 | 避光时段 | 依据 | 置信度 |")
    lines.append("|---|---|---|---|---|")
    for day in protocol_output.days:
        bright = "; ".join(f"{a}-{b}" for (a, b) in day.bright_blocks)
        avoid = "; ".join(f"{a}-{b}" for (a, b) in day.avoid_blocks)
        rationale = day.rationale.replace("|", "\\|")
        lines.append(f"| {day.date} | {bright} | {avoid} | {rationale} | {day.confidence} |")
    lines.append("")
    if protocol_output.warnings:
        lines.append("## 警告")
        for w in protocol_output.warnings:
            lines.append(f"- {w}")
        lines.append("")
    if not protocol_output.integration_stable:
        lines.append("> 注意:振荡器积分检测到不稳定,本协议仅作粗略参考。")
        lines.append("")
    lines.append("## 文献引用")
    for c in protocol_output.citations:
        lines.append(f"- {c}")
    lines.append("")
    lines.append("---")
    lines.append("本协议依据公开发表的昼夜节律研究计算得出,仅作参考,不构成医疗建议。如有临床问题请咨询睡眠专科医生。")
    return "\n".join(lines)


def _h_str(h):
    h_int = int(h) % 24
    m_int = int((h - int(h)) * 60)
    if m_int >= 60:
        h_int = (h_int + 1) % 24
        m_int -= 60
    return f"{h_int:02d}:{m_int:02d}"
