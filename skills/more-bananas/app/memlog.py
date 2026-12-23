#!/usr/bin/env python3
"""more-bananas, a Mac memory monitor: run once a minute (by launchd). Each run appends one reading to ~/memlog/*.csv
and rebuilds ~/memlog/memory-report.html (linked from the Desktop).

Reads macOS memory figures (sysctl, vm_stat, ps); sends nothing anywhere. Settings: ~/memlog/config.json.
"""
import collections
import datetime as dt
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HOME = os.path.expanduser("~/memlog")
LOG = os.path.join(HOME, "mem.csv")              # time, RAM used GB, swap GB, Claude GB, Chrome GB, Claude sessions
APPS = os.path.join(HOME, "apps.csv")            # time, app group, GB
LIVE = os.path.join(HOME, "live.csv")            # time, MB/min to disk, MB/min back, compressor GB, wired GB, compressed GB
OUT = os.path.join(HOME, "memory-report.html")   # background jobs may not write to ~/Desktop; a Desktop link points here
sys.path.insert(0, HOME)
from storage_history import derive_rates, import_cleanup_receipt, record_volume

try:
    cfg = json.load(open(os.path.join(HOME, "config.json")))
except Exception:
    cfg = {}


def sh(*a):
    return subprocess.check_output(a, text=True)


# ---------- take one reading ----------
TOTAL_GB = int(sh("sysctl", "-n", "hw.memsize")) / 2**30
swap = float(sh("sysctl", "-n", "vm.swapusage").split()[5].rstrip("M")) / 1024
free_pct = int(sh("sysctl", "-n", "kern.memorystatus_level"))
# Match executable paths, not command arguments: simulator apps and runtime
# services can otherwise look like Safari, system processes or developer tools.
def is_ios_simulator(command):
    return command.startswith((
        "/Library/Developer/CoreSimulator/",
        "/Library/Developer/PrivateFrameworks/CoreSimulator.framework/",
        os.path.expanduser("~/Library/Developer/CoreSimulator/"),
    )) or (command.startswith("/Applications/Xcode") and
           ("/Library/Developer/CoreSimulator/" in command.split(" --", 1)[0] or
            ".simruntime/Contents/Resources/RuntimeRoot/" in command.split(" --", 1)[0]))


GROUPS = [  # first match wins; order matters
    ("iOS simulator", is_ios_simulator),
    ("Claude Code sessions", lambda c: "/claude-code/" in c or c.split()[0] == "claude" or c.split()[0].endswith("/claude")),
    ("Claude desktop app", lambda c: "/Claude.app/" in c),
    ("Browsers Claude drives", lambda c: False),  # set below: Chrome started by Playwright and other test tools
    ("Chrome (incl. Meet)", lambda c: "Google Chrome" in c),
    ("Slack", lambda c: "/Slack.app/" in c),
    ("Safari", lambda c: "Safari" in c or "WebKit" in c),
    ("Zoom / Teams", lambda c: "zoom.us" in c or "Microsoft Teams" in c),
    ("Tools Claude starts", lambda c: any(k in c for k in ("node", "npm", "npx", "python", "Python", "pytest", "uv", "playwright", "gcloud", "bq ", "git", "Chromium", "chrome-headless"))),
    ("Security software", lambda c: any(k in c for k in ("crowdstrike", "Netskope", "falcon", "SentinelOne", "Jamf"))),
    ("Google Drive", lambda c: "Google Drive" in c),
    ("macOS system", lambda c: c.startswith(("/System/", "/usr/", "/sbin/", "/Library/Apple"))),
]
claude = chrome = 0.0
terms, by_group, sessions = 0, {}, []
grp = {}  # pid -> app group, reused below to split the processor load by app
procs = {}
pcpu = {}  # pid -> % of one core, for the processor share of each Claude tool
for line in sh("ps", "-axo", "pid=,ppid=,rss=,%cpu=,command=").splitlines():
    parts = line.strip().split(None, 4)
    if len(parts) == 5:
        procs[parts[0]] = [parts[1], parts[2], parts[4]]
        pcpu[parts[0]] = float(parts[3]) if parts[3].replace(".", "", 1).isdigit() else 0.0
