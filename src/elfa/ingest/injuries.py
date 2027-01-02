"""Third-party injury reports, combined with the platform's own availability.

Sources: the official EuroLeague round report (club-confirmed), BasketNews, Basketball Sphere and elfantasy
(built from Sportando). A source that refuses the request, shows a bot check, is not about this matchday or
cannot be parsed is skipped and reported; it is never worked around. Only statuses and source names are
stored, not the publishers' text.

Rule: the most cautious report wins, and an outside report can only lower the platform's chance to play.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import re
import unicodedata
from html.parser import HTMLParser

import pandas as pd
import requests

from elfa.config import DATA

OUTPUT = DATA / "external" / "injuries.csv"
SOURCES_LOG = DATA / "external" / "injury_sources.json"
HEADERS = {"User-Agent": "elfa/0.1 (personal fantasy tooling)"}
URLS = {
    "euroleague": "https://www.euroleaguebasketball.com/en/news/injury-report-round-{md}-el2627",
    "basketnews": "https://basketnews.com/news-212393-euroleague-injury-report-updated.html",
    "basketballsphere": "https://basketballsphere.com/en/injuries/euroleague/",
    "elfantasy": "https://eurobasketstats.com/en/injury-report/",
}
# uncertain stays below the 70% trade-in gate but above the extra "doubtful" haircut
PROB = {"out": 0.0, "doubtful": 0.4, "uncertain": 0.6}
MAX_PAGE_AGE_DAYS = 7
BOT_CHECKS = ("One moment, please", "Security Checkpoint", "Just a moment...")


def norm(name: str) -> str:
    s = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode()
    return " ".join(re.sub(r"[^a-z]+", " ", s.lower().replace("'", "")).split())


def status_of(text: str) -> str | None:
    """Map a source's wording to out / doubtful / uncertain; None = no restriction."""
    t = text.lower()
    if "doubtful" in t:
        return "doubtful"
    if any(k in t for k in ("uncertain", "game-time", "game time", "questionable", "day to day", "day-to-day")):
        return "uncertain"
    if re.search(r"\bout\b|ruled out|sidelined|will miss|not available|unavailable", t):
        return "out"
    return None


class _Tables(HTMLParser):
    """Every table as a list of rows of cell texts."""

    def __init__(self) -> None:
        super().__init__()
        self.tables: list[list[list[str]]] = []
        self._cell: list[str] | None = None

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.tables.append([])
        elif tag == "tr" and self.tables:
            self.tables[-1].append([])
        elif tag in ("td", "th") and self.tables and self.tables[-1]:
            self._cell = []

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self._cell is not None:
            self.tables[-1][-1].append(" ".join(" ".join(self._cell).split()))
            self._cell = None

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)


def table_rows(page: str) -> list[dict]:
    """Rows of any table that has Player and Status columns, keyed by lower-case header."""
    parser = _Tables()
    parser.feed(page)
    out = []
    for table in parser.tables:
        head: list[str] = []
        for cells in table:
            low = [c.lower() for c in cells]
            if "player" in low and "status" in low:
                head = low
            elif head and len(cells) >= len(head):
                out.append(dict(zip(head, cells)))
    return out


def _round_in(text: str) -> int | None:
    m = re.search(r"round\s*(\d+)", text or "", re.I)
    return int(m.group(1)) if m else None


def parse_basketnews(page: str, md: int) -> list[tuple[str, str]]:
    rows, out = table_rows(page), []
    current = [r for r in rows if _round_in(r.get("round", "")) in (md, None)]
    if rows and not any(_round_in(r.get("round", "")) == md for r in rows):
        raise ValueError(f"no rows for round {md}")
    for r in current:
        st = status_of(r.get("status", ""))
        # a healthy player left out by the coach is not an injury
        if st and not (st != "out" and "coach" in r.get("comments", "").lower()):
            out.append((r["player"], st))
    return out


def parse_basketballsphere(page: str, md: int, now: dt.datetime | None = None) -> list[tuple[str, str]]:
    now = now or dt.datetime.now(dt.UTC)
    stamps = re.findall(r'"dateModified"\s*:\s*"([^"]+)"', page)
    if not stamps:
        raise ValueError("no update date on page")
    newest = max(dt.datetime.fromisoformat(s.replace("Z", "+00:00")) for s in stamps)
    if (now - newest).days > MAX_PAGE_AGE_DAYS:
        raise ValueError(f"page last updated {newest:%d %b}")
    out = []
    for r in table_rows(page):
        st = status_of(r.get("status", ""))
        back = _round_in(r.get("back for") or r.get("expected return") or "")
        if st and not (back is not None and back <= md):
            out.append((r["player"], st))
    return out


def parse_elfantasy(page: str, md: int) -> list[tuple[str, str]]:
    m = re.search(r"ahead of Round\s*(\d+)", page)
    if not m or int(m.group(1)) != md:
        raise ValueError(f"page is for round {m.group(1) if m else '?'}, not {md}")
    return [(r["player"], st) for r in table_rows(page) if (st := status_of(r.get("status", "")))]


def official_summaries(page: str) -> list[str]:
    """The first paragraph under each team heading (the bullets below it are history, not status)."""
    out = []
    for block in re.split(r"<h4[^>]*>", page)[1:]:
        m = re.search(r"<p[^>]*>(.*?)</p>", block, re.S)
        if m:
            out.append(" ".join(html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).split()))
    return out


