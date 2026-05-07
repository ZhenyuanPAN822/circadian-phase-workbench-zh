"""HTTP server + CLI entrypoint for Personal Circadian Phase Workbench."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from circadian_workbench.chronotype import score_short_form
from circadian_workbench.exporter import to_json, to_markdown
from circadian_workbench.pipeline import parse_log_text, run_pipeline
from circadian_workbench.svg_renderer import render_timeline


REPO_ROOT = Path(__file__).resolve().parent
STATIC_DIR = REPO_ROOT / "static"

USE_CASES = {
    "analyze_week": "分析本周作息",
    "pre_shift": "计划倒班切换",
    "pre_trip": "计划跨时区出行",
    "pre_dst": "准备夏令时切换",
}


SESSION_CACHE = {}


HOME_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>个人昼夜节律相位工作台</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,300;9..144,500;9..144,700&family=JetBrains+Mono:wght@400;600&family=Noto+Serif+SC:wght@400;500;700&family=Noto+Sans+SC:wght@400;500&display=swap" />
  <link rel="stylesheet" href="/static/style.css" />
</head>
<body class="page-home">
  <div class="sky"></div>
  <div class="grain"></div>
  <header class="hero">
    <div class="phase-meter" aria-hidden="true">
      <span class="dot dot-dlmo"></span>
      <span class="phase-tick" style="--t:0">00</span>
      <span class="phase-tick" style="--t:.25">06</span>
      <span class="phase-tick" style="--t:.5">12</span>
      <span class="phase-tick" style="--t:.75">18</span>
    </div>
    <p class="eyebrow">// 本地运行 · 标准库 · 文献可溯</p>
    <h1><span class="glyph">&#9789;</span> 个人昼夜节律<br/><em>相位工作台</em></h1>
    <p class="lede">睡眠日志 &middot; 时型问卷 &middot; 计划光照 &mdash; 综合解算为多日逐小时的光/暗协议。基于 <span class="cite">Burgess&nbsp;2003</span>、<span class="cite">Forger&nbsp;Jewett&nbsp;Kronauer&nbsp;1999</span>、<span class="cite">Khalsa&nbsp;2003</span> 等公开研究计算。仅作参考,不构成医疗建议。</p>
  </header>
  <main>
    <h2 class="section-label"><span class="num">01</span> 选择使用场景</h2>
    <div class="cards">
      <a class="card card-1" href="/input?use_case=analyze_week">
        <span class="card-glyph">&#9728;</span>
        <span class="card-num">/01</span>
        <h3>分析本周作息</h3>
        <p>已经导出 tracker CSV?查看自己当前的相位位置,以及下一步该调整什么。</p>
        <span class="card-arrow">&rarr;</span>
      </a>
      <a class="card card-2" href="/input?use_case=pre_shift">
        <span class="card-glyph">&#9790;</span>
        <span class="card-num">/02</span>
        <h3>计划倒班切换</h3>
        <p>白班转夜班(或反向)。基于相位响应曲线,生成 5 天渐进调整计划。</p>
        <span class="card-arrow">&rarr;</span>
      </a>
      <a class="card card-3" href="/input?use_case=pre_trip">
        <span class="card-glyph">&#9992;</span>
        <span class="card-num">/03</span>
        <h3>计划跨时区出行</h3>
        <p>跨时区飞行前的光照塑形,加上抵达后的重置窗口,缓解时差。</p>
        <span class="card-arrow">&rarr;</span>
      </a>
      <a class="card card-4" href="/input?use_case=pre_dst">
        <span class="card-glyph">&#8635;</span>
        <span class="card-num">/04</span>
        <h3>准备夏令时切换</h3>
        <p>夏令时临近?分多天逐步漂移,而不是一次性硬切一小时。</p>
        <span class="card-arrow">&rarr;</span>
      </a>
    </div>
    <section class="ledger">
      <div class="ledger-row"><span class="ledger-key">DLMO</span><span class="ledger-val">基于睡眠中点 + 时型的 Burgess 回归</span></div>
      <div class="ledger-row"><span class="ledger-key">振荡器</span><span class="ledger-val">L+P van der Pol &mdash; RK4 &middot; dt&nbsp;=&nbsp;0.05&nbsp;小时</span></div>
      <div class="ledger-row"><span class="ledger-key">光照规则</span><span class="ledger-val">PRC 相位响应曲线 &mdash; 单日最多 1 小时漂移</span></div>
      <div class="ledger-row"><span class="ledger-key">运行环境</span><span class="ledger-val">Python 标准库 &middot; 零依赖 &middot; 不联网</span></div>
    </section>
  </main>
  <footer>
    <p>开源 &middot; 本地优先 &middot; 每份输出都附带文献引用</p>
  </footer>
</body>
</html>
"""