# Only a Codex executable is evidence for descendant attribution. Desktop
# app infrastructure is shared with ChatGPT, so it has its own honest label.
def codex_class(pid):
    def is_executable(command, path):
        return command == path or command.startswith(path + " ")

    def is_codex_cli(command):
        first = command.split(None, 1)[0] if command else ""
        return (first == "codex" or first.endswith("/codex")
                or is_executable(command, "/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex"))

    command = procs[pid][2]
    shared_paths = ("/Applications/ChatGPT.app/Contents/MacOS/ChatGPT",
                    "/Applications/Codex.app/Contents/MacOS/Codex")
    if (any(is_executable(command, p) for p in shared_paths)
            or command.startswith("/Applications/ChatGPT.app/Contents/Frameworks/Codex Framework.framework/")):
        return "ChatGPT and Codex shared app"
    seen = set()
    current = pid
    while current in procs and current not in seen:
        seen.add(current)
        if is_codex_cli(procs[current][2]):
            return "Codex processes" if current == pid else "Tools started by Codex"
        current = procs[current][0]
    return None


AUTOMATION = ("--disable-field-trial-config", "--remote-debugging", "--headless", "--enable-automation")


def chrome_root(pid):  # the top Chrome process this one belongs to
    while procs.get(procs[pid][0], ("", "", ""))[2].find("Google Chrome") >= 0:
        pid = procs[pid][0]
    return procs[pid][2]


for pid, (_ppid, rss, cmd) in procs.items():
    gb = int(rss) / 2**20
    g = codex_class(pid) or next((name for name, test in GROUPS if test(cmd)), "Other apps")
    if g == "Chrome (incl. Meet)" and any(k in chrome_root(pid) for k in AUTOMATION):
        g = "Browsers Claude drives"
    grp[pid] = g
    by_group[g] = by_group.get(g, 0) + gb
    if g == "Chrome (incl. Meet)":
        chrome += gb
    elif g in ("Claude Code sessions", "Tools Claude starts", "Browsers Claude drives"):
        claude += gb
    if g == "Claude Code sessions" and "Helper" not in cmd and ("/MacOS/claude " in cmd or cmd.split()[0] == "claude" or cmd.split()[0].endswith("/claude")):
        terms += 1
        sessions.append((pid, gb))

# What each Claude tool or Claude-driven browser is, and which session started it.
TOOLS = os.path.join(HOME, "tools.csv")          # time, session folder, job, GB
TOOLCPU = os.path.join(HOME, "tools_cpu.csv")    # time, session folder, job, % of all cores
sess_pids = {p_ for p_, _ in sessions}


def job_name(pid):  # the script or tool behind a process, looking up through its parents
    for _ in range(12):
        if pid not in procs or pid in sess_pids:
            break
        cmd = procs[pid][2]
        words = cmd.split()
        mcp = next((w for w in words if "mcp" in w.lower() and "/MacOS/" not in w), None)
        if mcp:
            mcp = mcp.split("@latest")[0]
            return "MCP server: " + (os.path.basename(mcp) if mcp.startswith("/") else mcp.lstrip("@"))
        script = next((w for w in words[1:] if w.endswith((".py", ".js", ".mjs", ".ts", ".sh"))
                       and not any(k in w for k in ("/site-packages/", "node_modules", "/.cache/"))), None)
        if script:
            return os.path.basename(script)
        first = os.path.basename(words[0])
        if first in ("gcloud", "bq", "git", "gh", "pytest", "uv", "npm", "npx"):
            return first + (" " + words[1] if len(words) > 1 and not words[1].startswith("-") else "")
        pid = procs[pid][0]
    return "other tool"


def owner(pid):  # the Claude Code session above this process, if any
    for _ in range(40):
        if pid in sess_pids:
            return pid
        if pid not in procs:
            return None
        pid = procs[pid][0]


