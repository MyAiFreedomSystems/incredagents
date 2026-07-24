#!/usr/bin/env python3
"""
IncredAgents /goal — Structured Autonomous Execution Engine.

Three-layer architecture:
  1. Planning (plan-for-goal discipline — 11 locked sections, verifiable DoD)
  2. Infrastructure (Swarm Heartbeat + Remote Control + Telegram notification)
  3. Execution (turn-by-turn with completion audit + session ledger)

Adapted from jthack/claude-goal (MIT) and robonuggets/plan-for-goal (CC BY 4.0),
extended with IncredAgents workspace governance.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import sqlite3
import subprocess
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

# ── Constants ──────────────────────────────────────────────────────────────

STATUSES = {"active", "paused", "budget_limited", "complete", "archived"}
MAX_OBJECTIVE_CHARS = 4000
PT = timezone(timedelta(hours=-7))
STATE_DIR = Path(os.environ.get("GOAL_HOME", Path.home() / ".claude" / "goal"))
DB_PATH = Path(os.environ.get("GOAL_DB", STATE_DIR / "goals.sqlite"))
SWARM_HEARTBEAT = Path.home() / "Documents" / "Brain" / "scripts" / "swarm_heartbeat.sh"
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")

# Load from .env if not already in environment
if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
    _env_path = Path.home() / ".claude" / ".env"
    if _env_path.exists():
        for _line in _env_path.read_text().splitlines():
            _line = _line.strip()
            if _line.startswith("TELEGRAM_BOT_TOKEN=") and not TELEGRAM_BOT_TOKEN:
                TELEGRAM_BOT_TOKEN = _line.split("=", 1)[1].split("#")[0].strip()
            if _line.startswith("TELEGRAM_CHAT_ID=") and not TELEGRAM_CHAT_ID:
                TELEGRAM_CHAT_ID = _line.split("=", 1)[1].split("#")[0].strip()

CLAUDE_AVAILABLE = shutil_which("claude") if (shutil_which := __import__("shutil").which) else None

def pt_now() -> datetime:
    return datetime.now(PT)

def pt_iso() -> str:
    return pt_now().strftime("%Y-%m-%d %H:%M:%S %Z")

def epoch_now() -> int:
    return int(time.time())

# ── Session Identity ───────────────────────────────────────────────────────

def _term_session_id() -> str | None:
    for key in ("TERM_SESSION_ID", "ITERM_SESSION_ID"):
        value = os.environ.get(key)
        if value:
            return "term:" + hashlib.sha256(value.encode()).hexdigest()[:16]
    return None

def session_id() -> str:
    for key in ("GOAL_SESSION_ID", "CLAUDE_SESSION_ID"):
        value = os.environ.get(key)
        if value:
            return value
    term = _term_session_id()
    if term:
        return term
    cwd = os.environ.get("PWD") or str(Path.cwd())
    return "cwd:" + hashlib.sha256(cwd.encode()).hexdigest()[:16]

def candidate_session_ids(hook_data: dict[str, Any] | None = None) -> list[str]:
    out: list[str] = []
    sources: list[str | None] = [
        os.environ.get("GOAL_SESSION_ID"),
        os.environ.get("CLAUDE_SESSION_ID"),
    ]
    if hook_data:
        sources.append(hook_data.get("session_id"))
        cwd_val = hook_data.get("cwd")
        if cwd_val:
            sources.append("cwd:" + hashlib.sha256(cwd_val.encode()).hexdigest()[:16])
    sources.append(_term_session_id())
    cwd = os.environ.get("PWD") or str(Path.cwd())
    sources.append("cwd:" + hashlib.sha256(cwd.encode()).hexdigest()[:16])
    sources.append(session_id())
    for value in sources:
        if value and value not in out:
            out.append(value)
    return out

# ── Database ───────────────────────────────────────────────────────────────

def sqlite_connect(path: Path = DB_PATH) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    init_db(conn)
    return conn

def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript("""
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS goals (
            id TEXT PRIMARY KEY,
            session_id TEXT NOT NULL,
            objective TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('active','paused','budget_limited','complete','archived')),
            plan_file_path TEXT,
            title TEXT,
            token_budget INTEGER,
            tokens_used INTEGER NOT NULL DEFAULT 0,
            time_used_seconds INTEGER NOT NULL DEFAULT 0,
            active_started_at INTEGER,
            swarm_pid INTEGER,
            created_at INTEGER NOT NULL,
            updated_at INTEGER NOT NULL,
            completed_at INTEGER,
            source TEXT NOT NULL DEFAULT 'incredagents',
            metadata_json TEXT NOT NULL DEFAULT '{}'
        );
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            goal_id TEXT,
            session_id TEXT NOT NULL,
            event TEXT NOT NULL,
            detail TEXT,
            created_at INTEGER NOT NULL
        );
    """)
    # Migrate tables created before title/swarm_pid columns were added
    _cols = {r[1] for r in conn.execute("PRAGMA table_info(goals)")}
    if "title" not in _cols:
        conn.execute("ALTER TABLE goals ADD COLUMN title TEXT")
    if "swarm_pid" not in _cols:
        conn.execute("ALTER TABLE goals ADD COLUMN swarm_pid INTEGER")
    conn.commit()

def execute(conn: sqlite3.Connection, sql: str, params: tuple[Any, ...] = ()) -> sqlite3.Cursor:
    cur = conn.execute(sql, params)
    conn.commit()
    return cur

def event(conn: sqlite3.Connection, sid: str, event_name: str,
          detail: str | None = None, goal_id: str | None = None) -> None:
    execute(conn,
        "INSERT INTO events(goal_id, session_id, event, detail, created_at) VALUES (?,?,?,?,?)",
        (goal_id, sid, event_name, detail, epoch_now()))

def get_goal(conn: sqlite3.Connection, sid: str) -> sqlite3.Row | None:
    """Return the most recent non-terminal goal for a session."""
    return conn.execute(
        "SELECT * FROM goals WHERE session_id = ? AND status NOT IN ('archived','complete') "
        "ORDER BY updated_at DESC LIMIT 1", (sid,)
    ).fetchone()

def get_goal_by_id(conn: sqlite3.Connection, goal_id: str) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM goals WHERE id = ?", (goal_id,)).fetchone()

def find_goal(conn: sqlite3.Connection, candidates: list[str],
              only_active: bool = False) -> sqlite3.Row | None:
    matches: list[sqlite3.Row] = []
    for sid in candidates:
        row = get_goal(conn, sid)
        if row and (not only_active or row["status"] == "active"):
            matches.append(row)
    if matches:
        return max(matches, key=lambda r: r["updated_at"] or 0)
    return None

def find_any_goal(conn: sqlite3.Connection, candidates: list[str]) -> sqlite3.Row | None:
    """Find the most recent non-archived goal across candidates (includes complete)."""
    matches = []
    for sid in candidates:
        row = conn.execute(
            "SELECT * FROM goals WHERE session_id = ? AND status != 'archived' "
            "ORDER BY updated_at DESC LIMIT 1", (sid,)
        ).fetchone()
        if row:
            matches.append(row)
    return max(matches, key=lambda r: r["updated_at"] or 0) if matches else None

def active_time(row: sqlite3.Row) -> int:
    used = int(row["time_used_seconds"] or 0)
    if row["status"] == "active" and row["active_started_at"]:
        used += max(0, epoch_now() - int(row["active_started_at"]))
    return used

# ── Formatting ─────────────────────────────────────────────────────────────

def fmt_elapsed(seconds: int) -> str:
    seconds = max(0, int(seconds))
    if seconds < 60:
        return f"{seconds}s"
    minutes = seconds // 60
    if minutes < 60:
        return f"{minutes}m"
    hours, rem = divmod(minutes, 60)
    if hours >= 24:
        days, rem_hours = divmod(hours, 24)
        return f"{days}d {rem_hours}h {rem}m"
    return f"{hours}h" if rem == 0 else f"{hours}h {rem}m"

def fmt_tokens(value: int | None) -> str:
    if value is None:
        return "none"
    abs_val = abs(int(value))
    if abs_val >= 1_000_000:
        return f"{int(value)/1_000_000:.1f}M"
    if abs_val >= 1_000:
        return f"{int(value)/1_000:.1f}K"
    return str(int(value))

def parse_tokens(text: str) -> int:
    match = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*([kKmM]?)\s*", text)
    if not match:
        raise ValueError(f"invalid token budget: {text!r}")
    number = float(match.group(1))
    suffix = match.group(2).lower()
    multiplier = 1_000_000 if suffix == "m" else 1_000 if suffix == "k" else 1
    value = int(number * multiplier)
    if value <= 0:
        raise ValueError("token budget must be positive")
    return value

def parse_set_args(raw: str) -> tuple[str, int | None, str | None, str | None]:
    tokens = shlex.split(raw)
    token_budget = None
    plan_path = None
    title = None
    out: list[str] = []
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if t in {"--tokens", "--token-budget", "--budget"}:
            i += 1
            if i >= len(tokens):
                raise ValueError(f"{t} requires a value")
            token_budget = parse_tokens(tokens[i])
        elif t.startswith("--tokens="):
            token_budget = parse_tokens(t.split("=", 1)[1])
        elif t.startswith("--token-budget="):
            token_budget = parse_tokens(t.split("=", 1)[1])
        elif t.startswith("--budget="):
            token_budget = parse_tokens(t.split("=", 1)[1])
        elif t in {"--plan", "--plan-file"}:
            i += 1
            if i >= len(tokens):
                raise ValueError(f"{t} requires a path")
            plan_path = tokens[i]
        elif t.startswith("--plan="):
            plan_path = t.split("=", 1)[1]
        elif t.startswith("--plan-file="):
            plan_path = t.split("=", 1)[1]
        elif t in {"--title", "--name"}:
            i += 1
            if i >= len(tokens):
                raise ValueError(f"{t} requires a value")
            # Consume remaining tokens as title (stop at next --flag or --flag=value)
            title_parts = []
            while i < len(tokens) and not tokens[i].startswith("--"):
                title_parts.append(tokens[i])
                i += 1
            i -= 1  # back up so the outer loop increment doesn't skip
            title = " ".join(title_parts) if title_parts else None
        elif t.startswith("--title="):
            title = t.split("=", 1)[1]
        elif t.startswith("--name="):
            title = t.split("=", 1)[1]
        else:
            out.append(t)
        i += 1
    return " ".join(out), token_budget, plan_path, title

# ── Telegram ───────────────────────────────────────────────────────────────

def telegram_send(text: str, parse_mode: str = "Markdown") -> bool:
    """Send a Telegram message to the user. Returns True on success."""
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        return False
    try:
        import urllib.request
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        payload = json.dumps({
            "chat_id": TELEGRAM_CHAT_ID,
            "text": text,
            "parse_mode": parse_mode,
            "disable_web_page_preview": False,
        }).encode("utf-8")
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=10)
        return True
    except Exception:
        return False

# ── Swarm Heartbeat ────────────────────────────────────────────────────────

def start_swarm_heartbeat() -> int | None:
    """Start swarm_heartbeat.sh in background. Returns PID or None."""
    if not SWARM_HEARTBEAT.exists():
        return None
    try:
        proc = subprocess.Popen(
            ["bash", str(SWARM_HEARTBEAT)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        return proc.pid
    except Exception:
        return None

# ── Remote Control ─────────────────────────────────────────────────────────

def remote_control_instructions(title: str) -> str:
    """Return the instructions for Claude to enable Remote Control for this goal."""
    return f"""\
