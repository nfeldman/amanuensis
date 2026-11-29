#!/usr/bin/env python3
"""A mapped subsystem prints the revision it was mapped at, and its currency beside it.

A subsystem's status is history: `mapped` says a complete pass finished, at the
revision of its latest transition to `mapped` in `subsystem_status_transitions`.
Currency is a separate axis. Files that changed since (stale) or that arrived or
were missed (unread `candidate` rows) are drift, and the page prints their counts
beside the status, so a reader of "Mapped" also reads how much has drifted.

Turns red when:

  - a mapped subsystem's page does not print "Mapped at <revision> · <unread> of
    <obligation-bearing> files unread, <stale> stale", with the revision of its
    latest transition to `mapped`, not an earlier one;
  - the Hot spots row does not print the same status and revision;
  - a mapped subsystem with no transition row (a store mapped before the table
    existed) is given a revision, or a store without the table fails to render;
  - a subsystem that is not mapped is given a revision.

The counts are over rows carrying the survey obligation, as Hot spots counts
them: a generated or vendored file is outside the denominator.
"""

from __future__ import annotations

import re
import sqlite3
import subprocess
import sys
import tempfile
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCHEMA = ROOT.parent / "mcp-server" / "src" / "schema.sql"
FIRST = "1" * 40
MAPPED_AT = "a01d566" + "0" * 33
LATER = "c" * 40

FAILURES: list[str] = []


def check(label: str, problem: str | None) -> None:
    if problem:
        FAILURES.append(label)
        print(f"  FAIL {label}\n       {problem}")
    else:
        print(f"  ok   {label}")


def store(path: Path, *, drop_transitions: bool = False) -> None:
    db = sqlite3.connect(path)
    db.executescript(SCHEMA.read_text())
    db.execute("INSERT INTO sessions (session_id, intent) VALUES ('s1', 'currency')")
    db.executemany(
        "INSERT INTO subsystems (id, name, status) VALUES (?, ?, ?)",
        [
            ("B-01", "Core", "mapped"),
            ("B-02", "Legacy", "mapped"),
            ("B-03", "Edge", "concerns"),
        ],
    )
    ledger = [
        # B-01: four rows carry the obligation; one is unread, one stale.
        ("B-01", "src/a.rs", "examined", 0),
        ("B-01", "src/b.rs", "examined", 1),
        ("B-01", "src/c.rs", "candidate", 0),
        ("B-01", "src/d.rs", "deferred-with-reason", 0),
        ("B-01", "src/gen.rs", "generated-ignore", 1),
        ("B-02", "old/x.rs", "examined", 0),
        ("B-03", "edge/y.rs", "candidate", 0),
    ]
    db.executemany(
        "INSERT INTO file_ledger (subsystem_id, file_path, classification, stale, stale_reason,"
        " ref_sha) VALUES (?, ?, ?, ?, CASE WHEN ? THEN 'git-drift' END, ?)",
        [(s, p, c, st, st, FIRST) for s, p, c, st in ledger],
    )
    if not drop_transitions:
        # B-01 was mapped once, parked, and mapped again: the later revision is the one.
        db.executemany(
            "INSERT INTO subsystem_status_transitions (subsystem_id, from_status, to_status,"
            " tool, session_id, ref_sha) VALUES (?, ?, ?, 'update_subsystem_status', 's1', ?)",
            [
                ("B-01", "adversarial", "mapped", FIRST),
                ("B-01", "mapped", "deferred", FIRST),
                ("B-01", "deferred", "mapped", MAPPED_AT),
                ("B-03", "structural", "concerns", LATER),
            ],
        )
        # B-02 has no transition row: it was mapped before the table existed.
    else:
        db.execute("DROP TABLE subsystem_status_transitions")
    db.commit()
    db.close()


def publish(storage: Path) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, str(ROOT / "materialize.py"), "--storage", str(storage)],
        capture_output=True,
        text=True,
    )
    return proc.returncode, proc.stderr[-2000:]


def text_of(page: Path) -> str:
    """The page's visible text, tags dropped and whitespace collapsed."""

    if not page.is_file():
        return ""
    html = re.sub(r"<(script|style)\b.*?</\1>", " ", page.read_text(), flags=re.S)
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", html))).strip()


def subsystem_page(docs: Path, sid: str) -> Path:
    stem = sid.lower().replace("-", "")
    found = sorted((docs / "subsystems").glob(f"{stem}-*.html"))
    return found[0] if found else docs / "subsystems" / f"{stem}.html"


def hot_spot_row(text: str, sid: str) -> str:
    """The Hot spots table's text from this subsystem's id to the next row's name.

    Read from the table's last header onwards, so navigation that names the
    subsystem earlier on the page is not mistaken for its row.
    """

    table = text.split("Unassessed seam sides", 1)[-1].split("What each column measures", 1)[0]
    match = re.search(rf"\b{sid}\b(.*?)(?=Core|Legacy|Edge|$)", table)
    return match.group(1) if match else ""


def main() -> int:
    print("Mapped at a revision, with currency beside it\n")
    with tempfile.TemporaryDirectory(prefix="amanuensis-currency-") as tmp:
        base = Path(tmp)
        storage = base / "store"
        storage.mkdir()
        store(storage / "memory.db")
        code, err = publish(storage)
        check("the store renders", None if code == 0 else f"exit {code}: {err}")
        docs = storage / "docs"

        b01 = text_of(subsystem_page(docs, "B-01"))
        want = "Mapped at a01d566 · 1 of 4 files unread, 1 stale"
        check(
            "the subsystem page prints the latest mapped revision and the drift beside it",
            None if want in b01 else f"no {want!r} on the page; it reads: {b01[:600]!r}",
        )
        check(
            "the earlier mapped revision is not the one printed",
            None if f"Mapped at {FIRST[:7]}" not in b01 else "the first mapping's revision is printed",
        )

        b02 = text_of(subsystem_page(docs, "B-02"))
        check(
            "a subsystem mapped before the transitions table prints no revision",
            None
            if "Mapped · 0 of 1 file unread, 0 stale" in b02 and "Mapped at" not in b02
            else f"B-02 reads: {b02[:600]!r}",
        )

        b03 = text_of(subsystem_page(docs, "B-03"))
        check(
            "a subsystem that is not mapped is given no revision",
            None if " at " + LATER[:7] not in b03 and "Mapped at" not in b03 else "B-03 has one",
        )

        hot = text_of(docs / "hot-spots.html")
        row = hot_spot_row(hot, "B-01")
        check(
            "Hot spots prints the status with its revision beside the counts",
            None if "Mapped at a01d566" in row and "1/4" in row else f"the B-01 row reads {row!r}",
        )
        legacy = hot_spot_row(hot, "B-02")
        check(
            "Hot spots prints no revision for a mapping that recorded none",
            None if "Mapped" in legacy and "Mapped at" not in legacy else f"B-02 reads {legacy!r}",
        )

        older = base / "older"
        older.mkdir()
        store(older / "memory.db", drop_transitions=True)
        code, err = publish(older)
        b01_old = text_of(subsystem_page(older / "docs", "B-01"))
        check(
            "a store without the transitions table renders, with no revision",
            None
            if code == 0 and "Mapped · 1 of 4 files unread, 1 stale" in b01_old
            else f"exit {code}: {err or b01_old[:600]!r}",
        )

    print()
    if FAILURES:
        print(f"GATE CA1 RED: {len(FAILURES)} check(s) failed; first: {FAILURES[0]}")
        return 1
    print("GATE CA1 GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
