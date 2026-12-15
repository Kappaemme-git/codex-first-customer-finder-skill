#!/usr/bin/env python3
"""Generate native Markdown, CSV, optional standalone HTML, and local history."""

from __future__ import annotations

import argparse
import html
import json
from contextlib import nullcontext
from datetime import date
from pathlib import Path
from typing import Any

from prospect_data import (STAGES, atomic_json, normalize_report, prepare_history, public_url,
                           read_state, select_shortlist, state_lock)
from report_exports import DEMO_NOTICE, build_csv, build_markdown, signal_age, window_notice
from shortlist_snapshot import compare, snapshot


ASSETS = Path(__file__).resolve().parents[1] / "assets"

DIMENSIONS = {
    "pain_strength": "Pain strength",
    "product_fit": "Product fit",
    "timing": "Timing",
    "reachability": "Reachability",
    "evidence_quality": "Evidence quality",
}


def esc(value: Any) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def clamp(value: Any, maximum: int = 100) -> int:
    try:
        number = round(float(value))
    except (TypeError, ValueError, OverflowError):
        number = 0
    return max(0, min(maximum, number))


def items(value: Any) -> list[Any]:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def safe_url(value: Any) -> str:
    try:
        return esc(public_url(value))
    except ValueError:
        return "#"


def stage_class(stage: Any) -> str:
    value = str(stage or "").lower()
    if "high" in value:
        return "hot"
    if "problem" in value or "trigger" in value:
        return "warm"
    return "cool"


def render_dimensions(data: dict[str, Any]) -> str:
    rows = []
    for key, label in DIMENSIONS.items():
        score = clamp(data.get(key, 0), 5)
        rows.append(
            f'<div class="metric"><span>{esc(label)}</span><div class="track"><i style="width:{score * 20}%"></i></div><b>{score}/5</b></div>'
        )
    return "".join(rows)


def icon(name: str) -> str:
    paths = {
        "print": "M6 9V3h12v6M6 17H3V9h18v8h-3M6 14h12v7H6zM17 11.5h1",
        "search": "M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0Zm-2 5 6 6",
        "people": "M15 21v-2a6 5 0 0 0-12 0v2M13 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0Zm4-3a4 4 0 0 1 0 7m0 4q5 1 5 6",
        "target": "M21 12a9 9 0 1 1-9-9m5 9a5 5 0 1 1-5-5m0 5 6-6m-1 1V4l4-3v3h3l-4 3z",
        "trend": "M4 20v-6m6 6V9m6 11V5m5 15V2",
        "check": "M21 11v1a9 9 0 1 1-5-8M8 11l4 4 10-11",
        "book": "M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14",
        "down": "m6 9 6 6 6-6",
        "eye": "M2 12Q12-4 22 12Q12 28 2 12ZM15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z",
        "reset": "M4 5v6h6M4 11a8 8 0 1 1 2 7",
        "clock": "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM12 7v5l3 2",
        "mountain": "M2 19 10 5 18 19ZM7 11l3 2 3-2m0-1 3-4 7 13h-5",
        "leaf": "M12 20Q2 19 2 9q10 1 10 11Zm0 0q1-10 10-11 0 10-10 11ZM7 10q1-4 5-8 4 4 5 8",
        "pulse": "M2 12h5l3-9 4 18 3-9h5",
        "dot": "M4 21V5h11v16M15 10h5v11M8 9h3m-3 4h3m-3 4h3",
    }
    return (f'<svg class="icon" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="{paths[name]}"/></svg>')


def display_name(name: Any, demo: bool) -> str:
    text = str(name or "")
    return esc(text.removesuffix(" (fictional)") if demo else text)


def render_index(p: dict[str, Any], index: int, demo: bool) -> str:
    mark = {"Northside Movement (fictional)": "mountain", "Harbor Yoga (fictional)": "leaf",
            "Pulse Coaching (fictional)": "pulse"}.get(str(p.get("name")), "dot") if demo else "dot"
    return f"""
    <a class="entry" href="#p{index}" aria-label="P{index} · {display_name(p.get('name'), demo)} · {clamp(p.get('score'))}/100">
      <span class="mark {mark}">{icon(mark)}</span>
      <span><b>{display_name(p.get('name', f'Prospect {index}'), demo)}</b>
      <small>P{index} &nbsp;·&nbsp; {esc(p.get('stage', 'Potential fit'))}</small></span>
      <strong>{clamp(p.get('score'))}</strong>
    </a>"""


