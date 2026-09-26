# Night Runs Token Analysis - 2026-09-25

Provider: wormsoft. Scope: two night windows (18:00-10:00 MSK):
N1 = 2026-09-23 18:00 -> 2026-09-24 10:00, N2 = 2026-09-24 18:00 -> 2026-09-25 10:00.

Data sources: `pi-billing-window-history.csv` (596 call rows analyzed in nights) and session JSONLs in `sessions/--c--MyProjects-1cDevTry--/`.

Prices (wormsoft/agent/high 650k/3.4M/100k; minimax-m3 900k/2M/380k; glm-5.3:NVFP4 150k/500k/50k; glm-5.3 2.8M/10M/1M; deepseek-v4-flash 300k/1M/70k; qwen3.8:27b 220k/1M/80k; glm-5.3-flash 800k/2.8M/300k (input/output/cacheRead per 1M tokens, cacheWrite=0)).

## Night N1

Window: `2026-09-23 18:00 - 2026-09-24 10:00 MSK`. Call rows: **240**, sessions: **18**, window resets: **8**.

| metric | value |
|---|---|
| input tokens | 2,990,568 |
| output tokens | 101,104 |
| cache_read tokens | 8,891,390 |
| cache_write tokens | 0 |
| cost total (u) | 15,469,130 |
| cost input part | 6,852,212 |
| cost output part | 904,709 |
| cost cache_read part | 7,712,209 |
| cache efficiency = cache_read/(input+cache_read) | 74.8% |

### By model

| model | calls | input | output | cache_read | cache_write | cost (u) | cache eff. |
|---|---:|---:|---:|---:|---:|---:|---:|
| zai/glm-5.3 | 165 | 2,328,557 | 86,994 | 7,206,846 | 0 | 14,596,746 | 75.6% |
| zai/glm-5.3-flash | 67 | 321,741 | 11,477 | 1,684,544 | 0 | 794,892 | 84.0% |
| qwen/qwen3.8:27b | 8 | 340,270 | 2,633 | 0 | 0 | 77,492 | 0.0% |

### By session

| session | calls | input | output | cache_read | cost (u) |
|---|---:|---:|---:|---:|---:|
| 2026-09-23T14-50-25 | 67 | 1,059,706 | 39,921 | 5,194,777 | 8,561,164 |
| 2026-09-23T15-03-10 | 61 | 283,905 | 10,594 | 1,545,856 | 720,544 |
| 2026-09-23T15-03-09 | 6 | 37,836 | 883 | 138,688 | 74,348 |
| 2026-09-23T18-27-15 | 17 | 167,012 | 12,732 | 380,272 | 975,226 |
| 2026-09-24T05-21-47 | 23 | 427,925 | 13,674 | 458,262 | 1,793,192 |
| 2026-09-24T05-25-02 | 20 | 238,216 | 13,720 | 622,330 | 1,426,535 |
| 2026-09-24T05-48-36 | 8 | 340,270 | 2,633 | 0 | 77,492 |
| 2026-09-24T06-13-39 | 11 | 153,804 | 1,723 | 97,544 | 545,425 |
| 2026-09-24T06-15-41 | 9 | 89,623 | 1,609 | 117,499 | 384,533 |
| 2026-09-24T06-17-23 | 18 | 192,271 | 3,615 | 336,162 | 910,671 |

## Night N2

Window: `2026-09-24 18:00 - 2026-09-25 10:00 MSK`. Call rows: **356**, sessions: **8**, window resets: **8**.

| metric | value |
|---|---|
| input tokens | 11,246,110 |
| output tokens | 173,616 |
| cache_read tokens | 19,275,445 |
| cache_write tokens | 0 |
| cost total (u) | 35,698,742 |
| cost input part | 15,598,020 |
| cost output part | 1,007,252 |
| cost cache_read part | 19,093,471 |
| cache efficiency = cache_read/(input+cache_read) | 63.2% |

### By model

| model | calls | input | output | cache_read | cache_write | cost (u) | cache eff. |
|---|---:|---:|---:|---:|---:|---:|---:|
| zai/glm-5.3 | 267 | 5,073,911 | 92,693 | 19,083,893 | 0 | 34,217,774 | 79.0% |
| qwen/qwen3.8:27b | 70 | 5,680,731 | 77,588 | 0 | 0 | 1,327,349 | 0.0% |
| deepseek-ai/deepseek-v4-flash | 12 | 450,585 | 2,132 | 0 | 0 | 137,308 | 0.0% |
| zai/glm-5.3:NVFP4 | 7 | 40,883 | 1,203 | 191,552 | 0 | 16,312 | 82.4% |

### By session

