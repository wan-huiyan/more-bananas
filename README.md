<p align="center">
  <img src="docs/buddy.svg" width="140" alt="The banana buddy mascot"/>
</p>

<h1 align="center">more-bananas 🍌</h1>
<p align="center"><em>Is your Mac too small for your work? Measure it, minute by minute, then buy the right amount of RAM.</em></p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/github/license/wan-huiyan/more-bananas" alt="license"/></a>
  <a href="https://github.com/wan-huiyan/more-bananas/commits"><img src="https://img.shields.io/github/last-commit/wan-huiyan/more-bananas" alt="last commit"/></a>
  <img src="https://img.shields.io/badge/macOS-only-lightgrey" alt="macOS only"/>
  <img src="https://img.shields.io/badge/python-3.9%2B-blue" alt="python 3.9+"/>
  <a href="https://claude.com/claude-code"><img src="https://img.shields.io/badge/Claude_Code-skill-orange" alt="Claude Code skill"/></a>
</p>

> **A tiny background job records what your Mac is really holding every minute (every app, every Claude Code session, and the hidden browsers and scripts those sessions start) and turns it into a cute, self-updating page that tells you how much memory your next laptop needs.**

<p align="center">
  <img src="docs/demo/tour.gif" width="860" alt="A recording of the page in use: clicking through what to buy, memory and processors (hovering along the chart), hot and slow, busy times by day and by hour, and what uses the Mac, switching the podium between memory and processors"/>
  <br/><sub>Five of the six tabs, each fitting one laptop screen: what to buy, memory and processors minute by minute, hot and slow, busy times, and what uses the Mac. The first tab is the answer: on the author's 16 GB work laptop, 16 GB was enough in only 67% of minutes, the budget pick is 32 GB, and 48 GB covers the busiest minute (33.9 GB) with a quarter to spare. Real readings, project names replaced.</sub>
</p>

## Why it exists

"Get more RAM" is usually a guess: someone counts browser tabs, or the number of AI coding sessions they *think* they run, and picks a size. Then the laptop stalls on the one afternoon it matters, mid client call.

This measures instead. It reads macOS's own memory figures once a minute, keeps them on your Mac, and answers three questions on one page: **how much memory does my work actually need, when does it run out, and what is using it?** If you run Claude Code, it also shows the cost you can't see: each session can start Playwright test browsers, plug-in servers and scripts, and those add up.

## What you get