def render_prospect(prospect: dict[str, Any], index: int, demo: bool = False) -> str:
    score = clamp(prospect.get("score"))
    route = prospect.get("contact_route", {})
    verified = route.get("status") == "verified"
    route_html = (f'<a href="{safe_url(route.get("url"))}" target="_blank" rel="noreferrer">{esc(route.get("label", "Contact route"))} ↗</a>'
                  if verified else "No suitable public route verified")
    route_proof = (f'<a href="{safe_url(route.get("source_url"))}" target="_blank" rel="noreferrer">Route evidence ↗</a> · {esc(route.get("checked_at"))}'
                   if verified else "")
    questions = "".join(f"<li>{esc(q)}</li>" for q in items(prospect.get("interview_questions")))
    interview = f"<details><summary>Interview guide</summary><ol>{questions}</ol></details>" if questions else ""
    change = f'<p class="change">{esc(prospect["change"])}</p>' if prospect.get("change") else ""
    source = safe_url(prospect.get("source_url"))
    name = display_name(prospect.get("name", f"Prospect {index}"), demo)
    return f"""
    <article id="p{index}" tabindex="-1" class="prospect" data-route="{esc(route.get('status'))}" data-stage="{esc(prospect.get('stage'))}">
      <header class="prospect-head">
        <div>
          <div class="labels"><span class="chip">P{index}</span>
            <span class="stage {stage_class(prospect.get('stage'))}">{esc(prospect.get('stage', 'Potential fit'))}</span>
            <span class="status">{icon('check') if verified else icon('search')}{"Verified route" if verified else "Route unverified"}</span>
          </div>
          <h3>{name}</h3>
        </div>
        <div class="score"><strong>{score}</strong><span>/100</span><small>Fit score</small></div>
      </header>
      {change}
      <div class="signal"><h4>Public signal</h4><p>{esc(prospect.get('pain_signal', ''))}</p>
        <div class="source">{icon('clock')} Signal age · {esc(signal_age(prospect))} <a href="{source}" target="_blank" rel="noreferrer">View source ↗</a></div>
      </div>
      <div class="grid">
        <div><h4>Why it fits</h4><p>{esc(prospect.get('why_fit', ''))}</p></div>
        <div><h4>Why now</h4><p>{esc(prospect.get('why_now', ''))}</p></div>
        <div><h4>Who · {esc(prospect.get('role_basis', 'Not verified'))}</h4><p>{esc(prospect.get('target_role', 'Not recorded'))}</p></div>
        <div><h4>Contact route</h4><p>{route_html}</p><p>{esc(route.get('note', ''))}</p><small>{route_proof}</small></div>
        <div><h4>Next step</h4><p>{esc(prospect.get('next_step', 'Verify source and route.'))}</p></div>
        <div><h4>What to ask</h4><p>{esc(prospect.get('cta', 'Not recorded'))}</p></div>
      </div>
      <p class="caution"><b>Before reaching out</b> {esc(prospect.get('caution', 'Confirm current relevance before outreach.'))}</p>
      <blockquote><h4>Draft · Unsent</h4><div class="draft">{esc(prospect.get('opener', ''))}</div></blockquote>
      {interview}
      <details class="proof">
        <summary>Evidence and score breakdown</summary>
        <div class="grid">
          <div><h4>Evidence</h4><p>{esc(prospect.get('evidence', ''))}</p></div>
          <div><h4>Source</h4><a href="{source}" target="_blank" rel="noreferrer">{esc(prospect.get('source_title', 'Open original source'))} ↗</a>
          <p>{esc(prospect.get('source_type', 'Public source'))} · Published {esc(prospect.get('signal_date') or 'Unknown')} · Checked {esc(prospect.get('checked_at', 'Not recorded'))}</p></div>
        </div>
        {''.join(f'<p><a href="{safe_url(s.get("url"))}" target="_blank" rel="noreferrer">{esc(s.get("note", "Supporting source"))} ↗</a></p>' for s in prospect.get('additional_sources', []))}
        <div class="metrics">{render_dimensions(prospect.get('dimensions') if isinstance(prospect.get('dimensions'), dict) else {})}</div>
      </details>
      <footer>{esc(prospect.get('type', 'Public prospect'))} · {esc(prospect.get('history_label', 'History not used'))} · {esc(prospect.get('id', 'legacy'))}
        <a href="#prospects">Back to list ↑</a></footer>
    </article>"""


