#!/usr/bin/env python3
import contextlib
import fcntl
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
RUNTIME_DIR = BASE_DIR / "runtime"
LEDGER_PATH = RUNTIME_DIR / "ledger.ndjson"
TURNS_PATH = RUNTIME_DIR / "turns.ndjson"
HASHLOG_PATH = RUNTIME_DIR / "hashlog.ndjson"
PENDING_PATH = RUNTIME_DIR / "pending_turn.json"
NOTEBOOK_PATH = RUNTIME_DIR / "LIVE_NOTEBOOK.md"
VERBATIM_PATH = RUNTIME_DIR / "VERBATIM.log"
TRANSCRIPT_PATH = RUNTIME_DIR / "LIVE_TRANSCRIPT.txt"
LOCK_PATH = RUNTIME_DIR / ".lock"


def now_iso():
    return datetime.now().astimezone().isoformat()


def now_human():
    return datetime.now().astimezone().strftime("%A, %B %d, %Y at %I:%M %p %Z")


def ensure_runtime():
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    if not NOTEBOOK_PATH.exists():
        NOTEBOOK_PATH.write_text(
            "# Live Notebook (Kosmos 1.1)\n\n"
            "This file grows forever. Each section is a Turn (Human + AI).\n\n",
            encoding="utf-8",
        )
    if not TRANSCRIPT_PATH.exists():
        TRANSCRIPT_PATH.write_text(
            "Kosmos 1.1 — Live Transcript\n"
            "This file grows forever. It contains Human and AI messages verbatim.\n\n",
            encoding="utf-8",
        )
    if not VERBATIM_PATH.exists():
        VERBATIM_PATH.write_bytes(b"")


