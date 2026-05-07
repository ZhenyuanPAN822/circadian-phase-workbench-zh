# 个人昼夜节律相位工作台

[English](README.en.md) | 中文

一个完全本地运行的工作台：读入 7 天睡眠日志 + 时型问卷 + 计划光照，输出昼夜相位估计、错位方向和幅度、按小时多日光暗协议——所有结论均引用已发表的同行评审文献。

- 自带睡眠日志：Oura / Whoop / Garmin / Fitbit / Apple Health 的 CSV 导出，或手填。
- 5 题 MEQ-19 短表时型问卷，缺省自动填中位。
- 输出：每小时分桶多日光暗协议，附理由和置信度标签。
- 导出 Markdown 或 JSON。

```bash
python app.py
# 打开 http://127.0.0.1:8779
```

## 问题

关心自己作息的成年人——倒班工人、跨时区出差者、了解自己时型的自我优化者——大多已经在用 Oura / Whoop / Garmin / Fitbit / Apple Health 之类的睡眠追踪器。这些追踪器告诉他们昨夜得分 78 或恢复度低，但不会告诉他们：你目前的昼夜相位延迟了 2.3 小时，这里是接下来 7 天可以把它拉回来的光照协议。这正是本工具要填的空白。

## 为什么现有方案不够

商业移动应用大多收费、闭源，并且不导出协议为 JSON。通用的"倒时差计算器"只给一句口号，没有相位数学。睡眠追踪器停在"得分"，不生成协议。GitHub 上确实有研究级的 Python 笔记本做昼夜节律振荡器仿真，但它们没有打包给非开发者使用，无法把追踪器 CSV 拖进来即跑出可打印的协议。

## 为什么有用

本工具用已发表的研究公式（Burgess 2003 DLMO 回归、Forger Jewett Kronauer 1999 振荡器）来估算昼夜相位，并基于光相位反应曲线（Khalsa 2003）生成按小时多日的光暗协议；每个输出都附置信度标签。本地跑、不上传、不要账号。协议可导出为 Markdown 或 JSON，方便复盘或分享。

## V1 都做了什么

7 天睡眠日志 + 时型问卷 + 计划光照 -> 解析每日中睡时刻 -> 用 Burgess 2003 回归估计 DLMO -> 在用户的计划光照下用 Kronauer L+P 模型做 RK4 前向仿真 -> 与目标相位比较 -> 调用光协议生成器 -> 7 天 SVG 时间线 + 协议表 + 引用 + Markdown / JSON 导出。

V1 工作流支持：

- 追踪器 CSV 摄入（Oura / Whoop / Garmin / Fitbit / Apple Health）+ 手填日志后备
- MEQ-19 短表时型问卷，缺省自动填
- DLMO 估计与置信度标签
- Kronauer L+P 振荡器前向仿真（RK4）
- 基于相位反应曲线的光协议生成（每天最多 1 小时位移）
- 7 天 SVG 时间线，含亮光与避光柱
- 引用齐全的 Markdown 与 JSON 导出
- CLI 模式给重度用户

## 关键特性

- **引用齐全**：每个协议输出都附同行评审文献来源。
- **本地优先**：不上传，全部在本机跑。
- **诚实的不确定性**：每个指标都有 HIGH / MEDIUM / LOW 置信度标签，置信度降级时显示原因。
- **多追踪器支持**：5 家厂商预设 + 手填后备。
- **领域专用 UI**：按小时网格 + 相位反应曲线柱，不是通用图表。
- **纯标准库**：零运行依赖，一行 `python app.py` 启动。

## 演示 / 截图

截图与 GIF 将在公开发布前补齐。本地应用展示用例选择卡、追踪器预设下拉、MEQ-19 问卷表单、7 天 SVG 时间线、按日协议表、引用块、Markdown / JSON 导出按钮。

## 快速开始

```bash
python app.py
```

打开 `http://127.0.0.1:8779`，选一个使用场景（"分析本周作息" / "计划倒班切换" / "计划跨时区出行" / "准备夏令时切换"），粘贴手填日志：

```
2026-04-25 23:30 07:30
2026-04-26 23:45 07:15
2026-04-27 23:15 07:45
2026-04-28 00:00 08:00
2026-04-29 23:30 07:30
2026-04-30 23:50 07:20
2026-05-01 23:35 07:35
```

填完 MEQ-19 问卷，点击"计算协议"即可看到多日光照协议。

无需输入的演示：

```bash
python scripts/smoke_test.py
```

会基于 16 个内置 fixture 跑一遍管线，并把样例输出写到 `sample_outputs/sample-protocol.md`。

## CLI 模式

```bash
python app.py --cli --use-case analyze_week --log mylog.txt --tracker MANUAL --out protocol.md
```

CLI 参数：