| session | calls | input | output | cache_read | cost (u) |
|---|---:|---:|---:|---:|---:|
| 2026-09-24T15-34-42 | 224 | 4,629,168 | 85,353 | 18,277,628 | 32,092,828 |
| 2026-09-24T15-36-03 | 7 | 40,883 | 1,203 | 191,552 | 16,312 |
| 2026-09-24T15-37-05 | 51 | 4,800,859 | 60,036 | 0 | 1,116,225 |
| 2026-09-24T17-44-12 | 12 | 450,585 | 2,132 | 0 | 137,308 |
| 2026-09-24T17-44-41 | 12 | 206,465 | 1,289 | 105,751 | 696,743 |
| 2026-09-24T17-44-40 | 3 | 81,519 | 328 | 0 | 18,262 |
| 2026-09-24T19-34-02 | 16 | 798,353 | 17,224 | 0 | 192,862 |
| 2026-09-24T19-46-24 | 31 | 238,278 | 6,051 | 700,514 | 1,428,202 |

## Two nights total

| metric | value |
|---|---:|
| call rows | 596 |
| input | 14,236,678 |
| output | 274,720 |
| cache_read | 28,166,835 |
| cost | 51,167,871 u |
| cache efficiency | 66.4% |

## Session JSONL analysis

### Tool calls by type (all parsed night sessions, full session)

| tool | calls |
|---|---:|
| bash | 275 |
| read | 36 |
| write | 21 |
| edit | 16 |
| Agent | 10 |
| mcp | 3 |
| get_subagent_result | 3 |
| ls | 2 |
| mcp__bsl_ls | 2 |

Same, restricted to night windows (18:00-10:00 MSK): bash=256, read=34, write=21, edit=16, Agent=9, mcp=3, get_subagent_result=3, ls=2, mcp__bsl_ls=2

### 2026-09-24T15-37-05-105Z_01a0d410-2d50-7687-ad 

- span: 09-24 18:37 - 09-24 19:04 MSK
- messages: user=1 assistant=51 toolResult=63 system=1
- usage (assistant msgs): input=4,956,825 output=60,812 cache_read=0 reasoning=42,448
- models: qwen/qwen3.8:27bx51
- tool calls: 63
- tool errors: 3
- context_edit events: 0
- system prompt size: ~91,817 chars (~27k tokens)

### 2026-09-24T15-34-42-561Z_01a0d40e-0080-7687-ad 

- span: 09-24 18:34 - 09-25 10:09 MSK
- messages: user=10 assistant=253 toolResult=225 system=1
- usage (assistant msgs): input=4,802,560 output=90,460 cache_read=19,042,501 reasoning=0
- models: zai/glm-5.3x253
- tool calls: 225
- tool errors: 22
- context_edit events: 21
- custom messages: subagent-notificationx5
- system prompt size: ~51,806 chars (~15k tokens)

### 2026-09-24T19-46-24-433Z_01a0d4f4-7030-7687-ad 

- span: 09-24 22:46 - 09-24 23:00 MSK
- messages: user=2 assistant=31 toolResult=32 system=1
- usage (assistant msgs): input=250,507 output=6,500 cache_read=724,706 reasoning=0
- models: zai/glm-5.3x31
- tool calls: 32
- tool errors: 1
- context_edit events: 0
- system prompt size: ~44,889 chars (~13k tokens)

### 2026-09-24T05-25-02-500Z_01a0d1df-d5a4-73af-91 

- span: 09-24 08:25 - 09-24 18:34 MSK
- messages: user=2 assistant=20 toolResult=26 system=1
- usage (assistant msgs): input=238,550 output=15,740 cache_read=676,410 reasoning=0
- models: zai/glm-5.3x20
- tool calls: 26
- tool errors: 3
- context_edit events: 0
- system prompt size: ~51,806 chars (~15k tokens)

### 2026-09-25T07-09-22-830Z_01a0d765-b80e-7687-ad 

- span: 09-25 10:09 - 09-25 10:34 MSK
- messages: user=2 assistant=20 toolResult=21 system=1
- usage (assistant msgs): input=208,785 output=14,174 cache_read=418,137 reasoning=0
- models: zai/glm-5.3x20
- tool calls: 22
- tool errors: 1
- context_edit events: 3
- system prompt size: ~51,746 chars (~15k tokens)

### Largest tool results (top 12, all parsed sessions)