jobs, jobs_cpu = {}, {}
for pid, (_ppid, rss, cmd) in procs.items():
    if codex_class(pid):
        continue  # Codex resources have their own groups, not Claude tool rows.
    g = next((name for name, test in GROUPS if test(cmd)), "")
    if g == "Chrome (incl. Meet)" and any(k in chrome_root(pid) for k in AUTOMATION):
        root = pid
        while "Google Chrome" in procs.get(procs[root][0], ("", "", ""))[2]:
            root = procs[root][0]
        name = "Chrome opened by " + job_name(procs[root][0])
    elif g == "Tools Claude starts":
        name = job_name(pid)
    else:
        continue
    key = (owner(pid), name)
    jobs[key] = jobs.get(key, 0) + int(rss) / 2**20
    jobs_cpu[key] = jobs_cpu.get(key, 0) + pcpu.get(pid, 0)

# Which folder each Claude Code session works in, so its buddy can be named.
folders = {}
if sessions:
    try:
        pid = None
        for l in sh("lsof", "-a", "-d", "cwd", "-Fpn", "-p", ",".join(p for p, _ in sessions)).splitlines():
            if l[:1] == "p":
                pid = l[1:]
            elif l[:1] == "n" and pid:
                folders[pid] = l[1:]
    except subprocess.CalledProcessError:
        pass


def short(path):
    if "/.claude/worktrees/" in path:
        return path.split("/.claude/worktrees/")[1]
    return os.path.basename(path.rstrip("/")) or path


stamp = time.strftime("%Y-%m-%d %H:%M")
used = TOTAL_GB * (100 - free_pct) / 100
with open(APPS, "a") as f:
    for g, gb in by_group.items():
        f.write(f"{stamp},{g},{gb:.3f}\n")
with open(TOOLS, "a") as f:
    for (o, name), gb_ in jobs.items():
        if gb_ >= 0.02:
            f.write(f"{stamp},{short(folders.get(o, '')) if o else 'no Claude session'},{name.replace(',', ' ')},{gb_:.3f}\n")
ncores = os.cpu_count() or 1
with open(TOOLCPU, "a") as f:
    for (o, name), pc in jobs_cpu.items():
        if pc / ncores >= 0.2:
            f.write(f"{stamp},{short(folders.get(o, '')) if o else 'no Claude session'},{name.replace(',', ' ')},{pc / ncores:.1f}\n")
with open(LOG, "a") as f:
    f.write(f"{stamp},{used:.2f},{swap:.2f},{claude:.2f},{chrome:.2f},{terms}\n")

# Processor load: share of all cores busy right now, and the 1-minute load average.
CPU = os.path.join(HOME, "cpu.csv")              # time, % of all cores busy, 1-minute load average, cores
cores = int(sh("sysctl", "-n", "hw.ncpu"))
# Each app group's share of all cores, so the page can say which apps are keeping the processors busy right now.
cpu_by_group = {}
for line in sh("ps", "-axo", "pid=,%cpu=").splitlines():
    p_ = line.split()
    if len(p_) == 2:
        g_ = grp.get(p_[0], "Other apps"); cpu_by_group[g_] = cpu_by_group.get(g_, 0) + float(p_[1]) / cores
cpu_pct = sum(cpu_by_group.values())
load1 = float(sh("sysctl", "-n", "vm.loadavg").split()[1])
with open(CPU, "a") as f:
    f.write(f"{stamp},{min(cpu_pct, 100):.1f},{load1:.2f},{cores}\n")

# Live swapping: how much macOS wrote to / read from disk since the last run.
vm = sh("vm_stat")
page = int(re.search(r"page size of (\d+)", vm).group(1))
cnt = {k: int(v) for k, v in re.findall(r'^"?([A-Za-z ]+?)"?:\s+(\d+)\.', vm, re.M)}
state_p = os.path.join(HOME, "last.json")
try:
    prev = json.load(open(state_p))
except Exception:
    prev = None
comp_gb = cnt["Pages occupied by compressor"] * page / 2**30
squeezed_gb = cnt["Pages stored in compressor"] * page / 2**30
wired_gb = cnt["Pages wired down"] * page / 2**30
# ---------- heat, and the other things that make a Mac hot, loud or slow (all readable without admin rights) ----------
HEAT = os.path.join(HOME, "heat.csv")        # time, thermal state, fan rpm, fan max rpm, hottest chip sensor C, graphics % busy
IO = os.path.join(HOME, "io.csv")            # time, disk read, disk write, network in, network out (MB per minute)
APPCPU = os.path.join(HOME, "cpu_apps.csv")  # time, app group, % of all cores it kept busy