- `--use-case {analyze_week, pre_shift, pre_trip, pre_dst}`
- `--log path/to/log` — 睡眠日志文件（CSV 或手填格式）
- `--tracker {OURA, WHOOP, GARMIN, FITBIT, APPLE, MANUAL}`
- `--quiz path/to/quiz.json` — MEQ-19 短表答案（可选，默认中位）
- `--latitude 40.0`
- `--shift-direction {delay, advance}`（用于 `pre_shift`）
- `--tz-delta-hours 6.0`（用于 `pre_trip`）
- `--spring-forward`（用于 `pre_dst`）
- `--format {markdown, json}`
- `--out path/to/output`

## 输入 / 输出示例

示例输入：普通成年人，中位时型，7 晚日志。

示例输出（节选）：

```
使用场景：分析本周作息
DLMO 估算：约 20:28（置信度 HIGH，标准误 ±1.05 小时）
相位偏差：NONE 0.0 小时

| 日期       | 亮光时段      | 避光时段      | 依据                              | 置信度 |
|------------|---------------|---------------|-----------------------------------|--------|
| 2026-05-02 | 05:58-13:58   | 18:58-20:58   | 第 1 天：无需大幅调整。白天接受亮光 ... | HIGH   |
| 2026-05-03 | 05:58-13:58   | 18:58-20:58   | 第 2 天：无需大幅调整。白天接受亮光 ... | HIGH   |
| ...
```

## 使用场景

- **分析本周作息** — 看到当前昼夜相位 + 一个低强度的基线协议。
- **计划倒班切换** — 倒夜班前 5 天的相位位移计划。
- **计划跨时区出行** — 跨时区行程的出发前 + 到达后协议。
- **准备夏令时切换** — 7 天逐日 1 小时位移，避免一刀切。
- **手填日志后备** — 没有追踪器时，手敲一个日志即可。
- **再跑一次** — 上传新日志，复用之前保存的时型。
- **导出** — Markdown 或 JSON，含引用与警告。

## 它是怎么工作的

```
睡眠日志 + 时型问卷 + 光照计划
        |
        v
解析日志 -> 每日中睡时刻
        |
        v
Burgess 2003 回归估计 DLMO
（报告 +/-1.5h SE；置信度标签）
        |
        v
Kronauer L+P 振荡器前向仿真（RK4 0.05h）
基于用户计划的光照
（Forger Jewett Kronauer 1999）
        |
        v
相位差 vs 目标 -> ADVANCE / DELAY / NONE
        |
        v
光协议生成器（每日最多 1 小时位移）
基于光相位反应曲线（Khalsa 2003）
        |
        v
7 天 SVG 时间线 + 按日表 + Markdown/JSON 导出
```

## 项目结构

```
repo/
  app.py                      # HTTP 服务器 + CLI
  circadian_workbench/        # 核心包（纯 stdlib）
    models.py                 # 不可变 dataclass
    log_parser.py             # 追踪器预设 + 手填
    chronotype.py             # MEQ-19 短表
    dlmo_estimator.py         # Burgess 2003 回归
    oscillator.py             # Kronauer L+P RK4
    protocol_generator.py     # advance/delay 规则
    pipeline.py               # 编排
    svg_renderer.py           # 7 天时间线 SVG
    exporter.py               # Markdown + JSON
    presets.py                # 追踪器预设表
    light_plan.py             # 默认日出/日落
  fixtures/                   # 16 个 fixture + 5 个 CSV 样例
  static/                     # 样式（内联在 app.py）
  scripts/smoke_test.py
  tests/                      # 约 40 个测试
```

## 路线图

- V1.0（现在）：纯 stdlib 的本地 web + CLI；5 追踪器预设；16 fixture；双语 README；引用齐全。
- V1.1（接下来）：航空机组轮班手册；DSWPD 自助模板；临床可打印 PDF；社区 PR 真实学习者睡眠日志。
- V2（更远）：托管版本，端到端加密 + 可选数据保留；多语言；类似的时间生物学相邻方向（如普通话声调对应的工具）。

## 局限

- 在 18-65 岁健康成年人范围内有验证；超出此范围误差更大。
- 不做睡眠分期（REM/NREM）评分；本工具只做昼夜相位。
- 非医疗建议。临床相关请咨询睡眠专科医生。
- V1 不接追踪器实时 API；需要手动导出 CSV。
- 振荡器在平滑日志上稳定；在极不规律日志上会报告 LOW 置信度并给出警告。

## 许可证

MIT。详见 LICENSE。

## 引用

- Burgess, H. J. et al. (2003). The relationship between the dim light melatonin onset and sleep on a regular schedule in young healthy adults. J Biol Rhythms, 18, 318-322.
- Roenneberg, T. et al. (2007). Epidemiology of the human circadian clock. Sleep Med Reviews, 11, 429-438.
- Forger, D. B., Jewett, M. E., Kronauer, R. E. (1999). A simpler model of the human circadian pacemaker. J Biol Rhythms, 14, 532-537.
- Khalsa, S. B. S., Jewett, M. E., Cajochen, C., Czeisler, C. A. (2003). A phase response curve to single bright light pulses in human subjects. J Physiol, 549, 945-952.
- Horne, J. A., Ostberg, O. (1976). A self-assessment questionnaire to determine morningness-eveningness in human circadian rhythms. International Journal of Chronobiology, 4, 97-110.
