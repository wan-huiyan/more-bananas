---
name: more-bananas
description: Install a cute, always-on memory monitor on a Mac that records RAM and swap every minute and builds a self-updating page arguing whether the laptop is big enough, with a measured RAM recommendation. Use when someone says their Mac is slow or runs out of memory, wants to know how much RAM they need, wants evidence for a laptop upgrade, or asks to install, update, configure or remove "more-bananas", the "memory monitor" or the "Too Small a Mac" page, or says "I have my answer" or that they are done measuring. macOS only.
---

# more-bananas 🍌 (Mac memory monitor)

A background job reads macOS memory figures once a minute and rebuilds a local page,
`~/Desktop/memory-report.html`, with animated buddy mascots. The page makes one case, from
measurements: does this Mac have enough memory for the owner's real workload, and if not, how much is needed.

Readings are not sent anywhere unless `--drive-backup` is on: everything lives in `~/memlog/` (readings as CSV, the page, settings). The open page loads its
two fonts from Google Fonts when online. Needs Python 3.9 or later.

## What the page shows (six screens, each fitting one laptop screen, answer first; scroll or swipe between them, and a long list inside a screen scrolls first)

1. **What to buy**: the processor, RAM and storage to buy. RAM = highest memory need ever recorded × 1.25, rounded up
   to a size Macs are sold in (16/24/32/36/48/64/96/128 GB); a budget pick = smallest size that covered 99%
   of the minutes counted (every hour the Mac was on, or working hours only; see Working hours below). Shows the share of those minutes each size would have handled,
   and how many working days are measured (goal 10).
   Processors: a first-guess chip = fewest cores (8 to 16) that would have kept up in 9 working minutes of 10,
   where "kept up" means the 1-minute load average was at or below the core count. Storage = current disk use × 1.5.
   A "what held it up" bar on top splits working minutes into processors, memory, both and heat; the bigger
   cause's ladder comes first. The same per-minute labels colour Memory & processors and Busy times. On the right, one card
   lists the picks with a small picture each: cores now versus the pick, the memory jars, storage in use and room to grow.
   The buddy explains the answer step by step in a speech bubble while the page's own charts act out each
   step. It opens with what held the Mac up (processors, memory, heat, graphics, disk, network), then walks
   the bigger cause first: bars regrow, the spill turns into red stripes, the jar is measured. It plays once,
   then rests on the summary; a pause holds through the page's once-a-minute reload; pause, step and replay
   buttons; a click, scroll or swipe outside the bubble stops it and puts the page back, and it only
   scrolls the page when you press its own buttons. The page refreshes itself once a minute, but waits while you
   are using it and keeps your place, without replaying the entrance animation.
2. **Memory & processors**: one chart: memory need against the RAM line, with work waiting for the processors drawn on it
   so the same dotted line means "full" for both (1&times; the cores), the minutes it was actively swapping, and
   what held it up minute by minute; beside it what held memory at the busiest minute. Buttons switch to the last 3, 7 or 30
   days; longer ranges plot the busiest minute of each 5 to 60, while the headline still counts real minutes.
3. **Hot & slow**: everything that makes the Mac hot, loud or slow, minute by minute, today or the last 3, 7 or 30 days
   (the same switch as Memory & processors): chip
   temperature, fan speed, processors, graphics, disk traffic and memory pushed to disk, each with a
   dotted "too much" line and red above it; tiles for right now, and which apps kept the processors busy
   while it ran hot. Temperature and fan come from `heat`, a small Swift program install.sh builds.
4. **Busy times**, by day: one timeline since the history start: Claude Code sessions open at once above the line
   (from `~/.claude/projects` transcripts); below it minutes held up per day by cause (a day counts as held up
   after half an hour), then memory over the RAM size, per measured day. By hour of the week: a weekday by
   hour heatmap, opening on what held each hour up (switch to memory needed).