def try_sh(*a):  # like sh(), but a missing tool or a slow answer gives "" instead of stopping the reading
    try:
        return subprocess.run(a, capture_output=True, text=True, timeout=10).stdout
    except Exception:
        return ""


heat_state, fan_rpm, fan_max, chip_c = "", -1, -1, -1.0
heat_bin = os.path.join(HOME, "heat")        # built from heat.swift by install.sh; absent if swiftc was not available
if os.access(heat_bin, os.X_OK):
    hp_ = try_sh(heat_bin).strip().split(",")
    if len(hp_) == 4:
        heat_state, fan_rpm, fan_max, chip_c = hp_[0], int(hp_[1]), int(hp_[2]), float(hp_[3])
gm_ = re.search(r'"Device Utilization %"=(\d+)', try_sh("ioreg", "-r", "-d", "1", "-c", "IOAccelerator"))
gpu_pct = float(gm_.group(1)) if gm_ else -1.0
st_ = try_sh("ioreg", "-c", "IOBlockStorageDriver", "-r", "-k", "Statistics", "-d", "1")
reads_ = re.findall(r'"Bytes \(Read\)"=(\d+)', st_)
writes_ = re.findall(r'"Bytes \(Write\)"=(\d+)', st_)
net_ = try_sh("netstat", "-ib")
io_now = {"disk_r": sum(map(int, reads_)) if reads_ else None,
          "disk_w": sum(map(int, writes_)) if writes_ else None,
          "net_i": 0 if net_ else None, "net_o": 0 if net_ else None}
for l_ in net_.splitlines()[1:]:   # one <Link> row per interface; byte columns counted from the end
    f_ = l_.split()
    if len(f_) >= 10 and f_[2].startswith("<Link") and not f_[0].startswith("lo"):
        io_now["net_i"] += int(f_[-5]); io_now["net_o"] += int(f_[-2])


_boot = int(re.search(r"sec = (\d+)", sh("sysctl", "-n", "kern.boottime")).group(1))
sample_epoch = time.time()
snapshot = {"epoch": sample_epoch, "boot": str(_boot), "counters": {
    "swap_out": cnt["Swapouts"] * page, "swap_in": cnt["Swapins"] * page, **io_now}}
interval = derive_rates(prev, snapshot)
out_mb, in_mb = interval["rates"]["swap_out"], interval["rates"]["swap_in"]
io_rates = [interval["rates"][k] for k in ("disk_r", "disk_w", "net_i", "net_o")]
def rate_text(value):
    return "" if value is None else f"{value:.1f}"
with open(HEAT, "a") as f:
    f.write(f"{stamp},{heat_state},{fan_rpm},{fan_max},{chip_c:.1f},{gpu_pct:.0f}\n")
with open(IO, "a") as f:
    f.write(stamp + "," + ",".join(rate_text(x) for x in io_rates) + "\n")
with open(APPCPU, "a") as f:
    for g_, x_ in sorted(cpu_by_group.items(), key=lambda kv: -kv[1]):
        if x_ >= 0.5:
            f.write(f"{stamp},{g_},{x_:.1f}\n")
fd_, tmp_ = tempfile.mkstemp(prefix='.last-', dir=HOME)
try:
    with os.fdopen(fd_, 'w') as state_:
        json.dump(snapshot, state_)
    os.replace(tmp_, state_p)
finally:
    if os.path.exists(tmp_):
        os.unlink(tmp_)
with open(os.path.join(HOME, 'intervals.jsonl'), 'a') as f:
    f.write(json.dumps({'at': dt.datetime.fromtimestamp(sample_epoch, dt.timezone.utc).isoformat(),
                        'start_epoch': prev.get('epoch') if isinstance(prev, dict) else None,
                        'end_epoch': sample_epoch, 'boot': snapshot['boot'],
                        'reason': interval['reason'], 'counters': interval['reasons']}, separators=(',', ':')) + '\n')