INPUT_HTML_TMPL = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>输入 &mdash; {use_case_label}</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,300;9..144,500;9..144,700&family=JetBrains+Mono:wght@400;600&family=Noto+Serif+SC:wght@400;500;700&family=Noto+Sans+SC:wght@400;500&display=swap" />
  <link rel="stylesheet" href="/static/style.css" />
</head>
<body class="page-input">
  <div class="sky"></div>
  <div class="grain"></div>
  <header class="subhero">
    <p class="eyebrow"><a href="/">&larr; 返回首页</a> &middot; 使用场景</p>
    <h1>{use_case_label}</h1>
  </header>
  <main>
    <form id="compute-form" class="stack">
      <input type="hidden" name="use_case" value="{use_case_id}" />

      <fieldset class="section">
        <legend><span class="num">01</span> 睡眠日志 <span class="hint">建议至少 7 个夜晚</span></legend>
        <label class="field">
          <span class="field-label">Tracker 预设</span>
          <select name="tracker">
            <option value="OURA">Oura Ring</option>
            <option value="WHOOP">Whoop</option>
            <option value="GARMIN">Garmin Connect</option>
            <option value="FITBIT">Fitbit</option>
            <option value="APPLE">Apple Health</option>
            <option value="MANUAL" selected>手动输入</option>
          </select>
        </label>
        <label class="field">
          <span class="field-label">日志内容 <span class="hint">手动格式: <code>YYYY-MM-DD&nbsp;HH:MM&nbsp;HH:MM</code> &mdash; 每行一晚(日期、入睡、起床)</span></span>
          <textarea name="log" rows="9" spellcheck="false" placeholder="2026-04-25 23:30 07:30">{example_log}</textarea>
        </label>
      </fieldset>

      <fieldset class="section">
        <legend><span class="num">02</span> 时型问卷 <span class="hint">MEQ-19 简化版 &middot; 默认为中间型</span></legend>
        <label class="field range">
          <span class="field-label">若可自由选择,你愿意几点起床 <span class="hint">1&nbsp;=&nbsp;上午 11 点后 &middot; 5&nbsp;=&nbsp;早 6 点前</span></span>
          <input type="number" name="wake_time_freedom" min="1" max="5" value="3" />
        </label>
        <label class="field range">
          <span class="field-label">起床后前 30 分钟的清醒度 <span class="hint">1&nbsp;=&nbsp;非常困 &middot; 4&nbsp;=&nbsp;非常清醒</span></span>
          <input type="number" name="alertness_first_half_hour" min="1" max="4" value="2" />
        </label>
        <label class="field range">
          <span class="field-label">傍晚开始疲倦的时刻 <span class="hint">1&nbsp;=&nbsp;午夜以后 &middot; 5&nbsp;=&nbsp;晚 9 点前</span></span>
          <input type="number" name="evening_tiredness" min="1" max="5" value="3" />
        </label>
        <label class="field range">
          <span class="field-label">脑力最佳的时段 <span class="hint">1&nbsp;=&nbsp;傍晚 &middot; 4&nbsp;=&nbsp;早晨</span></span>
          <input type="number" name="best_time_for_hard_work" min="1" max="4" value="2" />
        </label>
        <label class="field range">
          <span class="field-label">一天中状态最佳的时段 <span class="hint">1&nbsp;=&nbsp;傍晚 &middot; 5&nbsp;=&nbsp;早晨</span></span>
          <input type="number" name="feel_best_time" min="1" max="5" value="3" />
        </label>
      </fieldset>

      <fieldset class="section">
        <legend><span class="num">03</span> 场景参数</legend>
        <div class="usecase-params">{use_case_params}</div>
      </fieldset>

      <fieldset class="section">
        <legend><span class="num">04</span> 地理位置</legend>
        <label class="field range">
          <span class="field-label">纬度 <span class="hint">单位: 度 &middot; 用于默认日出日落光照计划</span></span>
          <input type="number" name="latitude" min="-90" max="90" value="40" step="0.1" />
        </label>
      </fieldset>

      <button class="btn-primary" type="submit"><span class="btn-glyph">&#9728;</span> 计算协议 <span class="btn-arrow">&rarr;</span></button>
    </form>
  </main>
  <script>
  document.getElementById('compute-form').addEventListener('submit', async function(e) {{
    e.preventDefault();
    const fd = new FormData(e.target);
    const body = {{}};
    fd.forEach(function(v, k) {{ body[k] = v; }});
    const r = await fetch('/api/compute', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify(body)
    }});
    const data = await r.json();
    if (data.id) {{
      window.location.href = '/results?id=' + encodeURIComponent(data.id);
    }} else {{
      alert('Compute failed: ' + JSON.stringify(data));
    }}
  }});
  </script>