5. **What uses the Mac**: a podium above the list for the top three by processors or by memory (it follows the
   switch), over the same window as the list (now, 24 hours, 7 days or 30 days, averaged; one window for every list
   on the tab). Apps and the coding agents' tools compete together, in the podium and the list: each kind of Claude tool
   (test browsers, build scripts, page checks...) is its own row, split minute by minute from the lumped app group by
   Claude's tool log, and opens into its scripts; Codex's tools have their own row; "Other apps" never places. Beside it a walking buddy per app, per kind of Claude or Codex tool (green suit) and per Claude session (sized by processor share or memory,
   following the same switch), plus every app group's processor share and memory
   now / 24 h / 7 days / 30 days (average and busiest minute); Claude's tools and test browsers expand into
   groups and scripts. An Apps / Claude's tools switch shows Claude's tools and hidden test browsers by kind
   instead (test browsers, page checks, cloud tools, plug-ins, build scripts, shell), each opening into its scripts
   and session, by processor share (`tools_cpu.csv`) or memory. It opens on whichever held the Mac up more.
6. **How this works**: what is measured, how the recommendation is worked out, and the caveats.

## Install

Run from this skill's folder:

```bash
./install.sh --dock
```

Options (all optional, can be re-run any time; re-running upgrades the code and keeps readings and settings):

| Flag | Effect |
|---|---|
| `--dock` | Adds a "Memory Monitor" app with a buddy icon to the Dock and `~/Applications` |
| `--drive-backup` | Copies readings and the page to `My Drive/Memory Monitor` every 15 minutes (needs Google Drive for desktop) |
| `--history-from YYYY-MM-DD` | Ignore Claude Code session history before this date (e.g. when earlier sessions were not recorded) |

Settings live in `~/memlog/config.json` and can be edited by hand.

**Working hours.** The page opens on all hours. A switch at the bottom of every tab opens the working-hours page
(`~/memlog/memory-report-work.html`), built beside it from the same readings. It counts `"work_hours": [9, 19]` and
`"work_days": [0, 1, 2, 3, 4]` (Monday is 0) from config.json. Time the Mac is off or
asleep is never counted: nothing is measured then, and the first reading after a gap of more than 5 minutes records
no swap, disk or network rate instead of an average over the gap.

When helping someone install: run `./install.sh --dock`, confirm the page opened, and tell them where things
live: the buddy in their Dock (`~/Applications/Memory Monitor.app`) opens the page; the page itself is
`~/memlog/memory-report.html` with a Desktop shortcut; readings and settings are in `~/memlog/`. Also tell them
the first useful answer needs at least one normal busy working day of readings; the recommendation firms up
as days accumulate.

## "I have my answer"

Measuring is for one purchase decision, so end it once the owner has decided. When they say "I have my answer", "I'm
done measuring" or ask to stop the monitor but keep the result, run from this skill's folder:

```bash
./finish.sh             # or ./finish.sh <folder>
```

It rebuilds the page, saves it to the Desktop as `memory-answer-<date>.html` (and `-working-hours.html` once there are
working-hours readings), checks the saved copy, and only then removes the background job, the Dock app and the Desktop
link. The saved page does not reload and needs nothing in `~/memlog/`. The readings stay there. If it stops with an
error, nothing was removed unless it says otherwise: read the message, do not remove things by hand to get past it.
Tell the owner where the saved page is, and that a pinned Dock icon may need dragging off.

## Remove

```bash
./uninstall.sh          # stops it, keeps the readings in ~/memlog
./uninstall.sh --purge  # also deletes the readings
```

## How to read it honestly (tell the user this)

- "Memory needed" = RAM in use + swap. Swap can include stale data parked earlier, so the peak and the
  recommendation lean high. The red "minutes swapping" bars (memory actively being written to disk) are the
  fairer test of a real slowdown.
- Per-app figures count memory still in RAM only, and Meet/Zoom in a browser count as the browser.
- The recommendation is only as good as the days recorded: a quiet week understates it.
- History before install comes from Claude Code transcripts only; Codex, and sessions idle for 30+ minutes,
  are not counted.

## Files

- `app/memlog.py`: takes a reading, appends to `~/memlog/{mem,apps,live,tools,cpu}.csv`, rebuilds the page.
- `app/report.py`: the page (six screens, charts, recommendation).
- `app/hotpanel.py`: the Hot & slow screen. `app/heat.swift`: chip temperature, fan speed and macOS's heat level, built into `~/memlog/heat` at install.
- `app/buddy.py`: the mascot, the buddy yard and the sparkle effects.
- `app/backfill_sessions.py`: rebuilds session history from `~/.claude/projects/*/*.jsonl` (hourly).
- `app/icon/`: Dock icon, tab icon.
- Runs under launchd as `com.memlog.monitor`, errors go to `~/memlog/error.log`.