def render_pattern(pattern: dict[str, Any]) -> str:
    return f"""
    <article class="pattern"><strong>{clamp(pattern.get('count'), 999)}×</strong><div><h3>{esc(pattern.get('title', 'Repeated signal'))}</h3><p>{esc(pattern.get('insight', ''))}</p></div></article>"""


def build_html(data: dict[str, Any]) -> str:
    prospects = [x for x in items(data.get("prospects")) if isinstance(x, dict)]
    if data.get("schema_version") != 2:
        prospects.sort(key=lambda p: -clamp(p.get("score")))
    patterns = [x for x in items(data.get("patterns")) if isinstance(x, dict)]
    scores = [clamp(x.get("score")) for x in prospects]
    high_intent = sum(1 for x in prospects if "high" in str(x.get("stage", "")).lower())
    average = round(sum(scores) / len(scores)) if scores else 0
    top = max(prospects, key=lambda x: clamp(x.get("score")), default={})
    plan = data.get("outreach_plan") if isinstance(data.get("outreach_plan"), dict) else {}
    limits = "".join(f"<li>{esc(x)}</li>" for x in items(data.get("limits")))
    demo = bool(data.get("demo"))
    prospect_html = "".join(render_prospect(x, i, demo) for i, x in enumerate(prospects, 1))
    pattern_html = "".join(render_pattern(x) for x in patterns)
    product_url = safe_url(data.get("product_url"))
    notices = []
    if data.get('demo'):
        notices.append(DEMO_NOTICE)
    if data.get('window_summary'):
        notices.append(window_notice(data['window_summary']))
    if data.get("selection_summary"):
        notices.append("Selection — " + data["selection_summary"])
    if data.get('history_summary'):
        history = data['history_summary']
        notices.append('History exclusions: ' + ', '.join(f'{k}: {v}' for k, v in history['excluded'].items()))
        notices.append('Search profile — ' + '; '.join(f'{k}: {", ".join(v) or "none"}' for k, v in history['profile'].items()))
    index_html = "".join(render_index(x, i, demo) for i, x in enumerate(prospects, 1))
    heading = display_name(data.get("product") or data.get("title", "Customer research"), demo)
    product_link = f'<a href="{product_url}" target="_blank" rel="noreferrer">{heading} ↗</a>' if product_url != "#" else heading
    notices_html = "".join(f"<li>{esc(n)}</li>" for n in notices)
    verified = sum(p.get("contact_route", {}).get("status") == "verified" for p in prospects)
    stats = [("people", len(prospects), "Qualified prospects"), ("target", high_intent, "High intent"),
             ("check", verified, "Verified routes"), ("trend", f"{average}/100" if scores else "—", "Average fit")]
    stat_html = "".join(f'<div>{icon(key)}<strong>{num}</strong><span>{label}</span></div>' for key, num, label in stats)
    best = ""
    if top:
        best = f"""<p class="best"><b>Highest score · {display_name(top.get("name"), demo)} ({clamp(top.get("score"))}/100)</b>
        {esc(top.get("why_now", top.get("pain_signal", "")))}</p>"""
    plan_html = ""
    if plan and prospects:
        steps = "".join(f'<div><h3>{label}</h3><p>{esc(plan.get(key, ""))}</p></div>'
                        for key, label in (("first_step", "First step"), ("follow_up", "Follow-up"), ("success", "Success signal")))
        plan_html = f"""<section class="plan" id="plan"><h2>Seven-day plan</h2>
          <p>{esc(plan.get('angle', 'Validate the pain before pitching the product.'))}</p><div>{steps}</div></section>"""
    date_label = str(data.get("generated_at", ""))
    try:
        day = date.fromisoformat(date_label)
        date_label = f"{day:%B} {day.day}, {day.year}"
    except ValueError:
        pass
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>{esc(data.get('title', 'First Customer Finder'))}</title>
  <style>{(ASSETS / "filters.css").read_text(encoding="utf-8")}</style>