with open(LIVE, "a") as f:
    f.write(f"{stamp},{rate_text(out_mb)},{rate_text(in_mb)},{comp_gb:.2f},{wired_gb:.2f},{squeezed_gb:.2f}\n")
try:
    record_volume(HOME, '/System/Volumes/Data', snapshot['boot'], sample_epoch)
except OSError as exc:
    print(f'Could not record Data-volume history: {exc}', file=sys.stderr)
receipt_paths = cfg.get('cleanup_receipts', [])
for receipt_path in receipt_paths if isinstance(receipt_paths, list) else []:
    try:
        import_cleanup_receipt(receipt_path, os.path.join(HOME, 'cleanup-events.jsonl'))
    except (OSError, ValueError, TypeError) as exc:
        print(f'Cleanup receipt not imported: {exc}', file=sys.stderr)

# ---------- what the page needs ----------
def page_data(home):
    """Everything the page reads from the per-minute logs in `home`. None if it holds less than an hour of readings."""
    log, live, apps_p = os.path.join(home, "mem.csv"), os.path.join(home, "live.csv"), os.path.join(home, "apps.csv")
    if os.path.exists(log):
        with open(log) as source:
            allrows = [l.strip().split(",") for l in source if l.count(",") == 5]
    else:
        allrows = []
    if len(allrows) < 60:
        return None
    first_reading = allrows[0][0]
    rows = allrows[-60 * 24 * 31:]  # last 31 days: the Today tab can show up to 30
    T = [r[0] for r in rows]
    U, S = [float(r[1]) for r in rows], [float(r[2]) for r in rows]
    N = [int(r[5]) for r in rows]
    need = [U[i] + S[i] for i in range(len(rows))]
    pk = max(range(len(rows)), key=lambda i: need[i])
    if os.path.exists(live):
        with open(live) as source:
            lv = [l.strip().split(",") for l in source if l.count(",") == 5][-60 * 24 * 31:]
    else:
        lv = []
    lv = [r for r in lv if r[1]]
    LO, LT = [float(r[1]) for r in lv], [r[0] for r in lv]
    lpk = max(range(len(lv)), key=lambda i: LO[i]) if lv else None
    apps = {}
    for l in open(apps_p) if os.path.exists(apps_p) else ():
        if l.count(",") >= 2:
            t, g, gb = l.rstrip("\n").rsplit(",", 2)
            apps.setdefault(t, {})[g] = float(gb)
    peak_d = apps.get(T[pk], {})
    # History: most Claude Code sessions open at once per day (from the session transcripts, rebuilt hourly),
    # and the measured peak per day.
    day_sess = collections.defaultdict(lambda: (0, ""))
    hs = os.path.join(home, "history_sessions.csv")
    if os.path.exists(hs):
        for l in open(hs):
            h, n, _ = l.strip().split(",")
            if int(n) > day_sess[h[:10]][0]:
                day_sess[h[:10]] = (int(n), h[11:])
    day_sess = dict(day_sess)
    day_mem = {}
    for r in allrows:
        v_ = float(r[1]) + float(r[2])
        if v_ > day_mem.get(r[0][:10], (0, ""))[0]:
            day_mem[r[0][:10]] = (v_, r[0][11:])
    first = min([*day_sess, *day_mem])
    d0 = dt.date.fromisoformat(first)
    days = [(d0 + dt.timedelta(n)).isoformat() for n in range((dt.date.today() - d0).days + 1)]
    return dict(LOG=log, allrows=allrows, first_reading=first_reading, rows=rows, T=T, U=U, S=S, N=N, need=need, pk=pk,
                lv=lv, LO=LO, LT=LT, lpk=lpk, apps=apps, peak_d=peak_d, day_sess=day_sess, day_mem=day_mem, first=first, days=days)


def waiting_page(done, need=60):
    """What the page shows during the first hour, before there is enough to say anything."""
    left = max(1, need - done)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta http-equiv="refresh" content="60">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Memory Monitor: {done} of {need} readings</title>
