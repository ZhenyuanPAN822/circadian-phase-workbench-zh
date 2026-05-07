"""Default light plan generator.

Uses simple analytical sunrise/sunset approximation by latitude.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta

from .models import LightBlock


def estimate_sunrise_sunset(latitude_deg, day_of_year):
    P = math.asin(0.39795 * math.cos(0.2163108 + 2 * math.atan(0.9671396 * math.tan(0.00860 * (day_of_year - 186)))))
    lat_rad = math.radians(latitude_deg)
    arg = (math.sin(0.8333 * math.pi / 180) + math.sin(lat_rad) * math.sin(P)) / (math.cos(lat_rad) * math.cos(P))
    arg = max(-1.0, min(1.0, arg))
    hour_angle = math.degrees(math.acos(-arg))
    sunrise = 12 - hour_angle / 15.0
    sunset = 12 + hour_angle / 15.0
    return sunrise, sunset


def build_default_light_plan(start_date, days, latitude_deg=40.0):
    out = []
    base = datetime.strptime(start_date, "%Y-%m-%d")
    for i in range(days):
        d = base + timedelta(days=i)
        date_str = d.strftime("%Y-%m-%d")
        doy = d.timetuple().tm_yday
        sunrise, sunset = estimate_sunrise_sunset(latitude_deg, doy)
        bright_start = _hh_mm_from_decimal(max(sunrise, 6.0))
        bright_end = _hh_mm_from_decimal(min(sunset, 21.0))
        avoid_start = "21:30"
        avoid_end = "23:30"
        out.append(LightBlock(
            date=date_str,
            bright_blocks=((bright_start, bright_end),),
            avoid_blocks=((avoid_start, avoid_end),),
        ))
    return tuple(out)


def _hh_mm_from_decimal(hours_decimal):
    h = int(hours_decimal)
    m = int((hours_decimal - h) * 60)
    if m >= 60:
        h += 1
        m -= 60
    return f"{h:02d}:{m:02d}"