| | Feature | The specifics |
|---|---|---|
| 🎯 | **A measured recommendation, explained** | Busiest minute ever recorded × 1.25, rounded up to a size Macs are sold in, and the buddy walks you through how it got there, step by step. Plus a budget pick (smallest size that covered 99% of working minutes), a first-guess chip (fewest cores that would have kept up 9 working minutes in 10) and storage (current use × 1.5). Updates itself every minute. |
| 🚦 | **What held it up** | Every minute is labelled by what slowed the Mac: processors (more work waiting than the cores can run), memory (100 MB a minute or more pushed to disk), both, or heat (macOS slowing the chip to cool it). One colour key on What to buy, Memory & processors and Busy times, and the bigger cause is listed first. |
| 🕘 | **All hours, or working hours only** | The page opens on every hour the Mac was on. One switch at the bottom of every tab, the recommendation included, counts only Monday to Friday, 9am to 7pm instead (change it in `config.json`). Time the Mac is off or asleep is never counted. |
| 📊 | **"Would it have fitted?" ladders** | For 16 / 24 / 32 / 36 / 48 / 64 GB: the share of your working minutes (7am to midnight) each size would have handled. The same for chips with 8 to 16 cores. |
| 📈 | **Memory & processors, minute by minute** | One chart: memory needed against your RAM line with the overflow onto disk, and work waiting for the processors drawn so the same dotted line means full for both. Beside it, what held the memory at the busiest minute. Hover any minute, or switch between today and the last 3, 7 or 30 days (Hot & slow has the same switch). |
| 🔥 | **Hot & slow** | Chip temperature, fan speed, processors, graphics, disk traffic and memory pushed to disk, minute by minute, each with a "too much" line (90 °C, fan at 60%, more work than cores…). Plus which apps kept the processors busy while it ran hot. No admin rights needed. |
| 📅 | **Busy times, by day and by hour** | One timeline since the history start: Claude Code sessions open at once above the line, below it the minutes something held the Mac up each day, coloured by what, then memory over your RAM. A switch shows a weekday × hour heatmap instead, opening on what held each hour up. |
| 🧸 | **Who is using it** | A podium for the top three by processors or by memory (it follows the switch), over the same window as the list below it (now, 24 hours, 7 days or 30 days). Apps and Claude's or Codex's tools compete together, in the podium and the list: each kind of tool (test browsers, build scripts, page checks...) is its own row and opens into its scripts. Beside it, one walking banana buddy per app, per kind of Claude or Codex tool and per Claude Code session, sized by processor share or memory (whichever held the Mac up more, and it follows the switch). Every app's processor share and memory now / 24 h / 7 days / 30 days, opening on whichever held the Mac up more. |
| 🤖 | **What uses the Mac: Claude's tools** | Claude's tools grouped into plain kinds (test browsers, page checks, cloud tools, plug-ins, build scripts, shell), each opening into its scripts and the session folder that started them, by processor share or by memory. |
| 🪶 | **Light** | One run takes about 4 s a minute and stores about 2 MB of readings a day (measured on a week of readings on the author's Mac; yours will differ). Your readings are not sent anywhere unless you turn on the Google Drive copy. |
| 🛟 | **Survives a dead laptop** | Optional copy of readings and page to Google Drive every 15 minutes. |

## See it in action

<p align="center">
  <img src="docs/demo/lesson.gif" width="860" alt="The buddy on the What to buy tab explains its answer one step at a time while the page's own charts act out each step: bars regrow, the spill turns into red stripes, a 99% line drops, the jar comes forward and is measured"/>
  <br/><sub><b>🧑‍🏫 The buddy shows its working.</b> On the What to buy tab it explains the answer one step at a time, and the page's own charts act out each step: the bars regrow as it counts the minutes, the part that didn't fit turns into red &ldquo;on the disk&rdquo; stripes, a 99% line drops for the budget pick, and the jar comes forward to be measured (busiest minute, plus a quarter, rounded up to a size Macs come in). Storage and days measured get their own little gauges. Every number comes from your own readings, and steps that don't apply to your Mac are left out. Pause, step back, or replay any time.</sub>
</p>

<table>
<tr>
<td width="50%" valign="top">
<img src="docs/demo/yard.gif" alt="Banana buddies walking around a yard, one per app, per kind of Claude tool (green suits) and per Claude Code session, sized by memory"/>
<br/><b>🧸 Who is in your RAM right now.</b> One buddy per app, per kind of Claude or Codex tool and per Claude Code session, refreshed every minute. Bigger buddy, more memory; two goggles means over 1 GB. Click one to ask what it is.
</td>
<td width="50%" valign="top">
<img src="docs/demo/claude.gif" alt="On What uses the Mac, switching to Claude's tools, then between now, 24 hours, 7 days and 30 days, then opening a group"/>
<br/><b>🤖 Claude's tools.</b> On What uses the Mac, switch from Apps to Claude's tools, then between now, 24 hours, 7 days and 30 days; open a group to see each script and the project that started it.
</td>
</tr>
<tr>
<td width="50%" valign="top">
<img src="docs/demo/today.gif" alt="Moving the mouse along today's memory and processors chart, with a tooltip for each minute"/>
<br/><b>📈 Every minute of today.</b> Hover anywhere to read that minute: memory needed, memory in RAM, whether the Mac was swapping, and how much work was waiting for the processors.
</td>
<td width="50%" valign="top" align="center">
<img src="docs/demo/phone.png" width="260" alt="The What to buy tab on a phone-sized screen"/>
<br/><b>📱 Fits a phone-sized screen.</b> <code>--drive-backup</code> puts a copy of the page in Google Drive. Open that copy in a browser; a file preview may not run it.
</td>
</tr>
</table>

### 📸 Every tab, and what it tells you

| | |
|---|---|
| <img src="docs/screens/rec.png" width="420" alt="The What to buy tab: which processor, memory and storage to buy, each with a small picture"/><br/>**🎯 What to buy.** The processor, memory and storage to buy, each with a small picture, how often each size would have been enough, and the buddy's step-by-step reasoning. | <img src="docs/screens/today.png" width="420" alt="The Memory and processors tab: one day, minute by minute, against the memory limit and the number of cores"/><br/>**📈 Memory & processors.** Today, or the last 3, 7 or 30 days, minute by minute against your RAM line and your cores, and which apps held the busiest minute. |
| <img src="docs/screens/heat.png" width="420" alt="The Hot and slow tab: strips for chip temperature, fan, processors, graphics and disk over the day"/><br/>**🔥 Hot & slow.** Why it's hot, loud or slow: chip temperature, fan, processors, graphics, disk and memory pushed to disk, minute by minute, with the apps behind it. | <img src="docs/screens/days.png" width="420" alt="The Busy times tab by day: Claude Code sessions open at once, and the minutes the Mac was held up"/><br/>**📅 Busy times, by day.** Claude Code sessions open at once (top), then minutes held up and memory over your RAM (bottom), day by day on one timeline. |
| <img src="docs/screens/hours.png" width="420" alt="The Busy times tab by hour: a grid of weekdays and hours, coloured by what held each hour up"/><br/>**🕐 Busy times, by hour of the week.** Weekday × hour heatmap of what held each hour up, or of memory needed. Here, held up in 85 of the 138 hours seen. | <img src="docs/screens/uses.png" width="420" alt="The What uses the Mac tab: a podium of the top three apps and a yard with one buddy per app"/><br/>**🧸 What uses the Mac.** A podium of the top three, the buddy yard, plus every app's processor share and memory now, over 24 hours, 7 days and 30 days. |
| <img src="docs/screens/claude.png" width="420" alt="The What uses the Mac tab, showing Claude's tools in plain groups such as test browsers and page checks"/><br/>**🤖 What uses the Mac: Claude's tools.** Claude's tools in plain groups: test browsers, page checks, cloud tools, plug-ins, build scripts, shell. | <img src="docs/screens/how.png" width="420" alt="The How this works tab: what each number means and where it comes from"/><br/>**🔍 How this works.** What each number means, where it comes from, and what it can't tell you. |

## Quick start

**Without Claude Code** (any Mac with Python 3, which comes with the Xcode command line tools):

```bash
git clone https://github.com/wan-huiyan/more-bananas
cd more-bananas/skills/more-bananas
./install.sh --dock
```

**It does not have to stay for ever.** Once you have your answer, run `./finish.sh` in the same folder. It saves the final page to your Desktop as `memory-answer-<date>.html`, checks that copy, and only then removes the background job and the Dock app. Your readings stay in `~/memlog/`.

The page opens in your browser and a **Memory Monitor** buddy appears in your Dock. That's it: leave it running through a normal busy week.

**With Claude Code**, install it as a plugin and ask Claude to set it up:

```bash
claude plugin marketplace add wan-huiyan/more-bananas
claude plugin install more-bananas@wan-huiyan-more-bananas
```

Then say: *"install more-bananas"*. Claude runs the installer with the Dock buddy and opens the page. Once you have your answer, say *"I have my answer"*: Claude saves the final page to your Desktop and removes the background job and the Dock app.

<details>
<summary>Options and removal</summary>

```bash
./install.sh --dock                       # add a Memory Monitor app to the Dock
./install.sh --drive-backup               # copy readings to My Drive/Memory Monitor every 15 min
./install.sh --history-from 2026-10-01    # ignore Claude Code session history before a date
./finish.sh                               # save the final page to the Desktop, then stop and remove it
./finish.sh ~/Documents                   # the same, saved somewhere else
./uninstall.sh                            # stop it, keep the readings in ~/memlog
./uninstall.sh --purge                    # stop it and delete the readings
```

Re-running `install.sh` upgrades the code and keeps your readings and settings. Settings live in `~/memlog/config.json`.

</details>

## Where it lives on your Mac

<p align="center">
  <img src="docs/dock.png" width="420" alt="The banana buddy app in the macOS Dock, labelled Memory Monitor"/>
  <br/><sub>Your entry point: click the buddy in the Dock and the page opens in your browser.</sub>
</p>

| What | Where |
|---|---|
| 🧸 **Dock buddy** (with `--dock`) | `~/Applications/Memory Monitor.app`, pinned to your Dock. Your Dock layout is saved to `~/memlog/dock-backup.plist` first. |
| 📄 **The page** | `~/memlog/memory-report.html`, with a shortcut on your Desktop: `~/Desktop/memory-report.html`. Opens in any browser and the tab shows the buddy too. Works offline, with your system fonts instead of the two it otherwise loads from Google Fonts. |
| 📊 **Your readings** | `~/memlog/*.csv`: memory, apps, swapping, Claude's tools, processor (overall and per app), heat and fan, disk and network traffic. Plain CSV, yours to keep. |
| ⚙️ **Settings** | `~/memlog/config.json` |
| ⏱️ **The background job** | `~/Library/LaunchAgents/com.memlog.monitor.plist`, run by macOS every 60 seconds, including after a restart. Errors go to `~/memlog/error.log`. |
| ☁️ **Backup** (with `--drive-backup`) | `My Drive/Memory Monitor/` in Google Drive, every 15 minutes |

`finish.sh` saves the final page first, then does what `uninstall.sh` does: it removes the Dock app, the Desktop shortcut and the background job. `uninstall.sh --purge` also deletes `~/memlog`. A buddy pinned to the Dock may stay as an empty icon until you drag it off.

## Using it

- **Open it:** click the Dock buddy, or open `~/Desktop/memory-report.html`. It refreshes itself every minute.
- **Move around:** the tab bar, the scroll wheel, a swipe, or the arrow keys. One tab per screen, no long scroll. A long list inside a tab scrolls first; once it reaches the end, scroll again to change tab.
- **Ask Claude:** *"how much RAM should my next Mac have?"*, *"why is my Mac slow this afternoon?"*, *"what is Claude running that uses so much memory?"* Claude reads the same files in `~/memlog/`.

## Limitations (read these before you buy anything)

- **It needs a busy week.** The answer is only as good as the days recorded; a quiet week understates it. The page shows how many working days it has (goal: 10).
- **It leans high.** "Memory needed" is RAM in use plus swap, and swap can hold stale data from hours earlier. The minutes the Mac was *actively* writing to disk are shown separately as the fairer slowdown signal.
- **Per-app figures are approximate.** They count memory still in RAM (not on disk), memory two apps share can be counted twice, and Meet or Zoom in a browser count as the browser.
- **History before install is partial.** Days before the monitor started come from Claude Code transcripts only; Codex and sessions idle for 30+ minutes are not counted.
- **The chip pick is a rough guide.** Processors are measured as work waiting (the 1-minute load average over the core count), which says when the chip was the limit. The ladder counts cores only, and newer chips' cores are faster than an older Mac's, so it overstates the need; it also says nothing about graphics.
- **The heat lines are rules of thumb.** 90 °C, a fan at 60% and 85% graphics busy are where a Mac usually feels hot, loud or slow, not limits macOS enforces. Temperature and fan need the Xcode command line tools (for `swiftc`) at install; without them those two strips stay empty. Fan speed reads blank on a Mac with no fan.
- **It does not show what closing something frees.** It records memory for each app and each kind of Claude tool every minute, but it has no before-and-after view and no mark for when you closed a stray browser or plug-in server. To see that, compare the minutes before and after by hovering the chart.
- **macOS only.** It reads `vm_stat`, `sysctl`, `ps`, `ioreg` and `netstat`, plus a small Swift helper for temperature and fan, and runs under launchd.

## How it works

`launchd` runs `memlog.py` once a minute. It reads macOS's memory figures, groups processes into apps (and Claude Code's child processes into the session that started them), appends a row to a few CSV files in `~/memlog/`, and rebuilds one self-contained HTML page. No server, and no dependencies beyond the Python that ships with the Xcode command line tools (3.9 or later). Your readings stay on your Mac unless you turn on `--drive-backup`; the one thing the open page fetches is its two fonts, from Google Fonts.