</body>
</html>
"""


USE_CASE_PARAMS_HTML = {
    "analyze_week": "<p class=\"empty-note\">本场景无需额外参数。</p>",
    "pre_shift": (
        "<label class=\"field\"><span class=\"field-label\">倒班方向 <span class=\"hint\">delay = 推迟(转向夜班) &middot; advance = 提前</span></span>"
        "<select name=\"shift_direction\"><option value=\"delay\">推迟 (delay)</option><option value=\"advance\">提前 (advance)</option></select></label>"
    ),
    "pre_trip": (
        "<label class=\"field range\"><span class=\"field-label\">时区差 <span class=\"hint\">小时 &middot; 向东为正,向西为负</span></span>"
        "<input type=\"number\" name=\"tz_delta_hours\" min=\"-12\" max=\"12\" value=\"6\" /></label>"
    ),
    "pre_dst": (
        "<label class=\"field\"><span class=\"field-label\">夏令时方向 <span class=\"hint\">spring-forward = 时钟拨快 1 小时</span></span>"
        "<select name=\"spring_forward\"><option value=\"true\">拨快 (spring-forward)</option><option value=\"false\">拨慢 (fall-back)</option></select></label>"
    ),
}


EXAMPLE_LOG = """2026-04-25 23:30 07:30
2026-04-26 23:45 07:15
2026-04-27 23:15 07:45
2026-04-28 00:00 08:00
2026-04-29 23:30 07:30
2026-04-30 23:50 07:20
2026-05-01 23:35 07:35
"""


RESULTS_HTML_TMPL = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>协议结果 &mdash; 个人昼夜节律相位工作台</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,300;9..144,500;9..144,700&family=JetBrains+Mono:wght@400;600&family=Noto+Serif+SC:wght@400;500;700&family=Noto+Sans+SC:wght@400;500&display=swap" />
  <link rel="stylesheet" href="/static/style.css" />
</head>
<body class="page-results">
  <div class="sky"></div>
  <div class="grain"></div>
  <header class="subhero">
    <p class="eyebrow"><a href="/">&larr; 首页</a> &middot; 计算结果</p>
    <h1>你的相位图谱</h1>
  </header>
  <main>
    <section class="readouts">
      <div class="readout">
        <span class="readout-label">DLMO 估算</span>
        <span class="readout-value">{dlmo}</span>
        <span class="readout-foot">置信度 {confidence} &middot; 标准误 &plusmn;{se}&nbsp;小时</span>
      </div>
      <div class="readout">
        <span class="readout-label">相位偏差</span>
        <span class="readout-value">{direction}</span>
        <span class="readout-foot">距目标 {magnitude}&nbsp;小时</span>
      </div>
    </section>

    <section class="timeline-frame">
      <h2 class="section-label"><span class="num">01</span> 多日时间线</h2>
      <div class="svg-wrap">{svg}</div>
      <p class="legend"><span class="sw sw-bright"></span>亮光时段 <span class="sw sw-avoid"></span>避光时段</p>
    </section>

    <section>
      <h2 class="section-label"><span class="num">02</span> 逐日协议</h2>
      <div class="table-wrap">
        <table>
          <thead><tr><th>日期</th><th>亮光时段</th><th>避光时段</th><th>依据</th><th>置信度</th></tr></thead>
          <tbody>{rows}</tbody>
        </table>
      </div>
    </section>

    {warnings_block}

    <section>
      <h2 class="section-label"><span class="num">03</span> 文献引用</h2>
      <ul class="cites">{cites}</ul>
    </section>

    <section class="export-row">
      <h2 class="section-label"><span class="num">04</span> 导出</h2>
      <a class="btn-secondary" href="/export/{rid}.md">&darr; Markdown</a>
      <a class="btn-secondary" href="/export/{rid}.json">&darr; JSON</a>
    </section>

    <p class="disclaimer"><em>本结果依据公开发表的昼夜节律研究计算得出,仅作参考,不构成医疗建议。</em></p>
  </main>
</body>
</html>
"""