</head>
<body id="overview">
  <a class="skip" href="#main">Skip to report</a>
  <header class="mast"><div class="shell">
    <a href="#overview" class="brand"><svg aria-hidden="true" viewBox="0 0 40 36" fill="currentColor">
      <path d="M1 22 8 8q1-2 4-2h3q3 0 3 3v15H1zm38 0L32 8q-1-2-4-2h-3q-3 0-3 3v15h17Z"/>
      <path d="M10 7V4h6v3m8 0V4h6v3M16 13h8v8h-8z"/>
      <circle cx="9.5" cy="24" r="9.5"/><circle cx="30.5" cy="24" r="9.5"/>
      <g fill="#faf8ef"><circle cx="9.5" cy="24" r="5.6"/><circle cx="30.5" cy="24" r="5.6"/><circle cx="20" cy="17" r="1.3"/></g>
    </svg>First Customer Finder</a>
    <nav aria-label="Report"><a href="#overview">Overview</a><a href="#prospects">Prospects</a><a href="#patterns">Patterns</a>
    {'<a href="#plan">Plan</a>' if plan_html else ''}</nav>
    <button class="print" type="button" aria-label="Print or save PDF" onclick="window.print()">{icon('print')}<span>Print / Save PDF</span></button>
  </div></header>
  <main class="shell" id="main">
    <section class="hero">
      <div class="intro">
        <div class="kicker">{'<span>Fictional demo</span>' if demo else '<span>Prospect report</span>'} {esc(date_label)}</div>
        <h1>{heading}</h1>
        <p class="target">{esc(data.get('target_customer', 'Potential first customers'))}</p>
        <p class="verdict">{esc(data.get('verdict', ''))}</p>
        <details class="notes">
          <summary>{icon('book')} Research notes</summary>
          <p>{product_link} · {esc(data.get('title', 'First Customer Finder'))}</p>
          <p>{esc(data.get('search_scope', 'Public signals only'))}</p>
          {best}
          <ul>{notices_html}</ul>
        </details>
      </div>
      {(ASSETS / 'lookout.svg').read_text(encoding='utf-8')}
    </section>
    <div class="stats">{stat_html}</div>
    {f'<p class="warning">{esc(data["legacy_warning"])}</p>' if data.get("legacy_warning") else ""}
    {f'<p class="change">{esc(data["comparison"])}</p>' if data.get("comparison") else ""}
    <section id="prospects">
      <header class="section-head"><h2>Prospect shortlist</h2>
        <button id="evidence" type="button" hidden aria-pressed="false">{icon('eye')}<span>Open evidence</span></button>
      </header>
      <div class="workspace">
        <aside>
          <div id="filters" role="group" aria-label="Filter prospect cards" hidden>
            <label class="search">{icon('search')}<input type="search" aria-label="Search prospects" placeholder="Search prospects…"></label>
            <div class="selects">
              <label><select aria-label="Stage" id="stage"><option value="">All stages</option></select>{icon('down')}</label>
              <label><select aria-label="Contact route" id="route"><option value="">All routes</option>
                <option value="verified">Verified</option><option value="not_found">Missing</option></select>{icon('down')}</label>
            </div>
            <div class="filter-meta"><output aria-live="polite"></output><button type="button" id="reset">{icon('reset')}Reset</button></div>
          </div>
          <nav aria-label="Jump to prospect">{index_html}</nav>
        </aside>
        <div class="prospects">
          <p class="empty" hidden>No matching prospects. Clear a filter or try a different search.</p>
          {prospect_html or '<p>No eligible prospects this round. Review the search limits below.</p>'}
        </div>
      </div>
    </section>
    <section id="patterns"><h2>Recurring patterns</h2>{pattern_html or '<p>No repeated patterns supplied.</p>'}</section>
    {plan_html}
    <section class="limits"><h2>Research limits</h2>
      <ul>{limits or '<li>These are potential customers inferred from public signals, not confirmed buyers.</li>'}</ul>
    </section>
  </main>
  <footer class="shell"><span>First Customer Finder · Public signals only</span><span>No outreach sent</span></footer>
  <script type="text/javascript">{(ASSETS / "report.js").read_text(encoding="utf-8")}</script>
