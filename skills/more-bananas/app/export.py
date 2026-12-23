"""Save the last report as a page that still opens after the monitor is removed.

    python3 export.py DATA_DIR DEST_DIR STARTED_EPOCH

The saved copy has no once-a-minute reload and no links into DATA_DIR. An earlier saved copy is never overwritten.
Exits non-zero and leaves nothing new behind if the page is missing, older than STARTED_EPOCH, cut short, or still
depends on something that is about to be removed.
"""
import datetime as dt
import os
import re
import sys

MAIN, WORK = "memory-report.html", "memory-report-work.html"
REFRESH = re.compile(r"<script>(?:(?!</script>).)*?location\.reload\(\)(?:(?!</script>).)*</script>", re.S)


def fail(message):
    sys.exit(message)


def rebuilt_page(path, started):
    if not os.path.isfile(path):
        fail(f"No page at {path}.")
    if os.path.getmtime(path) < started:
        fail(f"{path} was not rebuilt just now.")
    with open(path, encoding="utf-8") as source:
        page = source.read()
    if "<title>" not in page or not page.rstrip().endswith("</html>"):
        fail(f"{path} is empty or cut short.")
    return page


def standalone(page, names, day):
    page = REFRESH.sub("", page)
    page = page.replace(", refreshed every minute</p>", ", as last recorded</p>")
    for source, saved in names.items():
        page = re.sub(r'href="file://[^"]*/%s"' % re.escape(source), 'href="%s"' % saved, page)
    if "location.reload" in page or re.search(r"""(?:href|src)=["']file:""", page):
        fail("The page still reloads itself or points at files on this Mac, so it was not saved.")
    return page.replace("</title>", f" (saved {day})</title>", 1)


def main(data, dest, started):
    pages = {MAIN: rebuilt_page(os.path.join(data, MAIN), started)}
    work = os.path.join(data, WORK)
    if os.path.isfile(work) and os.path.getmtime(work) >= started:   # only built once there are working-hours readings
        pages[WORK] = rebuilt_page(work, started)
    day = dt.date.today().isoformat()
    number = 1
    while True:
        stem = f"memory-answer-{day}" + (f"-{number}" if number > 1 else "")
        names = {MAIN: f"{stem}.html", WORK: f"{stem}-working-hours.html"}
        if not any(os.path.lexists(os.path.join(dest, name)) for name in names.values()):
            break
        number += 1
    names = {source: name for source, name in names.items() if source in pages}
    ready = {os.path.join(dest, names[source]): standalone(page, names, day) for source, page in pages.items()}
    written = []
    try:
        for path, page in ready.items():
            with open(path, "x", encoding="utf-8") as out:
                written.append(path)
                out.write(page)
            with open(path, encoding="utf-8") as check:
                if check.read() != page:
                    raise OSError(f"{path} did not save completely")
    except OSError as problem:
        for path in written:
            os.unlink(path)
        fail(str(problem))
    for path in ready:
        print(f"Saved {path}")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        fail(__doc__)
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]))