The storage history records the Data volume's total, filesystem-free and user-available bytes in `storage.jsonl`. These counters are not purgeable-space estimates, and shared APFS free-space changes do not identify which process or cleanup caused them. Records start when this version is installed; earlier disk history is unknown. `intervals.jsonl` records boot identity, interval boundaries and per-counter validity. A first sample, boot change, counter reset, clock reversal or gap over five minutes is unknown, not a zero rate. Older CSV rows can contain zeros from the previous collector's gap handling.

Optional completed cleanup receipts can be listed as exact file paths in the `cleanup_receipts` array in `~/memlog/config.json`. Only supported `RESOURCE_END_*_COMPLETE` receipts reporting successful original and independent verifier exits, completed streams and actual byte counts are imported; unentered plans are rejected. The append-only `cleanup-events.jsonl` deduplicates receipt hashes and keeps deleted logical bytes, deleted allocated-entry bytes, proof overhead and observed shared-volume movement separate. This is evidence from the receipt, not a measurement of exclusive APFS blocks recovered. Unlisted or unsupported receipts remain unknown; no directories are scanned or deleted.

```
skills/more-bananas/
├── SKILL.md            what Claude reads when you ask it to install or explain the monitor
├── install.sh          sets up ~/memlog, the launchd job, the Desktop link and the Dock app
├── uninstall.sh
├── finish.sh           saves the final page, then runs uninstall.sh
└── app/
    ├── memlog.py       takes a reading, writes the CSVs, rebuilds the page
    ├── report.py       the page: tabs, charts, recommendation
    ├── hotpanel.py     the Hot & slow tab
    ├── heat.swift      reads chip temperature, fan speed and macOS's heat level (built at install)
    ├── buddy.py        the mascot, the buddy yard, the sparkles
    ├── export.py       the saved copy of the page that finish.sh makes
    └── backfill_sessions.py   session history from ~/.claude/projects transcripts
```

## License

MIT. The banana buddy is an original drawing made for this project.