</body>
</html>"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Path to report JSON")
    parser.add_argument("output", type=Path, help="Path to output .md or .html (legacy command supported)")
    parser.add_argument("--csv", type=Path, help="Optional spreadsheet-safe CSV output")
    parser.add_argument("--html", type=Path, help="Optional standalone HTML alongside Markdown")
    parser.add_argument("--state", type=Path, help="Explicit product-local history path")
    parser.add_argument("--new-only", action="store_true", help="Exclude every previously seen entity using existing history")
    parser.add_argument("--within-days", type=int, metavar="N",
                        help="Include only signals published in the last N calendar days including the report date")
    parser.add_argument("--min-score", type=int, help="Minimum weighted score, 50 to 100")
    parser.add_argument("--stage", dest="stages", choices=STAGES, action="append", help="Repeat to allow multiple stages")
    parser.add_argument("--require-route", action="store_true", help="Require a verified public contact route")
    parser.add_argument("--sort-by", choices=("score", "recent"), default="score")
    parser.add_argument("--max-per-host", type=int, help="Cap candidates per primary source hostname")
    parser.add_argument("--limit", type=int, help="Maximum number of eligible prospects to include")
    parser.add_argument("--snapshot", type=Path, help="Save a compact comparison snapshot as JSON")
    parser.add_argument("--compare", type=Path, help="Compare with a previous --snapshot from this product")
    args = parser.parse_args()

    try:
        if args.output.suffix.lower() not in {".md", ".html"}:
            raise ValueError("Output must have .md or .html extension")
        if args.new_only and not args.state:
            raise ValueError("--new-only requires --state")
        outputs = [p for p in (args.output, args.csv, args.html, args.snapshot) if p]
        reserved = [args.input] + ([args.state, args.state.with_name(args.state.name + '.lock')] if args.state else [])
        if args.compare:
            reserved.append(args.compare)
        all_paths = [p.resolve() for p in outputs + reserved]
        if len(all_paths) != len(set(all_paths)):
            raise ValueError("Input, outputs, state, and lock paths must be distinct")
        for path in outputs:
            if path.exists() or path.is_symlink():
                raise ValueError(f"Output already exists; choose a fresh run path: {path}")
        with args.input.open(encoding="utf-8") as handle:
            data = normalize_report(json.load(handle), within_days=args.within_days)
        selection = {k: getattr(args, k) for k in ("min_score", "stages", "require_route", "sort_by", "max_per_host", "limit")}
        with state_lock(args.state) if args.state else nullcontext():
            state = None
            if args.state:
                current = read_state(args.state) if args.state.exists() or args.state.is_symlink() else None
                data, state = prepare_history(data, current, args.new_only, **selection)
            else:
                select_shortlist(data, **selection)
            if args.snapshot or args.compare:
                current_snapshot = snapshot(data)
                if args.compare:
                    with args.compare.open(encoding="utf-8") as handle:
                        compare(data, json.load(handle), current_snapshot)
            rendered = {args.output: build_html(data) if args.output.suffix.lower() == '.html' else build_markdown(data)}
            if args.snapshot:
                rendered[args.snapshot] = json.dumps(current_snapshot, indent=2, ensure_ascii=False) + "\n"
            if args.csv:
                rendered[args.csv] = build_csv(data)
            if args.html:
                rendered[args.html] = build_html(data)
            for path, content in rendered.items():
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open('x', encoding='utf-8', newline='') as handle:
                    handle.write(content)
            if args.state:
                atomic_json(args.state, state)
        for path in rendered:
            print(f"Created: {path.resolve()}")
        if data.get("window_summary"):
            print(window_notice(data["window_summary"]))
        count = len(data.get("prospects", []))
        print(f"Included {count} prospect{'s' if count != 1 else ''}. No outreach sent.")
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