@contextlib.contextmanager
def runtime_lock():
    ensure_runtime()
    with LOCK_PATH.open("a", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def read_lines(path):
    if not path.exists():
        return []
    return path.read_text(encoding="utf-8").splitlines()


def append_ndjson(path, obj):
    line_no = len(read_lines(path)) + 1
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")
    return line_no


def last_thread_id():
    for line in reversed(read_lines(LEDGER_PATH)):
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        tid = obj.get("thread_id")
        if tid:
            return tid
    return datetime.now().strftime("%Y%m%dT%H%M%SZ")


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


def write_pending(obj):
    PENDING_PATH.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def clear_pending():
    if PENDING_PATH.exists():
        PENDING_PATH.unlink()


def last_hash():
    for line in reversed(read_lines(HASHLOG_PATH)):
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        h = obj.get("entry_hash")
        if h:
            return h
    return "0" * 64


def hash_entry(prev_hash, entry):
    payload = json.dumps(entry, ensure_ascii=False, sort_keys=True)
    h = hashlib.sha256()
    h.update(prev_hash.encode("utf-8"))
    h.update(payload.encode("utf-8"))
    return h.hexdigest()


def append_hashlog(ledger_line, entry):
    prev = last_hash()
    entry_hash = hash_entry(prev, entry)
    row = {
        "ledger_line": ledger_line,
        "prev_hash": prev,
        "entry_hash": entry_hash,
        "ts_iso": now_iso(),
    }
    append_ndjson(HASHLOG_PATH, row)


def next_turn_seq():
    return len(read_lines(TURNS_PATH)) + 1


def format_raw(text):
    if text is None:
        return ""
    return text.replace("\r\n", "\n").replace("\r", "\n")


def append_notebook(turn):
    header_bits = [
        f"Turn {turn['turn_id']}",
        f"project={turn.get('project') or '-'}",
        f"status={turn.get('status')}",
    ]
    if turn.get("ts_user"):
        header_bits.append(f"user_ts={turn['ts_user']}")
    if turn.get("ts_assistant"):
        header_bits.append(f"assistant_ts={turn['ts_assistant']}")
    header = " • ".join(header_bits)

    chunk = []
    chunk.append(f"## {header}\n\n")
    chunk.append("### Human\n")
    user_text = format_raw(turn.get("user_text"))
    chunk.append(user_text)
    if not user_text.endswith("\n"):
        chunk.append("\n")
    chunk.append("\n### AI\n")
    assistant_text = format_raw(turn.get("assistant_text"))
    chunk.append(assistant_text)
    if not assistant_text.endswith("\n"):
        chunk.append("\n")
    chunk.append("\n---\n\n")
    with NOTEBOOK_PATH.open("a", encoding="utf-8") as f:
        f.write("".join(chunk))


def append_transcript(turn):
    user_text = turn.get("user_text") or ""
    assistant_text = turn.get("assistant_text") or ""

    header_bits = [
        f"Turn {turn['turn_id']}",
        f"project={turn.get('project') or '-'}",
        f"status={turn.get('status')}",
    ]
    if turn.get("ts_user"):
        header_bits.append(f"user_ts={turn['ts_user']}")
    if turn.get("ts_assistant"):
        header_bits.append(f"assistant_ts={turn['ts_assistant']}")
    header = " | ".join(header_bits)

    chunk = []
    chunk.append(f"=== {header}\n")
    chunk.append("HUMAN:\n")
    chunk.append(user_text)
    chunk.append("\n\nAI:\n")
    chunk.append(assistant_text)
    chunk.append("\n\n---\n\n")
    with TRANSCRIPT_PATH.open("a", encoding="utf-8") as f:
        f.write("".join(chunk))


def append_verbatim(turn):
    user_text = turn.get("user_text") or ""
    assistant_text = turn.get("assistant_text") or ""
    user_bytes = user_text.encode("utf-8", errors="surrogateescape")
    assistant_bytes = assistant_text.encode("utf-8", errors="surrogateescape")

    header = f"@turn {turn.get('turn_id')} status={turn.get('status')} project={turn.get('project')}\n"
    with VERBATIM_PATH.open("ab") as f:
        f.write(header.encode("utf-8"))
        f.write(f"@human {len(user_bytes)}\n".encode("utf-8"))
        f.write(user_bytes)
        f.write(b"\n")
        f.write(f"@ai {len(assistant_bytes)}\n".encode("utf-8"))
        f.write(assistant_bytes)
        f.write(b"\n")
        f.write(b"@end\n")


def append_turn(user_entry, assistant_entry, user_line, assistant_line, status):
    seq = next_turn_seq()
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
    turn = {
        "turn_id": turn_id,
        "seq": seq,
        "thread_id": thread_id,
        "project": project,
        "ts_user": user_entry.get("ts_iso") if user_entry else None,
        "ts_assistant": assistant_entry.get("ts_iso") if assistant_entry else None,
        "user_text": user_entry.get("text") if user_entry else None,
        "assistant_text": assistant_entry.get("text") if assistant_entry else None,
        "ledger_user_line": user_line,
        "ledger_assistant_line": assistant_line,
        "status": status,
    }
    append_ndjson(TURNS_PATH, turn)
    append_notebook(turn)
    append_transcript(turn)
    append_verbatim(turn)


def cmd_init():
    with runtime_lock():
        for path in [LEDGER_PATH, TURNS_PATH, HASHLOG_PATH]:
            if not path.exists():
                path.write_text("", encoding="utf-8")
        if not NOTEBOOK_PATH.exists():
            NOTEBOOK_PATH.write_text("# Live Notebook (Kosmos 1.1)\n\n", encoding="utf-8")
        if not TRANSCRIPT_PATH.exists():
            TRANSCRIPT_PATH.write_text("Kosmos 1.1 — Live Transcript\n\n", encoding="utf-8")
        if not VERBATIM_PATH.exists():
            VERBATIM_PATH.write_bytes(b"")
        print(f"Initialized runtime at {RUNTIME_DIR}")


def cmd_log(role, args):
    role = role.lower().strip()
    if role not in {"user", "assistant"}:
        print("Usage: log user|assistant <text> [--project P] [--thread T] [--author A]")
        return
    project = None
    thread_id = None
    author = "Human" if role == "user" else "AI"
    text_parts = []
    use_stdin = False
    it = iter(args)
    for part in it:
        if part == "--project":
            project = next(it, None)
        elif part == "--thread":
            thread_id = next(it, None)
        elif part == "--author":
            author = next(it, author)
        elif part == "--stdin":
            use_stdin = True
        else:
            text_parts.append(part)
    if not project:
        project = "Kosmos1.1"
    if not thread_id:
        thread_id = last_thread_id()
    if use_stdin:
        raw = sys.stdin.buffer.read()
        text = raw.decode("utf-8", errors="surrogateescape")
    else:
        text = " ".join(text_parts)
    log_message(role, text, project=project, thread_id=thread_id, author=author)


def log_message(role, text, project=None, thread_id=None, author=None):
    role = role.lower().strip()
    if role not in {"user", "assistant"}:
        raise ValueError("role must be 'user' or 'assistant'")
    with runtime_lock():
        if not project:
            project = "Kosmos1.1"
        if not thread_id:
            thread_id = last_thread_id()
        if not author:
            author = "Human" if role == "user" else "AI"
        entry = {
            "ts_iso": now_iso(),
            "ts_human": now_human(),
            "thread_id": thread_id,
            "project": project,
            "role": role,
            "author": author,
            "text": text,
        }
        line_no = append_ndjson(LEDGER_PATH, entry)
        append_hashlog(line_no, entry)

        if role == "user":
            pending = read_pending()
            if pending and pending.get("entry"):
                append_turn(pending["entry"], None, pending.get("ledger_line"), None, "missing_assistant")
            write_pending({"entry": entry, "ledger_line": line_no})
        else:
            pending = read_pending()
            if pending and pending.get("entry"):
                append_turn(pending["entry"], entry, pending.get("ledger_line"), line_no, "paired")
                clear_pending()
            else:
                append_turn(None, entry, None, line_no, "missing_user")
        return entry


def cmd_status():
    ensure_runtime()
    print(
        json.dumps(
            {
                "runtime_dir": str(RUNTIME_DIR),
                "ledger_entries": len(read_lines(LEDGER_PATH)),
                "turn_entries": len(read_lines(TURNS_PATH)),
                "hash_entries": len(read_lines(HASHLOG_PATH)),
                "pending_turn": PENDING_PATH.exists(),
                "notebook": str(NOTEBOOK_PATH),
                "live_transcript": str(TRANSCRIPT_PATH),
                "verbatim_log": str(VERBATIM_PATH),
            },
            indent=2,
        )
    )


def cmd_verify():
    with runtime_lock():
        ledger_lines = read_lines(LEDGER_PATH)
        hash_lines = read_lines(HASHLOG_PATH)
        if len(hash_lines) != len(ledger_lines):
            print(f"hash_entries: {len(hash_lines)} does not match ledger_entries: {len(ledger_lines)}")
            return
        prev = "0" * 64
        for i, line in enumerate(ledger_lines):
            if not line.strip():
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                print(f"ledger_line {i+1}: invalid JSON")
                return
            expected = hash_entry(prev, entry)
            try:
                hrow = json.loads(hash_lines[i])
            except json.JSONDecodeError:
                print(f"hashlog_line {i+1}: invalid JSON")
                return
            if hrow.get("prev_hash") != prev:
                print(f"hash chain fork at ledger_line {i+1}")
                return
            if hrow.get("entry_hash") != expected:
                print(f"hash mismatch at ledger_line {i+1}")
                return
            prev = expected
        print("verify: ok")


def cmd_rebuild_transcript(force=False):
    with runtime_lock():
        if (NOTEBOOK_PATH.exists() or TRANSCRIPT_PATH.exists()) and not force:
            print("Transcript files exist. Use: rebuild-transcript --force")
            return
        NOTEBOOK_PATH.write_text(
            "# Live Notebook (Kosmos 1.1)\n\nThis file grows forever. Each section is a Turn (Human + AI).\n\n",
            encoding="utf-8",
        )
        TRANSCRIPT_PATH.write_text(
            "Kosmos 1.1 — Live Transcript\n"
            "This file grows forever. It contains Human and AI messages verbatim.\n\n",
            encoding="utf-8",
        )
        for line in read_lines(TURNS_PATH):
            if not line.strip():
                continue
            try:
                turn = json.loads(line)
            except json.JSONDecodeError:
                continue
            append_notebook(turn)
            append_transcript(turn)


def cmd_rebuild_turns(force=False):
    with runtime_lock():
        if TURNS_PATH.exists() and not force:
            print("turns.ndjson exists. Use: rebuild-turns --force")
            return
        if TURNS_PATH.exists():
            TURNS_PATH.unlink()
        clear_pending()
        pending = None
        pending_line = None
        for idx, line in enumerate(read_lines(LEDGER_PATH), start=1):
            if not line.strip():
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            role = entry.get("role")
            if role == "user":
                if pending:
                    append_turn(pending, None, pending_line, None, "missing_assistant")
                pending = entry
                pending_line = idx
            elif role == "assistant":
                if pending:
                    append_turn(pending, entry, pending_line, idx, "paired")
                    pending = None
                    pending_line = None
                else:
                    append_turn(None, entry, None, idx, "missing_user")
        if pending:
            append_turn(pending, None, pending_line, None, "missing_assistant")


def cmd_tail(n):
    ensure_runtime()
    lines = read_lines(LEDGER_PATH)
    for line in lines[-n:]:
        print(line)


def cmd_amend(line_no, reason):
    with runtime_lock():
        try:
            ln = int(line_no)
        except (TypeError, ValueError):
            print("Usage: amend <ledger_line_number> \"reason\"")
            return
        entry = {
            "ts_iso": now_iso(),
            "ts_human": now_human(),
            "thread_id": last_thread_id(),
            "project": "Kosmos1.1",
            "role": "meta",
            "author": "System",
            "text": "",
            "amend": {"line": ln, "reason": reason},
        }
        line_no = append_ndjson(LEDGER_PATH, entry)
        append_hashlog(line_no, entry)


def cmd_rebuild_hashlog(force=False):
    with runtime_lock():
        if HASHLOG_PATH.exists() and not force:
            print("hashlog.ndjson exists. Use: rebuild-hashlog --force")
            return
        if HASHLOG_PATH.exists():
            HASHLOG_PATH.unlink()
        prev = "0" * 64
        for idx, line in enumerate(read_lines(LEDGER_PATH), start=1):
            if not line.strip():
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            entry_hash = hash_entry(prev, entry)
            row = {"ledger_line": idx, "prev_hash": prev, "entry_hash": entry_hash, "ts_iso": now_iso()}
            append_ndjson(HASHLOG_PATH, row)
            prev = entry_hash


def cmd_rebuild_verbatim(force=False):
    with runtime_lock():
        if VERBATIM_PATH.exists() and not force:
            print("VERBATIM.log exists. Use: rebuild-verbatim --force")
            return
        if VERBATIM_PATH.exists():
            VERBATIM_PATH.unlink()
        for line in read_lines(TURNS_PATH):
            if not line.strip():
                continue
            try:
                turn = json.loads(line)
            except json.JSONDecodeError:
                continue
            append_verbatim(turn)


def main():
    if len(sys.argv) < 2:
        print(
            "Usage: init | log user|assistant <text> [--stdin] | status | verify | tail N | rebuild-transcript [--force] | rebuild-turns [--force] | rebuild-hashlog [--force] | rebuild-verbatim [--force] | amend <line> \"reason\""
        )
        return
    cmd = sys.argv[1]
    if cmd == "init":
        cmd_init()
    elif cmd == "log":
        if len(sys.argv) < 4:
            print("Usage: log user|assistant <text> [--project P] [--thread T] [--author A]")
            return
        cmd_log(sys.argv[2], sys.argv[3:])
    elif cmd == "status":
        cmd_status()
    elif cmd == "verify":
        cmd_verify()
    elif cmd == "tail":
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 20
        cmd_tail(n)
    elif cmd == "rebuild-transcript":
        force = "--force" in sys.argv[2:]
        cmd_rebuild_transcript(force=force)
    elif cmd == "rebuild-turns":
        force = "--force" in sys.argv[2:]
        cmd_rebuild_turns(force=force)
    elif cmd == "rebuild-hashlog":
        force = "--force" in sys.argv[2:]
        cmd_rebuild_hashlog(force=force)
    elif cmd == "rebuild-verbatim":
        force = "--force" in sys.argv[2:]
        cmd_rebuild_verbatim(force=force)
    elif cmd == "amend":
        if len(sys.argv) < 4:
            print("Usage: amend <ledger_line_number> \"reason\"")
            return
        cmd_amend(sys.argv[2], " ".join(sys.argv[3:]).strip())
    else:
        print("Unknown command. Run without args for help.")


if __name__ == "__main__":
    main()