<style>:root{{color-scheme:light dark}}body{{font:18px/1.5 -apple-system,sans-serif;display:grid;place-items:center;min-height:90vh;margin:0;padding:0 24px}}
main{{max-width:30em}}progress{{width:100%;height:18px;accent-color:#f5b92e}}</style></head><body><main>
<h1>Measuring your Mac</h1><progress max="{need}" value="{done}"></progress>
<p><b>{done} of {need} readings.</b> It takes one a minute, so your page appears in about {left} minute{"" if left == 1 else "s"} of the Mac being awake.</p>
<p>Leave this open or come back later: it refreshes by itself. For advice on what to buy, give it a normal working week.</p>
</main></body></html>"""


hs = os.path.join(HOME, "history_sessions.csv")
if not os.path.exists(hs) or time.strftime("%M") == "00":
    subprocess.run([sys.executable, os.path.join(HOME, "backfill_sessions.py")], capture_output=True)
_data = page_data(HOME)
if _data is None:
    with open(LOG) as f:
        _done = sum(l.count(",") == 5 for l in f)
    with open(OUT + ".tmp", "w") as f:
        f.write(waiting_page(_done))
    os.replace(OUT + ".tmp", OUT)
    sys.exit(0)
globals().update(_data)
mood, word, tone = (("unknown", "swap rate unavailable", "#8793a9") if out_mb is None else
                    ("calm", "calm", "#34d399") if out_mb < 5 else
                    ("tight", "swapping a little", "#fbbf24") if out_mb < 100 else
                    ("over", "swapping hard", "#fb7185"))
if mood == "calm" and load1 > cores:  # memory is calm but the processors have more work than cores: amber, not green
    tone = "#fbbf24"
mouth = {"calm": "M12 21 Q16 25 20 21", "tight": "M12 22 L20 22", "over": "M12 23 Q16 19 20 23", "unknown": "M12 22 L20 22"}[mood]
fav = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect x="2" y="2" width="28" height="28" rx="9" fill="{tone.replace("#", "%23")}"/>'
       f'<circle cx="12" cy="14" r="2" fill="%23fff"/><circle cx="20" cy="14" r="2" fill="%23fff"/>'
       f'<path d="{mouth}" stroke="%23fff" stroke-width="1.8" fill="none" stroke-linecap="round"/></svg>')
now_d = apps.get(stamp, by_group)
sess = sorted(sessions, key=lambda x: -x[1])

# The default page includes all recorded hours. A separate working-hours page is built from
# filtered readings; work_hours and work_days in config.json can change that filter.
WORK_H = cfg.get("work_hours", [9, 19])
WORK_D = set(cfg.get("work_days", [0, 1, 2, 3, 4]))     # Monday is 0
_wd = {}
def at_work(t):
    d = t[:10]
    if d not in _wd:
        try:
            _wd[d] = dt.date.fromisoformat(d).weekday() in WORK_D
        except ValueError:
            _wd[d] = False
    return _wd[d] and len(t) >= 13 and t[11:13].isdigit() and WORK_H[0] <= int(t[11:13]) < WORK_H[1]
WDIR = os.path.join(HOME, ".workhours")
os.makedirs(WDIR, exist_ok=True)
for name in ("mem.csv", "apps.csv", "live.csv", "cpu.csv", "cpu_apps.csv", "tools_cpu.csv", "heat.csv", "io.csv", "tools.csv", "history_sessions.csv"):
    src = os.path.join(HOME, name)
    if os.path.exists(src):
        with open(src) as fi, open(os.path.join(WDIR, name + ".tmp"), "w") as fo:
            fo.writelines(l for l in fi if at_work(l[:16]))
        os.replace(os.path.join(WDIR, name + ".tmp"), os.path.join(WDIR, name))
if not os.path.exists(os.path.join(WDIR, "icon")) and os.path.isdir(os.path.join(HOME, "icon")):
    os.symlink(os.path.join(HOME, "icon"), os.path.join(WDIR, "icon"))
_h0, _h1 = WORK_H
def _hr(h):
    return "noon" if h == 12 else "midnight" if h in (0, 24) else f"{h % 12}{'am' if h < 12 else 'pm'}"
_dn = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
_ds = sorted(WORK_D)
work_txt = (f"{_dn[_ds[0]]} to {_dn[_ds[-1]]}" if _ds == list(range(_ds[0], _ds[-1] + 1)) else ", ".join(_dn[d] for d in _ds)) + f", {_hr(_h0)} to {_hr(_h1)}"
swapped_total_gb = cnt["Swapouts"] * page / 2**30
_h = (time.time() - _boot) / 3600
uptime_txt = f"{_h / 24:.1f} days since the last restart" if _h >= 48 else f"{_h:.0f} hours since the last restart"

from report import render  # noqa: E402
from buddy import theme    # noqa: E402

# One buddy per app group and per Claude Code session, with its memory and its share of all the processors.
crowd = [{"name": g, "gb": round(gb, 2), "cpu": round(cpu_by_group.get(g, 0), 1), "kind": "app"} for g, gb in sorted(now_d.items(), key=lambda kv: -kv[1])
         if g != "Claude Code sessions" and (gb >= 0.1 or cpu_by_group.get(g, 0) >= 1)]
crowd += [{"name": short(folders.get(p_, "unknown folder")), "gb": round(gb, 2), "cpu": round(pcpu.get(p_, 0) / ncores, 1), "kind": "claude"} for p_, gb in sess]
OUT_ALL = os.path.join(HOME, "memory-report-all.html")  # retain existing bookmarks
OUT_WORK = os.path.join(HOME, "memory-report-work.html")
wdata = page_data(WDIR)
ctx = dict(locals())
ctx.update(storage_home=HOME, hours="all", hours_txt="every hour the Mac was on", other_ok=wdata is not None,
           here=OUT, other=OUT_WORK, hrs=list(range(24)), wds=list(range(7)))
pages = [(OUT, ctx), (OUT_ALL, dict(ctx, here=OUT_ALL))]
if wdata:
    wctx = dict(ctx, **wdata)
    wctx.update(HOME=WDIR, hours="work", hours_txt=work_txt, here=OUT_WORK, other=OUT,
                hrs=list(range(_h0, _h1)), wds=_ds, days=[d for d in wdata["days"] if dt.date.fromisoformat(d).weekday() in WORK_D])
    pages.append((OUT_WORK, wctx))
LUMPED = ("Tools Claude starts", "Browsers Claude drives", "Tools started by Codex")


def crowd_for(c_):
    """The yard's buddies, with Claude's and Codex's tools one buddy per kind (as report.py split them this minute)."""
    split = c_.get("yard_split")
    if split is None:
        return crowd
    tools_ = [{"name": g, "gb": x["gb"], "cpu": x["cpu"], "kind": "tool"} for g, x in split.items() if x["gb"] >= 0.1 or x["cpu"] >= 1]
    return sorted([b for b in crowd if b["name"] not in LUMPED] + tools_, key=lambda b: (b["kind"] == "claude", -b["gb"]))


for out_, c_ in pages:
    page_ = render(c_)
    html_page = theme(page_, mood, crowd_for(c_), c_.get("yard_measure", "mem"))
    open(out_ + ".tmp", "w").write(html_page)
    os.replace(out_ + ".tmp", out_)

# Optional: copy readings and page to Google Drive every 15 minutes, in case this Mac will not start.
if cfg.get("drive_backup"):
    drives = glob.glob(os.path.expanduser("~/Library/CloudStorage/GoogleDrive-*/My Drive"))
    if drives and (int(time.strftime("%M")) % 15 == 0 or not os.path.isdir(os.path.join(drives[0], "Memory Monitor"))):
        dest = os.path.join(drives[0], "Memory Monitor")
        os.makedirs(dest, exist_ok=True)
        for name in ("mem.csv", "apps.csv", "live.csv", "cpu.csv", "cpu_apps.csv", "tools_cpu.csv", "heat.csv", "io.csv", "tools.csv", "history_sessions.csv", "storage.jsonl", "intervals.jsonl", "cleanup-events.jsonl", "memory-report.html", "memory-report-all.html", "memory-report-work.html", "config.json"):
            if os.path.exists(os.path.join(HOME, name)):
                shutil.copy2(os.path.join(HOME, name), dest)
