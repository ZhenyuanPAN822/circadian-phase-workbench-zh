"""Server-side SVG renderer for 7-day timeline."""

from __future__ import annotations


GRID_HEIGHT_PER_DAY = 40
GRID_WIDTH = 720
LEFT_PADDING = 120
TOP_PADDING = 30
HOUR_WIDTH = (GRID_WIDTH - LEFT_PADDING - 20) / 24


def render_timeline(protocol_output):
    """Return SVG string for the multi-day timeline."""
    days = protocol_output.days
    n = len(days)
    total_height = TOP_PADDING + n * GRID_HEIGHT_PER_DAY + 60
    parts = []
    parts.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{GRID_WIDTH}" height="{total_height}" viewBox="0 0 {GRID_WIDTH} {total_height}">')
    parts.append('<style>'
                 '.bright { fill: #f5d142; opacity: 0.85; } '
                 '.avoid { fill: #555; opacity: 0.6; } '
                 '.day-label { font: 12px sans-serif; fill: #222; } '
                 '.hour-label { font: 10px sans-serif; fill: #666; } '
                 '.grid-line { stroke: #ccc; stroke-width: 1; } '
                 '.title { font: bold 14px sans-serif; fill: #111; } '
                 '.legend { font: 11px sans-serif; fill: #333; }'
                 '</style>')
    parts.append(f'<text x="{LEFT_PADDING}" y="20" class="title">7-day light protocol</text>')
    # hour ticks
    for h in range(0, 25, 3):
        x = LEFT_PADDING + h * HOUR_WIDTH
        parts.append(f'<text x="{x}" y="{TOP_PADDING - 5}" class="hour-label" text-anchor="middle">{h:02d}:00</text>')
        parts.append(f'<line x1="{x}" y1="{TOP_PADDING}" x2="{x}" y2="{TOP_PADDING + n * GRID_HEIGHT_PER_DAY}" class="grid-line" />')
    # day rows
    for i, day in enumerate(days):
        y_top = TOP_PADDING + i * GRID_HEIGHT_PER_DAY
        parts.append(f'<text x="{LEFT_PADDING - 8}" y="{y_top + GRID_HEIGHT_PER_DAY * 0.55}" class="day-label" text-anchor="end">{day.date}</text>')
        for (start, end) in day.bright_blocks:
            x_start = LEFT_PADDING + _hh_to_decimal(start) * HOUR_WIDTH
            x_end = LEFT_PADDING + _hh_to_decimal(end) * HOUR_WIDTH
            if x_end > x_start:
                parts.append(f'<rect x="{x_start:.1f}" y="{y_top + 4}" width="{x_end - x_start:.1f}" height="{GRID_HEIGHT_PER_DAY - 8}" class="bright" />')
        for (start, end) in day.avoid_blocks:
            x_start = LEFT_PADDING + _hh_to_decimal(start) * HOUR_WIDTH
            x_end = LEFT_PADDING + _hh_to_decimal(end) * HOUR_WIDTH
            if x_end > x_start:
                parts.append(f'<rect x="{x_start:.1f}" y="{y_top + 4}" width="{x_end - x_start:.1f}" height="{GRID_HEIGHT_PER_DAY - 8}" class="avoid" />')
    # legend
    legend_y = TOP_PADDING + n * GRID_HEIGHT_PER_DAY + 25
    parts.append(f'<rect x="{LEFT_PADDING}" y="{legend_y}" width="20" height="14" class="bright" />')
    parts.append(f'<text x="{LEFT_PADDING + 25}" y="{legend_y + 11}" class="legend">Bright light</text>')
    parts.append(f'<rect x="{LEFT_PADDING + 130}" y="{legend_y}" width="20" height="14" class="avoid" />')
    parts.append(f'<text x="{LEFT_PADDING + 155}" y="{legend_y + 11}" class="legend">Avoid light</text>')
    parts.append('</svg>')
    return ''.join(parts)


def _hh_to_decimal(s):
    return int(s[:2]) + int(s[3:]) / 60.0