STYLE_CSS = """
:root {
  --ink: #0b0e1f;
  --ink-2: #141937;
  --parchment: #f5ecd9;
  --parchment-2: #ece0c4;
  --amber: #ffb454;
  --amber-soft: #f7d8a3;
  --twilight: #7ec4cf;
  --rust: #c44536;
  --rule: rgba(245, 236, 217, 0.18);
  --rule-strong: rgba(245, 236, 217, 0.42);
  --shadow-deep: 0 30px 80px -20px rgba(0,0,0,0.55), 0 6px 20px -8px rgba(0,0,0,0.4);
}

* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; }
body {
  font-family: 'JetBrains Mono', 'Noto Sans SC', ui-monospace, monospace;
  font-size: 14.5px;
  line-height: 1.55;
  color: var(--parchment);
  background: var(--ink);
  min-height: 100vh;
  position: relative;
  overflow-x: hidden;
}

/* sky: layered gradient mesh evoking dawn-to-night */
.sky {
  position: fixed; inset: 0; z-index: -2; pointer-events: none;
  background:
    radial-gradient(ellipse 60% 45% at 12% 8%, rgba(255,180,84,0.18), transparent 60%),
    radial-gradient(ellipse 50% 40% at 88% 14%, rgba(126,196,207,0.14), transparent 65%),
    radial-gradient(ellipse 70% 55% at 50% 105%, rgba(196,69,54,0.16), transparent 60%),
    linear-gradient(180deg, #060818 0%, #0b0e1f 38%, #14122b 78%, #1a1430 100%);
}
.sky::after {
  content: ""; position: absolute; inset: 0;
  background-image:
    radial-gradient(1px 1px at 18% 22%, rgba(245,236,217,0.45), transparent 60%),
    radial-gradient(1px 1px at 73% 18%, rgba(245,236,217,0.32), transparent 60%),
    radial-gradient(1px 1px at 38% 64%, rgba(245,236,217,0.28), transparent 60%),
    radial-gradient(1px 1px at 84% 73%, rgba(245,236,217,0.4), transparent 60%),
    radial-gradient(1px 1px at 8% 84%, rgba(245,236,217,0.3), transparent 60%),
    radial-gradient(1px 1px at 56% 12%, rgba(245,236,217,0.32), transparent 60%);
  opacity: 0.85;
}
.grain {
  position: fixed; inset: 0; z-index: -1; pointer-events: none; opacity: 0.06;
  background-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='2' stitchTiles='stitch'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>");
  mix-blend-mode: overlay;
}

main, header, footer { max-width: 1080px; margin: 0 auto; padding: 0 28px; }

/* HOME hero */
.hero { padding: 64px 28px 28px; max-width: 1080px; margin: 0 auto; position: relative; }
.eyebrow {
  font-size: 11px; letter-spacing: 0.22em; text-transform: uppercase;
  color: var(--amber); opacity: 0.85; margin: 0 0 28px;
}
.eyebrow a { color: inherit; text-decoration: none; border-bottom: 1px dotted currentColor; }
.eyebrow a:hover { color: var(--parchment); }

h1 {
  font-family: 'Fraunces', 'Noto Serif SC', Georgia, serif;
  font-weight: 300;
  font-variation-settings: "opsz" 144;
  font-size: clamp(48px, 7vw, 92px);
  line-height: 0.96;
  letter-spacing: -0.02em;
  margin: 0 0 24px;
  color: var(--parchment);
}
h1 em { font-style: italic; font-weight: 500; color: var(--amber); }
.glyph { color: var(--amber); font-style: normal; font-weight: 400; }

.lede {
  max-width: 56ch; font-size: 15px; line-height: 1.7;
  color: rgba(245,236,217,0.78);
}
.cite { color: var(--amber-soft); white-space: nowrap; }

.phase-meter {
  position: absolute; top: 36px; right: 28px;
  display: flex; align-items: center; gap: 14px;
  font-size: 10.5px; letter-spacing: 0.2em; color: rgba(245,236,217,0.45);
}
.phase-meter .dot { width: 8px; height: 8px; border-radius: 50%; background: var(--amber); box-shadow: 0 0 12px var(--amber); animation: pulse 3.2s ease-in-out infinite; }
@keyframes pulse { 0%,100% { opacity: 1; transform: scale(1); } 50% { opacity: 0.55; transform: scale(0.85); } }

.section-label {
  font-family: 'Fraunces', 'Noto Serif SC', serif; font-weight: 300; font-style: italic;
  font-size: 22px; color: var(--parchment);
  display: flex; align-items: baseline; gap: 14px;
  margin: 56px 0 22px; padding-bottom: 12px;
  border-bottom: 1px solid var(--rule);
}
.section-label .num {
  font-family: 'JetBrains Mono', monospace; font-style: normal;
  font-size: 11px; letter-spacing: 0.2em; color: var(--amber);
}

/* cards */
.cards {
  display: grid; grid-template-columns: repeat(2, 1fr);
  gap: 20px;
}
.card {
  position: relative; display: block; padding: 28px 26px 64px;
  background: linear-gradient(160deg, rgba(245,236,217,0.06) 0%, rgba(245,236,217,0.02) 100%);
  border: 1px solid var(--rule);
  border-radius: 2px;
  text-decoration: none; color: var(--parchment);
  transition: transform 0.4s cubic-bezier(0.2, 0.8, 0.2, 1), border-color 0.3s, background 0.3s;
  overflow: hidden;
  min-height: 220px;
}
.card::before {
  content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 3px;
  background: var(--amber); transform: scaleY(0.3); transform-origin: top; transition: transform 0.5s ease;
}
.card:hover { transform: translateY(-4px); border-color: var(--rule-strong); background: linear-gradient(160deg, rgba(255,180,84,0.08) 0%, rgba(245,236,217,0.03) 100%); }
.card:hover::before { transform: scaleY(1); }
.card-glyph { position: absolute; top: 22px; right: 24px; font-size: 28px; color: var(--amber); opacity: 0.9; }
.card-num { font-size: 10.5px; letter-spacing: 0.2em; color: var(--twilight); opacity: 0.75; }
.card h3 {
  font-family: 'Fraunces', 'Noto Serif SC', serif; font-weight: 500;
  font-size: 26px; margin: 8px 0 10px; letter-spacing: -0.01em;
  color: var(--parchment);
}
.card p { color: rgba(245,236,217,0.72); margin: 0; font-size: 13.5px; }
.card-arrow { position: absolute; bottom: 24px; right: 26px; color: var(--amber); font-size: 22px; transition: transform 0.3s; }
.card:hover .card-arrow { transform: translateX(6px); }

.card-2 { transform: translateY(18px); }
.card-3 { transform: translateY(-8px); }
.card-4 { transform: translateY(10px); }
.card-2:hover { transform: translateY(14px); }
.card-3:hover { transform: translateY(-12px); }
.card-4:hover { transform: translateY(6px); }

/* ledger */
.ledger {
  margin: 64px 0 32px; padding: 24px 28px;
  border: 1px solid var(--rule); border-radius: 2px;
  background: rgba(11,14,31,0.4);
  display: grid; grid-template-columns: repeat(2, 1fr); gap: 14px 32px;
}
.ledger-row { display: flex; gap: 18px; align-items: baseline; padding: 4px 0; border-bottom: 1px dotted var(--rule); }
.ledger-key { color: var(--amber); font-size: 11px; letter-spacing: 0.2em; text-transform: uppercase; min-width: 95px; }
.ledger-val { color: rgba(245,236,217,0.85); font-size: 13px; }

footer { padding: 40px 28px 56px; color: rgba(245,236,217,0.4); font-size: 12px; letter-spacing: 0.05em; text-align: center; }

/* INPUT page */
.subhero { padding: 56px 28px 24px; }
.subhero h1 { font-size: clamp(36px, 5vw, 64px); }

form.stack { display: flex; flex-direction: column; gap: 28px; padding-bottom: 60px; }
fieldset.section {
  border: 1px solid var(--rule); border-radius: 2px;
  padding: 22px 26px 26px;
  background: rgba(11,14,31,0.45);
}
fieldset.section legend {
  font-family: 'Fraunces', 'Noto Serif SC', serif; font-style: italic; font-weight: 400;
  font-size: 18px; color: var(--parchment);
  padding: 0 10px;
}
fieldset.section legend .num {
  display: inline-block; font-family: 'JetBrains Mono', monospace; font-style: normal;
  font-size: 10.5px; letter-spacing: 0.22em; color: var(--amber); margin-right: 8px;
}
.hint {
  font-family: 'JetBrains Mono', monospace; font-size: 10.5px; letter-spacing: 0.04em;
  color: rgba(245,236,217,0.5); font-style: normal; font-weight: 400;
}
.hint code { background: rgba(255,180,84,0.08); padding: 1px 6px; border-radius: 2px; color: var(--amber-soft); }

.field { display: flex; flex-direction: column; gap: 8px; margin-top: 18px; }
.field-label { font-size: 12px; letter-spacing: 0.06em; color: rgba(245,236,217,0.85); display: flex; flex-wrap: wrap; gap: 10px; align-items: baseline; }
.field input, .field select, .field textarea {
  font-family: 'JetBrains Mono', monospace; font-size: 13.5px;
  background: rgba(6,8,24,0.7);
  color: var(--parchment);
  border: 1px solid var(--rule);
  border-radius: 2px;
  padding: 10px 12px;
  outline: none;
  transition: border-color 0.2s, box-shadow 0.2s, background 0.2s;
  width: 100%;
}
.field textarea { resize: vertical; line-height: 1.6; min-height: 180px; }
.field input:focus, .field select:focus, .field textarea:focus {
  border-color: var(--amber);
  box-shadow: 0 0 0 3px rgba(255,180,84,0.15);
  background: rgba(6,8,24,0.85);
}
.field.range input { max-width: 130px; }
.empty-note { color: rgba(245,236,217,0.55); font-style: italic; margin: 6px 0 0; }

.btn-primary {
  align-self: flex-start;
  display: inline-flex; align-items: center; gap: 14px;
  padding: 16px 28px;
  font-family: 'Fraunces', 'Noto Serif SC', serif; font-weight: 500; font-size: 16px; letter-spacing: 0.01em;
  color: var(--ink); background: var(--amber);
  border: none; border-radius: 2px; cursor: pointer;
  box-shadow: var(--shadow-deep);
  transition: transform 0.25s ease, box-shadow 0.25s ease, background 0.2s;
}
.btn-primary:hover { transform: translateY(-2px); background: #ffc274; }
.btn-glyph { font-family: 'JetBrains Mono', monospace; }
.btn-arrow { transition: transform 0.3s; }
.btn-primary:hover .btn-arrow { transform: translateX(4px); }

/* RESULTS page */
.readouts {
  display: grid; grid-template-columns: 1fr 1fr; gap: 16px;
  margin-top: 12px;
}
.readout {
  padding: 24px 26px;
  background: linear-gradient(165deg, rgba(255,180,84,0.08), rgba(245,236,217,0.02));
  border: 1px solid var(--rule);
  border-left: 3px solid var(--amber);
  border-radius: 2px;
  display: flex; flex-direction: column; gap: 6px;
}
.readout-label { font-size: 10.5px; letter-spacing: 0.22em; text-transform: uppercase; color: var(--amber); }
.readout-value {
  font-family: 'Fraunces', 'Noto Serif SC', serif; font-weight: 500;
  font-size: clamp(36px, 5vw, 56px); line-height: 1; letter-spacing: -0.02em;
  color: var(--parchment);
}
.readout-foot { font-size: 11.5px; color: rgba(245,236,217,0.6); }

.timeline-frame { margin-top: 8px; }
.svg-wrap { padding: 18px; background: rgba(245,236,217,0.96); border-radius: 2px; overflow-x: auto; box-shadow: var(--shadow-deep); }
.svg-wrap svg { display: block; max-width: 100%; height: auto; }
.legend { display: flex; gap: 20px; margin-top: 14px; font-size: 11.5px; color: rgba(245,236,217,0.7); }
.sw { display: inline-block; width: 12px; height: 12px; vertical-align: middle; margin-right: 6px; border-radius: 1px; }
.sw-bright { background: #f4c95d; }
.sw-avoid { background: #4a4a4a; }

.table-wrap { overflow-x: auto; border: 1px solid var(--rule); border-radius: 2px; }
table { width: 100%; border-collapse: collapse; font-size: 13px; }
thead { background: rgba(255,180,84,0.08); }
th { font-family: 'JetBrains Mono', monospace; font-size: 10.5px; letter-spacing: 0.18em; text-transform: uppercase; color: var(--amber); text-align: left; padding: 12px 14px; border-bottom: 1px solid var(--rule-strong); }
td { padding: 12px 14px; border-bottom: 1px solid var(--rule); vertical-align: top; color: rgba(245,236,217,0.88); }
tbody tr:last-child td { border-bottom: none; }
tbody tr:hover { background: rgba(255,180,84,0.04); }

.warnings {
  margin-top: 28px;
  background: linear-gradient(160deg, rgba(196,69,54,0.18), rgba(196,69,54,0.06));
  border: 1px solid rgba(196,69,54,0.55);
  border-left: 3px solid var(--rust);
  padding: 16px 20px; border-radius: 2px;
  color: var(--parchment);
}
.warnings strong { color: var(--rust); letter-spacing: 0.12em; font-size: 11px; text-transform: uppercase; }
.warnings ul { margin: 8px 0 0; padding-left: 20px; font-size: 13px; }

.cites { padding-left: 20px; color: rgba(245,236,217,0.78); }
.cites li { margin-bottom: 6px; font-size: 13px; }

.export-row { display: flex; flex-wrap: wrap; align-items: center; gap: 14px; }
.export-row .section-label { width: 100%; }
.btn-secondary {
  display: inline-block; padding: 10px 18px;
  font-family: 'JetBrains Mono', monospace; font-size: 12.5px; letter-spacing: 0.1em;
  color: var(--amber); background: transparent;
  border: 1px solid var(--amber); border-radius: 2px;
  text-decoration: none; transition: background 0.2s, color 0.2s;
}
.btn-secondary:hover { background: var(--amber); color: var(--ink); }

.disclaimer { margin: 56px 0 32px; font-size: 12px; color: rgba(245,236,217,0.45); text-align: center; }

/* page-load reveal */
.hero, .subhero, main > * { animation: rise 0.8s cubic-bezier(0.2,0.8,0.2,1) both; }
.hero { animation-delay: 0.05s; }
main > h2:nth-of-type(1) { animation-delay: 0.15s; }
.cards .card:nth-child(1) { animation: rise 0.8s cubic-bezier(0.2,0.8,0.2,1) 0.2s both; }
.cards .card:nth-child(2) { animation: rise 0.8s cubic-bezier(0.2,0.8,0.2,1) 0.3s both; }
.cards .card:nth-child(3) { animation: rise 0.8s cubic-bezier(0.2,0.8,0.2,1) 0.4s both; }
.cards .card:nth-child(4) { animation: rise 0.8s cubic-bezier(0.2,0.8,0.2,1) 0.5s both; }
.ledger { animation: rise 0.8s cubic-bezier(0.2,0.8,0.2,1) 0.6s both; }
@keyframes rise { from { opacity: 0; transform: translateY(18px); } to { opacity: 1; transform: translateY(0); } }

@media (max-width: 720px) {
  .cards { grid-template-columns: 1fr; }
  .card-2, .card-3, .card-4 { transform: none; }
  .card-2:hover, .card-3:hover, .card-4:hover { transform: translateY(-4px); }
  .readouts { grid-template-columns: 1fr; }
  .ledger { grid-template-columns: 1fr; }
  .phase-meter { display: none; }
}
"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_GET(self):
        path = self.path.split("?")[0]
        query = urllib.parse.parse_qs(self.path.split("?", 1)[1]) if "?" in self.path else {}
        if path == "/":
            self._send_html(HOME_HTML)
            return
        if path == "/static/style.css":
            self._send(STYLE_CSS, "text/css")
            return
        if path == "/input":
            use_case = query.get("use_case", ["analyze_week"])[0]
            label = USE_CASES.get(use_case, "Analyze")
            params_html = USE_CASE_PARAMS_HTML.get(use_case, "")
            html = INPUT_HTML_TMPL.format(
                use_case_label=label,
                use_case_id=use_case,
                use_case_params=params_html,
                example_log=EXAMPLE_LOG,
            )
            self._send_html(html)
            return
        if path == "/results":
            rid = query.get("id", [""])[0]
            data = SESSION_CACHE.get(rid)
            if not data:
                self._send_html("<html><body><h1>结果已过期</h1><p><a href=\"/\">返回首页</a></p></body></html>", code=404)
                return
            output = data["output"]
            html = self._render_results(rid, output)
            self._send_html(html)
            return
        if path.startswith("/export/") and path.endswith(".md"):
            rid = path[len("/export/"):-len(".md")]
            data = SESSION_CACHE.get(rid)
            if not data:
                self._send("not found", "text/plain", 404)
                return
            self._send(to_markdown(data["output"]), "text/markdown")
            return
        if path.startswith("/export/") and path.endswith(".json"):
            rid = path[len("/export/"):-len(".json")]
            data = SESSION_CACHE.get(rid)
            if not data:
                self._send("not found", "text/plain", 404)
                return
            self._send(to_json(data["output"]), "application/json")
            return
        self._send("not found", "text/plain", 404)

    def do_POST(self):
        if self.path == "/api/compute":
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8") if length else "{}"
            try:
                body = json.loads(raw)
            except json.JSONDecodeError:
                self._send_json({"error": "invalid json"}, 400)
                return
            try:
                output = self._compute(body)
            except Exception as e:
                self._send_json({"error": str(e)}, 400)
                return
            rid = hashlib.sha1(raw.encode("utf-8")).hexdigest()[:12]
            SESSION_CACHE[rid] = {"output": output}
            self._send_json({"id": rid})
            return
        self._send_json({"error": "not found"}, 404)

    def _compute(self, body):
        log_text = body.get("log", "")
        tracker = body.get("tracker", "MANUAL")
        nights = parse_log_text(log_text, tracker)
        answers = {}
        for q in ("wake_time_freedom", "alertness_first_half_hour", "evening_tiredness", "best_time_for_hard_work", "feel_best_time"):
            v = body.get(q)
            if v is not None and v != "":
                try:
                    answers[q] = int(v)
                except ValueError:
                    pass
        chronotype = score_short_form(answers)
        use_case = body.get("use_case", "analyze_week")
        params = {}
        if use_case == "pre_shift":
            params["shift_direction"] = body.get("shift_direction", "delay")
        elif use_case == "pre_trip":
            try:
                params["tz_delta_hours"] = float(body.get("tz_delta_hours", "6"))
            except (TypeError, ValueError):
                params["tz_delta_hours"] = 6.0
        elif use_case == "pre_dst":
            params["spring_forward"] = str(body.get("spring_forward", "true")).lower() == "true"
        try:
            latitude = float(body.get("latitude", "40"))
        except (TypeError, ValueError):
            latitude = 40.0
        return run_pipeline(
            nights=nights,
            chronotype=chronotype,
            use_case=use_case,
            params=params,
            latitude_deg=latitude,
        )

    def _render_results(self, rid, output):
        rows = ""
        for d in output.days:
            bright = "; ".join(f"{a}-{b}" for (a, b) in d.bright_blocks)
            avoid = "; ".join(f"{a}-{b}" for (a, b) in d.avoid_blocks)
            rows += f"<tr><td>{d.date}</td><td>{bright}</td><td>{avoid}</td><td>{d.rationale}</td><td>{d.confidence}</td></tr>"
        cites = "".join(f"<li>{c}</li>" for c in output.citations)
        warnings_block = ""
        if output.warnings:
            warnings_block = "<div class=\"warnings\"><strong>警告:</strong><ul>" + "".join(f"<li>{w}</li>" for w in output.warnings) + "</ul></div>"
        if not output.integration_stable:
            warnings_block += "<div class=\"warnings\"><strong>提示:</strong> 振荡器积分检测到不稳定,本协议仅作粗略参考。</div>"
        svg = render_timeline(output)
        h = output.phase_estimate.dlmo_hours_since_midnight
        h_int = int(h) % 24
        m_int = int((h - int(h)) * 60)
        return RESULTS_HTML_TMPL.format(
            rid=rid,
            dlmo=f"{h_int:02d}:{m_int:02d}",
            confidence=output.phase_estimate.confidence,
            se=output.phase_estimate.standard_error_hours,
            direction=output.misalignment_direction,
            magnitude=output.misalignment_magnitude_hours,
            svg=svg,
            rows=rows,
            cites=cites,
            warnings_block=warnings_block,
        )

    def _send_html(self, html, code=200):
        self._send(html, "text/html; charset=utf-8", code)

    def _send_json(self, data, code=200):
        self._send(json.dumps(data, ensure_ascii=False), "application/json", code)

    def _send(self, body, content_type, code=200):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def serve(host, port):
    server = HTTPServer((host, port), Handler)
    print(f"个人昼夜节律相位工作台 运行于 http://{host}:{port}")
    print("按 Ctrl-C 停止。")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping...")
        server.server_close()


def cli_main(args):
    log_text = Path(args.log).read_text(encoding="utf-8")
    nights = parse_log_text(log_text, args.tracker)
    if args.quiz:
        answers = json.loads(Path(args.quiz).read_text(encoding="utf-8"))
    else:
        answers = {}
    chronotype = score_short_form(answers)
    params = {}
    if args.use_case == "pre_shift":
        params["shift_direction"] = args.shift_direction
    elif args.use_case == "pre_trip":
        params["tz_delta_hours"] = args.tz_delta_hours
    elif args.use_case == "pre_dst":
        params["spring_forward"] = args.spring_forward
    output = run_pipeline(
        nights=nights,
        chronotype=chronotype,
        use_case=args.use_case,
        params=params,
        latitude_deg=args.latitude,
    )
    if args.format == "json":
        text = to_json(output)
    else:
        text = to_markdown(output)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"Wrote {args.out}")
    else:
        print(text)


def main():
    parser = argparse.ArgumentParser(description="Personal Circadian Phase Workbench")
    parser.add_argument("--cli", action="store_true", help="Run in CLI mode")
    parser.add_argument("--use-case", choices=list(USE_CASES.keys()), default="analyze_week")
    parser.add_argument("--log", help="Path to sleep log file")
    parser.add_argument("--tracker", default="MANUAL", help="Tracker preset key (OURA/WHOOP/GARMIN/FITBIT/APPLE/MANUAL)")
    parser.add_argument("--quiz", help="Path to chronotype answers JSON")
    parser.add_argument("--latitude", type=float, default=40.0)
    parser.add_argument("--shift-direction", default="delay", choices=["delay", "advance"])
    parser.add_argument("--tz-delta-hours", type=float, default=6.0)
    parser.add_argument("--spring-forward", action="store_true")
    parser.add_argument("--format", default="markdown", choices=["markdown", "json"])
    parser.add_argument("--out", help="Output file (default: stdout)")
    parser.add_argument("--host", default=os.environ.get("CIRCADIAN_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("CIRCADIAN_PORT", "8779")))
    args = parser.parse_args()
    if args.cli:
        if not args.log:
            parser.error("--cli mode requires --log")
        cli_main(args)
    else:
        serve(args.host, args.port)


if __name__ == "__main__":
    main()