_PHRASES = re.compile(
    r"(?P<fit>(?:is|are|listed as) available|will be available|upgraded to available)"
    r"|(?P<uncertain>game-time decisions?|questionable)"
    r"|(?P<doubtful>doubtful)"
    r"|(?P<out>ruled out|remains? sidelined|will miss|not available|unavailable|absentees?)", re.I)


def parse_official(page: str, names: dict[str, str]) -> list[tuple[str, str]]:
    """`names` maps normalised full name -> display name. Players named before a status phrase take it."""
    summaries = official_summaries(page)
    if not summaries:
        raise ValueError("no team summaries found")
    out = []
    for text in summaries:
        start = 0
        for m in _PHRASES.finditer(text):
            segment = f" {norm(text[start:m.start()])} "
            # "Jaylen Nowell is X's only absentee" and "ruled out are A and B" keep the name before the phrase
            if m.lastgroup != "fit":
                out += [(shown, m.lastgroup) for key, shown in names.items() if f" {key} " in segment]
            start = m.end()
    return out


def match_id(name: str, index: dict[str, str]) -> str | None:
    """Platform id for a source's player name: exact, else a unique surname with the same first initial."""
    key = norm(name)
    if key in index:
        return index[key]
    parts = key.split()
    if len(parts) < 2:
        return None
    hits = {pid for k, pid in index.items() if k.split()[-1] == parts[-1] and k[0] == parts[0][0]}
    return hits.pop() if len(hits) == 1 else None


def fetch(url: str, timeout: int = 30) -> str:
    r = requests.get(url, headers=HEADERS, timeout=timeout)
    if any(k in r.text[:3000] for k in BOT_CHECKS):
        raise ValueError("bot check, skipped")
    if r.status_code == 404:
        raise ValueError("not published yet")
    if r.status_code != 200:
        raise ValueError(f"HTTP {r.status_code}")
    r.encoding = "utf-8"
    return r.text


def combine(reports: dict[str, list[tuple[str, str]]], market: list[dict]) -> pd.DataFrame:
    """One row per reported player: the most cautious status and who said what."""
    index = {norm(f"{m.get('first_name', '')} {m.get('last_name', '')}"): str(m["id"])
             for m in market if (m.get("position") or {}).get("name") != "Head Coach"}
    shown = {str(m["id"]): f"{m.get('first_name', '')} {m.get('last_name', '')}" for m in market}
    said: dict[str, dict[str, str]] = {}
    for source, entries in reports.items():
        for name, status in entries:
            pid = match_id(name, index)
            if pid is None:
                continue
            prev = said.setdefault(pid, {}).get(source)
            if prev is None or PROB[status] < PROB[prev]:
                said[pid][source] = status
    rows = []
    for pid, by in said.items():
        worst = min(by.values(), key=PROB.__getitem__)
        rows.append({"platform_id": pid, "name": shown[pid], "status": worst, "prob": PROB[worst],
                     "sources": "; ".join(f"{s}: {v}" for s, v in sorted(by.items()))})
    return pd.DataFrame(rows, columns=["platform_id", "name", "status", "prob", "sources"])


def pull(market: list[dict], md: int) -> pd.DataFrame:
    names = {norm(f"{m.get('first_name', '')} {m.get('last_name', '')}"): f"{m.get('first_name', '')} {m.get('last_name', '')}"
             for m in market}
    parsers = {
        "euroleague": lambda page: parse_official(page, names),
        "basketnews": lambda page: parse_basketnews(page, md),
        "basketballsphere": lambda page: parse_basketballsphere(page, md),
        "elfantasy": lambda page: parse_elfantasy(page, md),
    }
    reports, log = {}, {}
    for source, parse in parsers.items():
        try:
            entries = parse(fetch(URLS[source].format(md=md)))
            if not entries:
                raise ValueError("nothing parsed")
            reports[source] = entries
            log[source] = f"ok, {len(entries)} entries"
        except (requests.RequestException, ValueError, KeyError) as e:
            log[source] = f"skipped: {str(e)[:80] or type(e).__name__}"
        print(f"  {source}: {log[source]}")
    out = combine(reports, market)
    out.insert(0, "matchday", md)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUTPUT, index=False)
    SOURCES_LOG.write_text(json.dumps({"matchday": md, "pulled_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
                                       "sources": log}, indent=1), encoding="utf-8")
    print(f"  injuries: {len(out)} players flagged by {len(reports)} of {len(parsers)} sources")
    return out


def apply(market: list[dict], md: int) -> list[dict]:
    """Lower the platform's chance to play where an outside report for this matchday is more cautious."""
    if not OUTPUT.exists():
        return market
    df = pd.read_csv(OUTPUT, dtype={"platform_id": str})
    rep = {r.platform_id: r for r in df[df.matchday == md].itertuples()}
    out = []
    for m in market:
        r = rep.get(str(m["id"]))
        if r is not None:
            have = m.get("probability_of_playing")
            have = 1.0 if have is None else float(have)
            m = {**m, "probability_of_playing": min(have, float(r.prob)), "injury_note": r.sources}
        out.append(m)
    return out