To make this goal session available from phone/browser:

1. Run: /rename Goal: {title}
2. Run: /remote-control "Goal: {title}"

This will display a session URL in the terminal. Share that URL to connect
from claude.ai/code or the Claude mobile app. The session carries over the
current conversation history including the goal plan.

If \"Enable Remote Control for all sessions\" is already set to true in /config,
you can skip step 2 — the session is already available at claude.ai/code."""

# ── Goal Operations ────────────────────────────────────────────────────────

def set_goal(conn: sqlite3.Connection, sid: str, objective: str,
             token_budget: int | None = None, plan_file_path: str | None = None,
             title: str | None = None, metadata: dict | None = None) -> sqlite3.Row:
    objective = objective.strip()
    if not objective:
        raise ValueError("goal objective must not be empty")
    if len(objective) > MAX_OBJECTIVE_CHARS:
        raise ValueError(f"objective too long: {len(objective)} chars (max {MAX_OBJECTIVE_CHARS})")

    existing = get_goal(conn, sid)
    if existing:
        raise ValueError("this session already has an active goal; use /goal clear first")

    goal_id = str(uuid.uuid4())
    ts = epoch_now()
    status = "budget_limited" if (token_budget is not None and token_budget <= 0) else "active"
    meta = metadata or {}
    meta["created_pt"] = pt_iso()

    execute(conn, """
        INSERT INTO goals (
            id, session_id, objective, status, plan_file_path, title, token_budget,
            tokens_used, time_used_seconds, active_started_at, created_at,
            updated_at, completed_at, source, metadata_json
        ) VALUES (?,?,?,?,?,?,?, 0, 0, ?, ?, ?, NULL, 'incredagents', ?)
    """, (goal_id, sid, objective, status, plan_file_path, title, token_budget,
          ts, ts, ts, json.dumps(meta)))

    event(conn, sid, "set", objective, goal_id)
    return get_goal(conn, sid)  # type: ignore

def update_status(conn: sqlite3.Connection, status: str,
                  candidates: list[str]) -> sqlite3.Row:
    if status not in STATUSES:
        raise ValueError(f"invalid status: {status}")
    goal = find_goal(conn, candidates)
    if not goal:
        raise ValueError("no goal set for this session")
    used = active_time(goal)
    ts = epoch_now()
    active_started_at = ts if status == "active" else None
    completed_at = ts if status == "complete" else goal["completed_at"]
    execute(conn, """
        UPDATE goals SET status=?, time_used_seconds=?, active_started_at=?,
        updated_at=?, completed_at=? WHERE id=?
    """, (status, used, active_started_at, ts, completed_at, goal["id"]))
    event(conn, goal["session_id"], status, goal_id=goal["id"])
    return get_goal_by_id(conn, goal["id"])  # type: ignore

def archive_goal(conn: sqlite3.Connection, candidates: list[str]) -> bool:
    """Archive — never delete. Preserves row with status 'archived'."""
    goal = find_any_goal(conn, candidates)
    if goal:
        used = active_time(goal)
        ts = epoch_now()
        execute(conn, """
            UPDATE goals SET status='archived', time_used_seconds=?,
            active_started_at=NULL, updated_at=?, completed_at=? WHERE id=?
        """, (used, ts, ts, goal["id"]))
        event(conn, goal["session_id"], "archived", goal_id=goal["id"])
        return True
    return False

def update_usage(conn: sqlite3.Connection, candidates: list[str],
                 tokens_used: int = 0, time_used: int = 0) -> sqlite3.Row | None:
    goal = find_goal(conn, candidates)
    if not goal:
        return None
    execute(conn, """
        UPDATE goals SET tokens_used=tokens_used+?, time_used_seconds=time_used_seconds+?,
        updated_at=? WHERE id=?
    """, (tokens_used, time_used, epoch_now(), goal["id"]))
    return get_goal(conn, goal["session_id"])

# ── Launch: The Full Infrastructure ───────────────────────────────────────

def launch(title: str, objective: str, plan_file_path: str | None = None,
           token_budget: int | None = None) -> str:
    """Launch the full /goal infrastructure: Swarm Heartbeat + Telegram + Remote Control.

    This is the 'magic' that wires three systems together:
    1. Swarm Heartbeat monitors agent processes (nemotron, deepseek)
    2. Telegram notification with session link delivered to the user's phone
    3. Remote Control instructions so the user can steer from claude.ai/code or mobile
    """
    lines: list[str] = []
    swarm_pid = None
    telegram_ok = False

    # 1. Swarm Heartbeat
    swarm_pid = start_swarm_heartbeat()
    if swarm_pid:
        lines.append(f"Swarm Heartbeat: launched (PID {swarm_pid})")
    else:
        lines.append(f"Swarm Heartbeat: script not found at {SWARM_HEARTBEAT}")

    # 2. Telegram notification
    plan_info = f"\nPlan: {plan_file_path}" if plan_file_path else ""
    telegram_text = (
        f"\U0001f680 *Goal Active: {title}*\n"
        f"_\"{objective}\"_\n"
        f"{plan_info}"
        f"\n\n\U0001f4f1 Open [claude.ai/code](https://claude.ai/code) and look for "
        f"\"Goal: {title}\" with the green dot to connect from your phone."
    )
    telegram_ok = telegram_send(telegram_text)
    if telegram_ok:
        lines.append("Telegram: notification sent to the user")
    else:
        lines.append("Telegram: send failed (bot token or chat ID missing)")

    # 3. Remote Control instructions
    lines.append("")
    lines.append("── Remote Control ──")
    lines.append(remote_control_instructions(title))

    # 4. Write goal to DB
    sid = session_id()
    with sqlite_connect() as conn:
        meta = {"swarm_pid": swarm_pid, "telegram_notified": telegram_ok, "launched_pt": pt_iso()}
        goal = set_goal(conn, sid, objective, token_budget, plan_file_path, title, meta)
        if swarm_pid:
            execute(conn, "UPDATE goals SET swarm_pid=? WHERE id=?", (swarm_pid, goal["id"]))

    lines.insert(0, f"Goal launched: {title}")
    lines.insert(1, f"Objective: {objective}")
    if plan_file_path:
        lines.insert(2, f"Plan: {plan_file_path}")
    lines.insert(3, "")

    return "\n".join(lines)

# ── Rendering ──────────────────────────────────────────────────────────────

CONTINUATION = """\
Continue working toward the active objective.

