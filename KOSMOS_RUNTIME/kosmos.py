#!/usr/bin/env python3
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

RUNTIME_DIR = Path(__file__).resolve().parent
LEDGER_PATH = RUNTIME_DIR / "ledger.ndjson"
TURNS_PATH = RUNTIME_DIR / "turns.ndjson"
TRANSCRIPT_PATH = RUNTIME_DIR / "transcript.md"
PENDING_PATH = RUNTIME_DIR / "pending_turn.json"
STATE_PATH = RUNTIME_DIR / "state.json"
EPISODES_DIR = RUNTIME_DIR / "episodes"

DEFAULT_STATE = {
    "active_project": None,
    "current_intent": "",
    "constraints": [],
    "open_loops": [],
    "next_actions": [],
    "last_updated_ts": "",
}


def now_iso():
    return datetime.now().astimezone().isoformat()


def read_state():
    if not STATE_PATH.exists():
        return dict(DEFAULT_STATE)
    raw = STATE_PATH.read_text(encoding="utf-8").strip()
    if not raw:
        return dict(DEFAULT_STATE)
    try:
        data = json.loads(raw)
        if not isinstance(data, dict):
            return dict(DEFAULT_STATE)
        return data
    except json.JSONDecodeError:
        return dict(DEFAULT_STATE)


def write_state(state):
    STATE_PATH.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_ledger_lines():
    if not LEDGER_PATH.exists():
        return []
    return LEDGER_PATH.read_text(encoding="utf-8").splitlines()


def parse_line(line):
    try:
        return json.loads(line)
    except json.JSONDecodeError:
        return None


def count_lines(path):
    if not path.exists():
        return 0
    with path.open("r", encoding="utf-8") as f:
        return sum(1 for _ in f)


def append_ndjson(path, obj):
    line_no = count_lines(path) + 1
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")
    return line_no


def last_thread_id():
    lines = read_ledger_lines()
    for line in reversed(lines):
        obj = parse_line(line)
        if obj and obj.get("thread_id"):
            return obj["thread_id"]
    return datetime.now().strftime("%Y%m%dT%H%M%SZ")


def amended_lines():
    amended = set()
    for idx, line in enumerate(read_ledger_lines(), start=1):
        obj = parse_line(line)
        if not obj:
            continue
        tags = obj.get("tags") or {}
        amend = tags.get("amend") if isinstance(tags, dict) else None
        if isinstance(amend, dict):
            ln = amend.get("line")
            try:
                ln_int = int(ln)
            except (TypeError, ValueError):
                continue
            amended.add(ln_int)
    return amended


def read_pending():
    if not PENDING_PATH.exists():
        return None
    raw = PENDING_PATH.read_text(encoding="utf-8").strip()
    if not raw:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