| chars | ~tokens | tool | arguments (snippet) | session |
|---:|---:|---|---|---|
| 26,671 | 8,082 | read | C:\MyProjects\PiPack\skills\1c\form-validate\scripts\form-va.. | 2026-09-24T15-37-05 |
| 12,143 | 3,679 | read | C:/MyProjects/Комус/src/CommonForms/АварийныйРежимИСМП/Ext/F.. | 2026-09-24T15-37-05 |
| 12,100 | 3,666 | bash | cat "C:/MyProjects/TabDocLoad/scripts/arm_cont_after_reset.p.. | 2026-09-24T05-25-02 |
| 12,041 | 3,648 | read | C:\Users\r.edokov\.pi\agent\extensions\pi-billing-window\arm.. | 2026-09-25T07-09-22 |
| 11,945 | 3,619 | read | C:\MyProjects\PiPack\skills\core\token-efficient-workflow\SK.. | 2026-09-24T15-34-42 |
| 11,397 | 3,453 | bash | cd c:/MyProjects/1cDevTry && python scripts/run_snippet.py s.. | 2026-09-24T15-34-42 |
| 11,051 | 3,348 | read | C:/MyProjects/1cDevTry/scripts_tmp_build_form.py | 2026-09-24T15-37-05 |
| 9,211 | 2,791 | read | C:\MyProjects\PiPack\skills\1c\1c-cyrillic-safe-ops\SKILL.md | 2026-09-24T15-34-42 |
| 8,460 | 2,563 | bash | cd c:/MyProjects/1cDevTry && cat docs/agent-execution-plan.m.. | 2026-09-24T15-34-42 |
| 8,328 | 2,523 | read | C:\MyProjects\PiPack\skills\1c\1c-headless-capability\SKILL... | 2026-09-24T15-34-42 |
| 8,249 | 2,499 | bash | cd "C:/MyProjects/1cDevTry" && python << "EOF" # -*- coding:.. | 2026-09-24T15-37-05 |
| 7,864 | 2,383 | read | C:\MyProjects\PiPack\skills\core\img-ocr\SKILL.md | 2026-09-24T15-34-42 |

### Repeated file reads (same path read 2+ times across parsed sessions)

| path | reads | total result chars |
|---|---:|---:|
| C:/MyProjects/1cDevTry/scripts_tmp_build_form.py | 2 | 14,201 |
| odoc-summary/Roles/НейроРезюмеСогласования_ОсновнаяРоль/Ext/Rights.xml | 2 | 3,295 |
| C:/MyProjects/PiPack/skills/1c/form-validate/SKILL.md | 2 | 2,372 |
| /neurodoc-summary/CommonForms/НейроРезюмеНастройки/Ext/Form/Module.bsl | 2 | 2,102 |

Total duplicated read volume: **21,970 chars (~6k tokens)**.

Note: top CSV sessions without JSONL in this project directory (other cwd / project): 2026-09-23T14-50-25 (67 calls, N1); 2026-09-24T05-21-47 (23 calls, N1).

### Cross-check: CSV vs JSONL (main N2 session)

| source | input | output | cache_read | assistant calls |
|---|---:|---:|---:|---:|
| CSV (night windows of session) | 4,629,168 | 85,353 | 18,277,628 | 224 |
| JSONL (whole file) | 4,802,560 | 90,460 | 19,042,501 | 253 |

Difference is expected: JSONL covers the whole session (it started at 15:34 MSK, before the 18:00 night boundary) and includes reasoning tokens in output; CSV rows are limited to the night window.

## Anomalies (CSV)

### Empty calls (input=0 and output=0): 35
- `09-23 18:03:18` model=zai/glm-5.3-flash session=2026-09-23T15-03-10 note=
- `09-23 18:03:18` model=zai/glm-5.3-flash session=2026-09-23T15-03-10 note=
- `09-23 18:03:18` model=zai/glm-5.3-flash session=2026-09-23T15-03-10 note=
- `09-23 18:03:18` model=zai/glm-5.3-flash session=2026-09-23T15-03-10 note=
- `09-23 18:03:20` model=zai/glm-5.3-flash session=2026-09-23T15-03-09 note=

### Zero-output calls (output=0, input>0): 0
Wasted input tokens: **0**, cost 0 u.

### Top-10 most expensive single calls (by input+cache_read)

| # | time (MSK) | model | input | output | cache_read | cost (u) | session |
|---:|---|---|---:|---:|---:|---:|---|
| 1 | 09-25 09:42:54 | zai/glm-5.3 | 1,016 | 278 | 178,432 | 184,057 | 2026-09-24T15-34-42 |
| 2 | 09-25 09:42:29 | zai/glm-5.3 | 640 | 514 | 177,920 | 184,852 | 2026-09-24T15-34-42 |
| 3 | 09-25 09:41:49 | zai/glm-5.3 | 1,958 | 70 | 176,128 | 182,310 | 2026-09-24T15-34-42 |
| 4 | 09-25 09:40:59 | zai/glm-5.3 | 415 | 346 | 175,872 | 180,494 | 2026-09-24T15-34-42 |
| 5 | 09-25 09:40:52 | zai/glm-5.3 | 1,443 | 170 | 174,592 | 180,332 | 2026-09-24T15-34-42 |
| 6 | 09-25 09:40:02 | zai/glm-5.3 | 174,229 | 800 | 512 | 496,353 | 2026-09-24T15-34-42 |
| 7 | 09-25 08:13:56 | zai/glm-5.3 | 827 | 247 | 171,776 | 176,562 | 2026-09-24T15-34-42 |
| 8 | 09-25 08:13:31 | zai/glm-5.3 | 1,738 | 42 | 170,240 | 175,526 | 2026-09-24T15-34-42 |
| 9 | 09-25 08:13:09 | zai/glm-5.3 | 273 | 772 | 169,984 | 178,468 | 2026-09-24T15-34-42 |
| 10 | 09-25 08:12:12 | zai/glm-5.3 | 8,483 | 98 | 161,536 | 186,268 | 2026-09-24T15-34-42 |