<objective>
{objective}
</objective>

Budget:
- Time spent: {elapsed}
- Tokens used: {tokens_used}
- Token budget: {token_budget}

Avoid repeating completed work. Choose the next concrete action.

Before concluding the goal is achieved, run the completion audit:
1. Restate objective as concrete deliverables
2. Build prompt-to-artifact checklist against real evidence
3. Inspect current files, outputs, and state (do not recall from memory)
4. Identify missing or weak requirements
5. Continue work if anything is missing
6. Only when audit passes: `python3 ~/.claude/skills/goal/scripts/goal.py complete`

Do not mark complete without running the audit against actual current state.
"""

STOP_HOOK_REASON = """\
Active /goal still running.

<objective>
{objective}
</objective>

Continue toward the objective. If achieved, run the completion audit first, then:
`python3 ~/.claude/skills/goal/scripts/goal.py complete`

If user input is required, explain the blocker. `/goal pause` or `/goal clear`
to stop automatic continuation.
"""

def render_goal(row: sqlite3.Row | None) -> str:
    if not row:
        return "No goal is currently set for this session."
    elapsed = active_time(row)
    parts = [
        "Goal",
        f"- Title: {row['title'] or 'untitled'}",
        f"- Status: {row['status']}",
        f"- Objective: {row['objective']}",
        f"- Plan: {row['plan_file_path'] or 'none'}",
        f"- Time used: {fmt_elapsed(elapsed)}",
        f"- Tokens used: {fmt_tokens(row['tokens_used'])}",
    ]
    if row["token_budget"] is not None:
        parts.append(f"- Token budget: {fmt_tokens(row['token_budget'])} (soft)")
    if row["swarm_pid"]:
        parts.append(f"- Swarm PID: {row['swarm_pid']}")
    return "\n".join(parts)

def render_invoke(action: str, goal: sqlite3.Row | None, extra: str = "") -> str:
    body = [f"Action: {action}", "", render_goal(goal)]
    if extra:
        body.extend(["", extra])
    if goal and goal["status"] == "active":
        body.extend(["", "Instructions:", CONTINUATION.format(
            objective=goal["objective"],
            elapsed=fmt_elapsed(active_time(goal)),
            tokens_used=fmt_tokens(goal["tokens_used"]),
            token_budget=fmt_tokens(goal["token_budget"]),
        )])
    elif goal and goal["status"] == "paused":
        body.append("\nInstructions: Do not continue. Wait for `/goal resume`.")
    elif goal and goal["status"] == "budget_limited":
        body.append("\nInstructions: Budget exhausted. Summarize and ask before continuing.")
    return "\n".join(body)

# ── Invoke (slash-command entry point) ─────────────────────────────────────

def invoke(raw_args: str) -> str:
    """Entry point for the /goal slash command. Routes to the right handler."""
    sid = session_id()
    raw_args = (raw_args or "").strip()
    command = raw_args.split(maxsplit=1)[0].lower() if raw_args else "status"
    rest = raw_args.split(maxsplit=1)[1] if " " in raw_args else ""

    with sqlite_connect() as conn:
        candidates = candidate_session_ids()

        if command in {"status", "show", "get"}:
            return render_invoke("status", find_goal(conn, candidates))
        if command == "pause":
            g = update_status(conn, "paused", candidates)
            telegram_send(f"⏸ *Goal Paused:* {g['title'] or g['objective'][:80]}")
            return render_invoke("pause", g)
        if command == "resume":
            g = update_status(conn, "active", candidates)
            telegram_send(f"▶ *Goal Resumed:* {g['title'] or g['objective'][:80]}")
            return render_invoke("resume", g)
        if command == "clear":
            best = find_any_goal(conn, candidates)
            title = (best["title"] or best["objective"][:80]) if best else "untitled"
            archived = archive_goal(conn, candidates)
            if archived:
                telegram_send(f"✅ *Goal Archived:* {title}\nArchived at {pt_iso()}")
                return f"Goal '{title}' archived at {pt_iso()}."
            return "No goal to archive."
        if command == "complete":
            g = update_status(conn, "complete", candidates)
            elapsed = fmt_elapsed(active_time(g))
            telegram_send(f"✔ *Goal Complete:* {g['title'] or g['objective'][:80]}\nTime: {elapsed}")
            return render_invoke("complete", g)
        if command == "update":
            return render_invoke("update", update_usage(conn, candidates))

    # Anything else = treat as new objective
    objective, budget, plan_path, title = parse_set_args(raw_args)
    if not title:
        title = objective[:80]
    return launch(title, objective, plan_path, budget)

# ── Stop Hook ──────────────────────────────────────────────────────────────

def stop_hook() -> int:
    try:
        data = json.load(sys.stdin)
    except json.JSONDecodeError:
        data = {}

    candidates = candidate_session_ids(data)
    with sqlite_connect() as conn:
        goal = find_goal(conn, candidates, only_active=True)
        if not goal or goal["status"] != "active":
            return 0

        max_continues = int(os.environ.get("GOAL_MAX_STOP_CONTINUES", "500"))
        recent_count = conn.execute("""
            SELECT COUNT(*) FROM events
            WHERE goal_id=? AND event='stop_continue'
              AND created_at >= ?
        """, (goal["id"], goal["active_started_at"] or goal["created_at"])).fetchone()[0]

        if recent_count >= max_continues:
            print(json.dumps({
                "continue": True,
                "stopReason": f"/goal auto-continuation stopped after {max_continues} Stop-hook continuations."
            }))
            return 0

        event(conn, goal["session_id"], "stop_continue", goal_id=goal["id"])
        print(json.dumps({
            "decision": "block",
            "reason": STOP_HOOK_REASON.format(objective=goal["objective"]),
        }))
        return 0

# ── CLI ────────────────────────────────────────────────────────────────────

def main(argv: list[str]) -> int:
    if not argv:
        with sqlite_connect() as conn:
            print(render_invoke("status", find_goal(conn, candidate_session_ids())))
        return 0

    # Shortcut: invoke/set as first arg
    if argv[0] in {"invoke", "set"}:
        raw = " ".join(argv[1:])
        try:
            print(invoke(raw) if argv[0] == "invoke" else render_invoke("set",
                set_goal(sqlite_connect(), session_id(), *parse_set_args(raw)[:3])))
        except Exception as exc:
            print(f"goal error: {exc}", file=sys.stderr)
            return 1
        return 0

    parser = argparse.ArgumentParser(description="IncredAgents /goal — Structured Autonomous Execution")
    sub = parser.add_subparsers(dest="cmd")

    sub.add_parser("status")
    sub.add_parser("pause")
    sub.add_parser("resume")
    sub.add_parser("clear")
    sub.add_parser("complete")
    sub.add_parser("stop-hook")

    p_invoke = sub.add_parser("invoke")
    p_invoke.add_argument("args", nargs=argparse.REMAINDER)

    p_set = sub.add_parser("set")
    p_set.add_argument("args", nargs=argparse.REMAINDER)

    p_launch = sub.add_parser("launch")
    p_launch.add_argument("--title", required=True)
    p_launch.add_argument("--objective", required=True)
    p_launch.add_argument("--plan", default=None)
    p_launch.add_argument("--tokens", type=int, default=None)

    p_upd = sub.add_parser("update")
    p_upd.add_argument("--tokens-used", type=int, default=0)
    p_upd.add_argument("--time-used", type=int, default=0)

    p_tg = sub.add_parser("telegram")
    p_tg.add_argument("text")

    args = parser.parse_args(argv)

    try:
        if args.cmd == "invoke":
            print(invoke(" ".join(args.args)))
        elif args.cmd == "launch":
            print(launch(args.title, args.objective, args.plan, args.tokens))
        elif args.cmd == "telegram":
            ok = telegram_send(args.text)
            print(f"Telegram sent: {ok}")
        elif args.cmd in {"status", "pause", "resume", "complete", "clear"}:
            candidates = candidate_session_ids()
            with sqlite_connect() as conn:
                if args.cmd == "status":
                    print(render_invoke("status", find_goal(conn, candidates)))
                elif args.cmd == "pause":
                    g = update_status(conn, "paused", candidates)
                    telegram_send(f"⏸ *Goal Paused:* {g['title'] or g['objective'][:80]}")
                    print(render_invoke("pause", g))
                elif args.cmd == "resume":
                    g = update_status(conn, "active", candidates)
                    telegram_send(f"▶ *Goal Resumed:* {g['title'] or g['objective'][:80]}")
                    print(render_invoke("resume", g))
                elif args.cmd == "complete":
                    g = update_status(conn, "complete", candidates)
                    elapsed = fmt_elapsed(active_time(g))
                    telegram_send(f"✔ *Goal Complete:* {g['title'] or g['objective'][:80]}\nTime: {elapsed}")
                    print(render_invoke("complete", g))
                elif args.cmd == "clear":
                    goal = find_any_goal(conn, candidates)
                    title = goal["title"] or goal["objective"][:80] if goal else "untitled"
                    ok = archive_goal(conn, candidates)
                    if ok:
                        telegram_send(f"✅ *Goal Archived:* {title}")
                        print(f"Goal '{title}' archived at {pt_iso()}.")
                    else:
                        print("No goal to archive.")
        elif args.cmd == "set":
            objective, budget, plan, title = parse_set_args(" ".join(args.args))
            with sqlite_connect() as conn:
                print(render_invoke("set", set_goal(conn, session_id(), objective, budget, plan, title)))
        elif args.cmd == "update":
            with sqlite_connect() as conn:
                g = update_usage(conn, candidate_session_ids(), args.tokens_used, args.time_used)
                print(render_invoke("update", g))
        elif args.cmd == "stop-hook":
            return stop_hook()
        else:
            parser.print_help()
            return 2
    except Exception as exc:
        print(f"goal error: {exc}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