def write_pending(pending):
    PENDING_PATH.write_text(json.dumps(pending, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def clear_pending():
    if PENDING_PATH.exists():
        PENDING_PATH.unlink()


def turn_hash(user_text, assistant_text):
    m = hashlib.sha256()
    m.update((user_text or "").encode("utf-8"))
    m.update(b"\n---\n")
    m.update((assistant_text or "").encode("utf-8"))
    return m.hexdigest()


def next_turn_seq(state):
    seq = state.get("turn_seq")
    if isinstance(seq, int):
        return seq + 1
    return count_lines(TURNS_PATH) + 1


def append_turn(user_entry, assistant_entry, user_line, assistant_line, status, state):
    seq = next_turn_seq(state)
    thread_id = ""
    if assistant_entry and assistant_entry.get("thread_id"):
        thread_id = assistant_entry.get("thread_id")
    elif user_entry and user_entry.get("thread_id"):
        thread_id = user_entry.get("thread_id")
    turn_id = f"{thread_id}:{seq:04d}" if thread_id else f"turn:{seq:04d}"
    project = None
    if assistant_entry and assistant_entry.get("project"):
        project = assistant_entry.get("project")
    elif user_entry and user_entry.get("project"):
        project = user_entry.get("project")
    user_text = user_entry.get("text") if user_entry else None
    assistant_text = assistant_entry.get("text") if assistant_entry else None
    turn = {
        "turn_id": turn_id,
        "seq": seq,
        "thread_id": thread_id,
        "project": project,
        "ts_user": user_entry.get("ts_iso") if user_entry else None,
        "ts_assistant": assistant_entry.get("ts_iso") if assistant_entry else None,
        "user_text": user_text,
        "assistant_text": assistant_text,
        "ledger_user_line": user_line,
        "ledger_assistant_line": assistant_line,
        "status": status,
        "hash": turn_hash(user_text, assistant_text),
    }
    append_ndjson(TURNS_PATH, turn)
    state["turn_seq"] = seq
    state["last_turn_id"] = turn_id
    return turn


def _md_escape_heading(text):
    text = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    return " ".join(text.split()).strip()


def _format_quote_block(text):
    text = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    if text == "":
        return "_(empty)_\n"
    return "\n".join(["> " + line for line in text.splitlines()]) + "\n"


def append_transcript_turn(turn):
    TRANSCRIPT_PATH.parent.mkdir(parents=True, exist_ok=True)
    project = turn.get("project") or "-"
    turn_id = turn.get("turn_id") or "-"
    status = turn.get("status") or "unknown"
    ts_user = turn.get("ts_user") or ""
    ts_assistant = turn.get("ts_assistant") or ""

    header_bits = [f"Turn {turn_id}", f"project={project}", f"status={status}"]
    if ts_user:
        header_bits.append(f"user_ts={ts_user}")
    if ts_assistant:
        header_bits.append(f"assistant_ts={ts_assistant}")
    header = _md_escape_heading(" • ".join(header_bits))

    chunk = []
    chunk.append(f"## {header}\n\n")
    chunk.append("### User\n")
    chunk.append(_format_quote_block(turn.get("user_text")))
    chunk.append("\n### Assistant\n")
    chunk.append(_format_quote_block(turn.get("assistant_text")))
    chunk.append("\n---\n\n")

    with TRANSCRIPT_PATH.open("a", encoding="utf-8") as f:
        f.write("".join(chunk))


def cmd_status():
    state = read_state()
    summary = dict(state)
    summary["_ledger_entries"] = count_lines(LEDGER_PATH)
    summary["_turns_entries"] = count_lines(TURNS_PATH)
    summary["_pending_turn"] = PENDING_PATH.exists()
    summary["_transcript_exists"] = TRANSCRIPT_PATH.exists()
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def cmd_tail(n):
    lines = read_ledger_lines()
    if n <= 0:
        return
    for line in lines[-n:]:
        obj = parse_line(line)
        if not obj:
            print(line)
            continue
        ts = obj.get("ts_iso", "")
        role = obj.get("role", "")
        project = obj.get("project", "-")
        text = obj.get("text", "")
        print(f"[{ts}] {role} {project}: {text}")


def cmd_boot():
    state = read_state()
    active = state.get("active_project")
    tail_n = 30
    tail_lines = read_ledger_lines()[-tail_n:]

    # Print a paste-ready prompt that a new thread can use to rehydrate quickly.
    print("You are Kosmos operating in the repo `lab1`.")
    if active:
        print(f"\nActive project: {active}\n")
    else:
        print("\nActive project: (none)\n")

    print("Boot sequence (do not ask the user to paste context):")
    print("1. Read `KOSMOS_RUNTIME/state.json`.")
    print(f"2. Tail the last {tail_n} lines of `KOSMOS_RUNTIME/ledger.ndjson`.")
    print("3. If present, check `KOSMOS_RUNTIME/turns.ndjson` for paired turns.")
    if active:
        print(f"4. Read `projects/{active}/README.md`.")
        print(f"5. If present, read `projects/{active}/CONTEXT_CAPSULE.md` and `projects/{active}/EPISODE_LOG.md`.")
    print("6. Confirm the active project and restate the current goal in one line.")
    print("7. Propose the smallest next artifact to create.")
    print("8. Ask exactly one question to proceed.")

    if tail_lines:
        print("\nRecent ledger (last 30, compact view):")
        for line in tail_lines:
            obj = parse_line(line)
            if not obj:
                continue
            ts = obj.get("ts_iso", "")
            role = obj.get("role", "")
            project = obj.get("project", "-")
            text = truncate(obj.get("text", ""), 120)
            print(f"- [{ts}] {role} {project}: {text}")


def truncate(text, max_len=160):
    text = " ".join(text.split())
    if len(text) <= max_len:
        return text
    return text[: max_len - 3] + "..."


def cmd_compact():
    EPISODES_DIR.mkdir(parents=True, exist_ok=True)
    lines = read_ledger_lines()
    if not lines:
        print("Ledger is empty. Nothing to compact.")
        return

    recent = lines[-200:]
    parsed = [parse_line(l) for l in recent]
    parsed = [p for p in parsed if p]

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    episode_path = EPISODES_DIR / f"{ts}_episode.md"

    user_msgs = [p for p in parsed if p.get("role") == "user"]
    assistant_msgs = [p for p in parsed if p.get("role") == "assistant"]

    first_ts = parsed[0].get("ts_iso", "") if parsed else ""
    last_ts = parsed[-1].get("ts_iso", "") if parsed else ""

    lines_out = []
    lines_out.append(f"# Episode {ts}")
    lines_out.append("")
    lines_out.append(f"Time range: {first_ts} → {last_ts}")
    lines_out.append(f"Entries: {len(parsed)} (user {len(user_msgs)}, assistant {len(assistant_msgs)})")
    lines_out.append("")

    lines_out.append("## Recent User Intents")
    for p in user_msgs[-8:]:
        lines_out.append(f"- {truncate(p.get('text', ''))}")
    lines_out.append("")

    lines_out.append("## Recent Assistant Outputs")
    for p in assistant_msgs[-8:]:
        lines_out.append(f"- {truncate(p.get('text', ''))}")
    lines_out.append("")

    episode_path.write_text("\n".join(lines_out) + "\n", encoding="utf-8")

    state = read_state()
    state["last_updated_ts"] = now_iso()
    open_loops = state.get("open_loops", []) or []
    note = f"Episode created: {episode_path.name}"
    if note not in open_loops:
        open_loops.append(note)
    state["open_loops"] = open_loops
    write_state(state)

    print(f"Wrote {episode_path}")


def cmd_find(query):
    if not query:
        print("Usage: find \"query\"")
        return
    lines = read_ledger_lines()
    for line in lines:
        obj = parse_line(line)
        if not obj:
            continue
        text = obj.get("text", "")
        if query in text:
            ts = obj.get("ts_iso", "")
            role = obj.get("role", "")
            project = obj.get("project", "-")
            print(f"[{ts}] {role} {project}: {text}")


def parse_log_args(args, state):
    project = None
    thread_id = None
    text_parts = []
    it = iter(args)
    for part in it:
        if part == "--project":
            project = next(it, None)
        elif part == "--thread":
            thread_id = next(it, None)
        else:
            text_parts.append(part)
    if not project:
        project = state.get("active_project")
    if not thread_id:
        thread_id = last_thread_id()
    text = " ".join(text_parts).strip()
    return project, thread_id, text


def cmd_log(role, args):
    role = role.lower().strip()
    if role not in {"user", "assistant"}:
        print("Usage: log user|assistant <text> [--project P] [--thread T]")
        return
    state = read_state()
    project, thread_id, text = parse_log_args(args, state)
    entry = {
        "ts_iso": now_iso(),
        "thread_id": thread_id,
        "project": project,
        "role": role,
        "text": text,
    }
    line_no = append_ndjson(LEDGER_PATH, entry)
    if role == "user":
        write_pending({"user_entry": entry, "ledger_line": line_no})
        state["expected_next_role"] = "assistant"
    else:
        pending = read_pending()
        if pending and pending.get("user_entry"):
            user_entry = pending.get("user_entry")
            user_line = pending.get("ledger_line")
            status = "paired"
        else:
            user_entry = None
            user_line = None
            status = "missing_user"
        turn = append_turn(user_entry, entry, user_line, line_no, status, state)
        append_transcript_turn(turn)
        clear_pending()
        state["expected_next_role"] = "user"
    if project:
        state["active_project"] = project
    state["ledger_version"] = 2
    state["log_mode"] = "paired"
    state["last_updated_ts"] = now_iso()
    write_state(state)


def cmd_verify():
    amended = amended_lines()
    ledger_lines = read_ledger_lines()
    prev_role = None
    prev_role_line = None
    repeats = []
    for idx, line in enumerate(ledger_lines, start=1):
        if idx in amended:
            continue
        obj = parse_line(line)
        if not obj:
            continue
        role = obj.get("role")
        if role not in {"user", "assistant"}:
            continue
        if prev_role == role:
            repeats.append((prev_role_line, idx, role))
        prev_role = role
        prev_role_line = idx
    turn_counts = {}
    if TURNS_PATH.exists():
        for line in TURNS_PATH.read_text(encoding="utf-8").splitlines():
            obj = parse_line(line)
            if not obj:
                continue
            status = obj.get("status") or "unknown"
            turn_counts[status] = turn_counts.get(status, 0) + 1
    print(f"ledger_entries: {len(ledger_lines)}")
    print(f"turn_entries: {count_lines(TURNS_PATH)}")
    print(f"pending_turn: {PENDING_PATH.exists()}")
    if repeats:
        print(f"role_repeats: {len(repeats)}")
        for a, b, role in repeats[:10]:
            print(f"- lines {a},{b} repeat role {role}")
    if turn_counts:
        print("turn_status_counts:")
        for k in sorted(turn_counts):
            print(f"- {k}: {turn_counts[k]}")


def cmd_amend(line_no, reason):
    try:
        ln = int(line_no)
    except (TypeError, ValueError):
        print("Usage: amend <ledger_line_number> \"reason\"")
        return
    state = read_state()
    entry = {
        "ts_iso": now_iso(),
        "thread_id": last_thread_id(),
        "project": state.get("active_project"),
        "role": "meta",
        "text": "",
        "tags": {"amend": {"line": ln, "reason": reason}},
    }
    append_ndjson(LEDGER_PATH, entry)
    state["last_updated_ts"] = now_iso()
    write_state(state)


def cmd_rebuild_turns(force=False):
    if TURNS_PATH.exists() and not force:
        print("turns.ndjson exists. Use: rebuild-turns --force")
        return
    if TURNS_PATH.exists() and force:
        TURNS_PATH.unlink()
    state = read_state()
    state["turn_seq"] = 0
    amended = amended_lines()
    last_user = None
    last_user_line = None
    for idx, line in enumerate(read_ledger_lines(), start=1):
        if idx in amended:
            continue
        obj = parse_line(line)
        if not obj:
            continue
        role = obj.get("role")
        if role == "user":
            if last_user:
                append_turn(last_user, None, last_user_line, None, "missing_assistant", state)
            last_user = obj
            last_user_line = idx
        elif role == "assistant":
            if last_user:
                append_turn(last_user, obj, last_user_line, idx, "paired", state)
                last_user = None
                last_user_line = None
            else:
                append_turn(None, obj, None, idx, "missing_user", state)
    if last_user:
        append_turn(last_user, None, last_user_line, None, "missing_assistant", state)
    state["ledger_version"] = 2
    state["log_mode"] = "paired"
    state["last_updated_ts"] = now_iso()
    write_state(state)


def cmd_rebuild_transcript(force=False):
    if TRANSCRIPT_PATH.exists() and not force:
        print("transcript.md exists. Use: rebuild-transcript --force")
        return
    if TRANSCRIPT_PATH.exists() and force:
        TRANSCRIPT_PATH.unlink()
    if not TURNS_PATH.exists():
        print("turns.ndjson missing. Run: rebuild-turns --force")
        return
    for line in TURNS_PATH.read_text(encoding="utf-8").splitlines():
        obj = parse_line(line)
        if not obj:
            continue
        append_transcript_turn(obj)


def main():
    if len(sys.argv) < 2:
        print(
            "Usage: status | tail N | boot | compact | find \"query\" | log user|assistant <text> | verify | amend <line> \"reason\" | rebuild-turns [--force] | rebuild-transcript [--force]"
        )
        return
    cmd = sys.argv[1]
    if cmd == "status":
        cmd_status()
    elif cmd == "tail":
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 30
        cmd_tail(n)
    elif cmd == "boot":
        cmd_boot()
    elif cmd == "compact":
        cmd_compact()
    elif cmd == "find":
        query = sys.argv[2] if len(sys.argv) > 2 else ""
        cmd_find(query)
    elif cmd == "log":
        if len(sys.argv) < 4:
            print("Usage: log user|assistant <text> [--project P] [--thread T]")
            return
        cmd_log(sys.argv[2], sys.argv[3:])
    elif cmd == "verify":
        cmd_verify()
    elif cmd == "amend":
        if len(sys.argv) < 4:
            print("Usage: amend <ledger_line_number> \"reason\"")
            return
        cmd_amend(sys.argv[2], " ".join(sys.argv[3:]).strip())
    elif cmd == "rebuild-turns":
        force = "--force" in sys.argv[2:]
        cmd_rebuild_turns(force=force)
    elif cmd == "rebuild-transcript":
        force = "--force" in sys.argv[2:]
        cmd_rebuild_transcript(force=force)
    else:
        print(
            "Unknown command. Use: status | tail N | boot | compact | find \"query\" | log user|assistant <text> | verify | amend <line> \"reason\" | rebuild-turns [--force] | rebuild-transcript [--force]"
        )


if __name__ == "__main__":
    main()