Top-10 calls hold **4.2%** of two-night total cost (2,125,224 u of 51,167,871).

### Anomalous call windows (top rows by calls_in_window)

| time (MSK) | calls_in_window | model | session |
|---|---:|---|---|
| 09-23 18:04:47 | 127 | zai/glm-5.3-flash | 2026-09-23T15-03-10 |
| 09-23 18:04:45 | 126 | zai/glm-5.3-flash | 2026-09-23T15-03-10 |
| 09-23 18:04:45 | 125 | zai/glm-5.3-flash | 2026-09-23T15-03-10 |
| 09-23 18:04:43 | 124 | zai/glm-5.3-flash | 2026-09-23T15-03-10 |
| 09-23 18:04:42 | 123 | zai/glm-5.3-flash | 2026-09-23T15-03-10 |
| 09-23 18:04:42 | 122 | zai/glm-5.3-flash | 2026-09-23T15-03-10 |
| 09-23 18:04:40 | 121 | zai/glm-5.3-flash | 2026-09-23T15-03-10 |
| 09-23 18:04:40 | 120 | zai/glm-5.3-flash | 2026-09-23T15-03-10 |

### Post-reset context rewarming
Calls within 2 min after a window reset: **24**, their input tokens: **497,756**, cost 2,324,422 u (cache had to be rebuilt).

## Recommendations (ranked by estimated saving)

Baseline: two nights total **51,167,871 u**. Savings are rough estimates.

1. **Enable prompt caching for qwen/deepseek subagent runs** - potential saving ~4,591,064 u = 9.0% of two-night cost

   35 calls with 4,482,637 input tokens on qwen3.8:27b and deepseek-v4-flash are billed at full input price with cache_read=0 (subagent contexts never hit cache). With glm-5.3-level cache hit (~78%) the cost drops from 5,087,740 u to ~496,676 u. Action: keep subagent system prompts stable, batch subagent work into fewer longer sessions, or move these runs to a cached endpoint.

2. **Compact context on long autonomous runs** - potential saving ~1,062,612 u = 2.1% of two-night cost

   Top-10 single calls carry 2,125,224 u (4.2% of total), including one 174k-token cache-miss spike right after a window reset. These are near-window-end calls with a huge accumulated context; /compact or a fresh session after each completed sub-task halves their input side.

3. **Cut output volume on the premium model** - potential saving ~764,784 u = 1.5% of two-night cost

   Output is the most expensive component on zai/glm-5.3 (output price 10M u per 1M tokens): 1,911,960 u over two nights. Shorter answers, no echoing file contents, reduced thinking-in-output, and routing routine steps to glm-5.3-flash class models can cut output tokens by ~40%.

4. **Plan night runs around the 2-hour window** - potential saving ~697,327 u = 1.4% of two-night cost

   Each window reset forces full-price re-reading of the whole context: 24 rewarm calls cost 2,324,422 u. Schedule long night runs to fit window boundaries, pause between sub-tasks instead of idling past the reset.

5. **Stop re-reading files already seen** - potential saving ~11,638 u = 0.0% of two-night cost

   ~3 duplicate reads (~5k tokens) across night sessions. Use grep / offset+limit instead of full reads; reuse knowledge already in context. Worst-case input billing ~11,638 u (most of it is cache-hits in practice).

6. **Retry hygiene for failed calls** - potential saving ~0 u = 0.0% of two-night cost

   0 zero-output calls wasted 0 input tokens (0 u). Add timeout/error guarding so a failed call does not re-send the full context.

| # | saving (u) | % of 2-night cost |
|---:|---:|---:|
| 1 | 4,591,064 | 9.0% |
| 2 | 1,062,612 | 2.1% |
| 3 | 764,784 | 1.5% |
| 4 | 697,327 | 1.4% |
| 5 | 11,638 | 0.0% |
| 6 | 0 | 0.0% |
