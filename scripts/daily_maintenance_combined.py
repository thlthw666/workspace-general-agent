#!/usr/bin/env python3
"""
general-agent-daily-maintenance-combined.py
合并6个每日内部维护任务为一个统一报告（03:00执行）
脚本奔溃=FATAL；发现问题=报告内容，不发告警。
"""
import subprocess, json, time, re

REPORT_TIME = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
WORKSPACE = "/root/.openclaw/workspace-general-agent"

def run_cmd(cmd, timeout=300):
    start = time.time()
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True,
                           timeout=timeout, cwd=WORKSPACE)
        elapsed = round(time.time() - start, 1)
        crashed = r.returncode > 1   # exit 0/1都算正常运行
        return crashed, r.stdout.strip(), r.stderr.strip(), elapsed, r.returncode
    except subprocess.TimeoutExpired:
        return True, "", f"Timeout after {timeout}s", round(time.time()-start,1), -1
    except Exception as ex:
        return True, "", str(ex), round(time.time()-start,1), -1

def strip_ansi(text):
    return re.compile(r'\x1b\[[0-9;]*m').sub('', text)

def fmt(title, crashed, stdout, stderr, elapsed, exit_code):
    if crashed:
        return f"🚨 **{title}** — 脚本崩溃（exit={exit_code}）: {stderr[:200] or stdout[:200]}\n"
    clean = strip_ansi(stdout)
    preview = clean[:1500] + (" ..." if len(clean) > 1500 else "")
    return f"ℹ️ **{title}** (`{elapsed}s`, exit={exit_code})\n{preview}\n"

results = {}

print("🔧 开始每日系统维护巡检...", flush=True)

# 1
crash1, out1, err1, t1, ec1 = run_cmd(
    f"python3 {WORKSPACE}/scripts/memory_lifecycle_maintenance.py --archive-days 30")
results["ml"] = (crash1, out1, err1, t1, ec1)
print(f"  ml: {'CRASH' if crash1 else 'OK'} ({t1}s)", flush=True)

# 2 fix-engine
crash2a, out2a, err2a, t2a, ec2a = run_cmd(
    "python3 /root/.openclaw/shared-memory/fix-engine/fix_engine.py scan")
crash2b, out2b, err2b, t2b, ec2b = run_cmd(
    "python3 /root/.openclaw/shared-memory/fix-engine/fix_engine.py analyze")
crash2c, out2c, err2c, t2c, ec2c = run_cmd(
    "python3 /root/.openclaw/shared-memory/fix-engine/fix_engine.py sync")
crash2 = crash2a or crash2b or crash2c
out2 = (f"[scan] {out2a[:200]} | [analyze] {out2b[:200]} | "
         f"[sync] {'ok' if not crash2c and ec2c==0 else f'exit={ec2c}'}")
results["fix"] = (crash2, out2, err2a or err2b, max(t2a,t2b,t2c), max(ec2a,ec2b,ec2c))
print(f"  fix: {'CRASH' if crash2 else 'OK'} ({max(t2a,t2b,t2c):.1f}s)", flush=True)

# 3 skill-graph
crash3a, out3a, err3a, t3a, ec3a = run_cmd(
    "bash /root/.openclaw/skills/skill-graph-auditor/auditor.sh")
crash3b, out3b, err3b, t3b, ec3b = run_cmd(
    "bash /root/.openclaw/skills/skill-graph-auditor/validator.sh")
crash3 = crash3a or crash3b
out3 = f"[auditor] {strip_ansi(out3a)[:400]} | [validator] {strip_ansi(out3b)[:400]}"
results["sg"] = (crash3, out3, err3a or err3b, max(t3a,t3b), max(ec3a,ec3b))
print(f"  sg: {'CRASH' if crash3 else 'OK'} ({max(t3a,t3b):.1f}s)", flush=True)

# 4 memory-evolution
crash4, out4, err4, t4, ec4 = run_cmd(
    f"python3 {WORKSPACE}/scripts/memory_evolution_autopilot_v2.py")
results["me"] = (crash4, out4, err4, t4, ec4)
print(f"  me: {'CRASH' if crash4 else 'OK'} ({t4}s)", flush=True)

# 5 shared-soul guard
crash5, out5, err5, t5, ec5 = run_cmd(
    f"python3 {WORKSPACE}/scripts/shared_soul_guard.py "
    "--strict --autofix-missing-fields --emit-tickets "
    f"--report {WORKSPACE}/logs/shared-soul-guard.json "
    f"--tickets-json {WORKSPACE}/tasks/shared-soul-fix-tickets.json "
    f"--tickets-md {WORKSPACE}/tasks/shared-soul-fix-tickets.md")
# 解析报告
try:
    gr = json.load(open(f"{WORKSPACE}/logs/shared-soul-guard.json"))
    gj = json.load(open(f"{WORKSPACE}/tasks/shared-soul-fix-tickets.json"))
    issues = gr.get("issues", [])
    tickets = gj.get("tickets", [])
    err_issues = [x for x in issues if x.get("severity") == "error"]
    ss_out = (f"issues:{len(issues)} (ERROR:{len(err_issues)}) "
               f"tickets:{len(tickets)}")
except:
    ss_out = out5[:400] or "无法解析"
results["ss"] = (crash5, ss_out, err5, t5, ec5)
print(f"  ss: {'CRASH' if crash5 else 'OK'} ({t5}s) {ss_out[:80]}", flush=True)

# ── 生成报告 ────────────────────────────────────────────────
crashed_keys = [k for k,(c,*_) in results.items() if c]
run_keys = [k for k,(c,*_) in results.items() if not c]

def lbl(k):
    return {"ml":"① 分层记忆维护","fix":"② FIX Engine扫描",
            "sg":"③ 技能图谱体检","me":"④ 记忆进化写回","ss":"⑤ SOUL完整性守卫"}[k]

sections = [fmt(lbl(k), c, o, e, t, ec) for k,(c,o,e,t,ec) in results.items()]

if not crashed_keys:
    status = "✅ 全部正常" if len(run_keys)==len(results) else f"⚠️ {len(run_keys)}项运行"
else:
    status = f"🚨 {len(crashed_keys)}项崩溃"

report = f"""🔧 **每日系统健康报告** | {REPORT_TIME} (CST)
{'='*36}
{status}

{''.join(sections)}
---
_由 general-agent 每日 03:00 自动生成_"""

# 备份
backup = f"{WORKSPACE}/reports/daily-maintenance-{time.strftime('%Y-%m-%d')}.md"
try:
    with open(backup, "w") as f:
        f.write(report)
    print(f"备份: {backup}")
except Exception as ex:
    print(f"备份失败: {ex}")

print("\n--- REPORT_START ---")
print(report)
print("--- REPORT_END ---")
