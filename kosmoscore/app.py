#!/usr/bin/env python3
import argparse
import json
import os
import re
import shlex
import subprocess
import tempfile
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from shutil import which
from urllib.parse import urlparse

BASE_DIR = Path(__file__).resolve().parent
UI_DIR = BASE_DIR / "ui"
RUNTIME_DIR = BASE_DIR / "runtime"
LOG_PATH = RUNTIME_DIR / "log.ndjson"
UNDO_DIR = RUNTIME_DIR / "undo"

SAFE_CMDS = {"ls", "pwd", "whoami", "date", "cat", "head", "tail", "wc", "stat"}
UNSAFE_TOKENS = {">", ">>", "|", ";", "&&", "||", "$(", "`"}


def now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def ensure_runtime():
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    UNDO_DIR.mkdir(parents=True, exist_ok=True)
    if not LOG_PATH.exists():
        LOG_PATH.write_text("", encoding="utf-8")


def append_log(entry):
    entry = dict(entry)
    entry["id"] = entry.get("id") or str(uuid.uuid4())
    entry["ts"] = entry.get("ts") or now_iso()
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def read_log():
    ensure_runtime()
    items = []
    for line in LOG_PATH.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            items.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return items


def build_context(max_turns=6):
    events = read_log()
    turns = []
    for e in reversed(events):
        if e.get("type") == "message" and e.get("role") in {"user", "assistant"}:
            turns.append(e)
        if len(turns) >= max_turns * 2:
            break
    turns = list(reversed(turns))
    parts = ["KOSMOS CONTEXT (evidence-only):"]
    for t in turns:
        role = t.get("role", "")
        parts.append(f"{role.upper()}: {t.get('text','')}")
    parts.append("Rule: Use only evidence from the log above. If missing, ask.")
    return "\n".join(parts)


def find_codex_bin():
    env_bin = os.environ.get("KOSMOS_CODEX_BIN")
    if env_bin:
        return env_bin
    path_bin = which("codex")
    if path_bin:
        return path_bin
    fallback = "/Applications/Codex.app/Contents/Resources/codex"
    if Path(fallback).exists():
        return fallback
    return "codex"


def codex_prompt(user_text, context):
    tool_rules = (
        "If a tool is needed, use one of these blocks exactly:\n"
        "```tool read\n<path>\n```\n"
        "```tool write\n<path>\n<content>\n```\n"
        "```tool shell\n<command>\n```\n"
        "Only include tool blocks when needed. Otherwise answer normally."
    )
    return f"{tool_rules}\n\n{context}\n\nUSER:\n{user_text}"


def run_codex(prompt, cwd, codex_bin, codex_home, timeout):
    tmp = tempfile.NamedTemporaryFile(delete=False)
    tmp_path = tmp.name
    tmp.close()
    cmd = [codex_bin, "exec", "--json", "--output-last-message", tmp_path, "-C", str(cwd)]
    cmd += [prompt]
    env = os.environ.copy()
    if codex_home:
        env["CODEX_HOME"] = str(codex_home)
    proc = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=timeout)
    output_text = ""
    if Path(tmp_path).exists():
        output_text = Path(tmp_path).read_text(encoding="utf-8", errors="replace")
        Path(tmp_path).unlink(missing_ok=True)
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()
        if not detail:
            detail = "Codex returned a non-zero exit code."
        return None, detail
    if output_text.strip():
        return output_text, None
    return None, "Codex produced no assistant message."


TOOL_RE = re.compile(r"```tool\s*(read|write|shell)\s*\n([\s\S]*?)```", re.IGNORECASE)


def parse_tools(text):
    tools = []
    for match in TOOL_RE.finditer(text or ""):
        kind = match.group(1).lower().strip()
        body = (match.group(2) or "").strip()
        tools.append({"kind": kind, "body": body})
    return tools


def is_safe_shell(cmd):
    for token in UNSAFE_TOKENS:
        if token in cmd:
            return False
    try:
        parts = shlex.split(cmd)
    except ValueError:
        return False
    if not parts:
        return False
    return parts[0] in SAFE_CMDS


def run_shell(cmd, cwd, timeout):
    proc = subprocess.run(
        cmd,
        shell=True,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    return proc.returncode, proc.stdout or "", proc.stderr or ""


def run_read(path):
    try:
        content = Path(path).read_text(encoding="utf-8")
        return True, content
    except Exception:
        return False, "Could not read that file."


def run_write(path, content):
    try:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        backup = None
        if target.exists():
            backup_name = f"{target.name}.{uuid.uuid4().hex}.bak"
            backup = UNDO_DIR / backup_name
            backup.write_bytes(target.read_bytes())
        target.write_text(content, encoding="utf-8")
        return True, backup
    except Exception:
        return False, None


def undo_last():
    events = read_log()
    undone = set()
    for e in events:
        if e.get("type") == "undo" and e.get("undo_of"):
            undone.add(e["undo_of"])
    for e in reversed(events):
        if e.get("type") != "tool":
            continue
        undo_token = e.get("undo_token")
        if not undo_token or undo_token in undone:
            continue
        if e.get("tool", {}).get("kind") != "write":
            continue
        backup = e.get("tool", {}).get("backup")
        path = e.get("tool", {}).get("path")
        if not path:
            continue
        try:
            target = Path(path)
            if backup and Path(backup).exists():
                target.write_bytes(Path(backup).read_bytes())
            else:
                if target.exists():
                    target.unlink()
            append_log({"type": "undo", "undo_of": undo_token, "text": f"Undid write to {path}"})
            return True, f"Undid last write to {path}"
        except Exception:
            return False, "Could not undo the last write."
    return False, "Nothing to undo."


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, payload, content_type="application/json"):
        body = payload if isinstance(payload, (bytes, bytearray)) else json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        return json.loads(raw.decode("utf-8"))

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path in {"/", "/index.html"}:
            content = (UI_DIR / "index.html").read_text(encoding="utf-8")
            self._send(200, content.encode("utf-8"), "text/html; charset=utf-8")
            return
        if parsed.path == "/app.js":
            content = (UI_DIR / "app.js").read_text(encoding="utf-8")
            self._send(200, content.encode("utf-8"), "application/javascript; charset=utf-8")
            return
        if parsed.path == "/style.css":
            content = (UI_DIR / "style.css").read_text(encoding="utf-8")
            self._send(200, content.encode("utf-8"), "text/css; charset=utf-8")
            return
        if parsed.path == "/api/log":
            self._send(200, {"log": read_log(), "log_path": str(LOG_PATH)})
            return
        self._send(404, {"error": "not found"})

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/send":
            data = self._read_json()
            text = data.get("text", "")
            if not text.strip():
                self._send(400, {"error": "empty message", "next_step": "Type a message and press Send."})
                return
            append_log({"type": "message", "role": "user", "text": text})
            context = build_context()
            prompt = codex_prompt(text, context)
            assistant_text, error = run_codex(
                prompt,
                cwd=SETTINGS["cwd"],
                codex_bin=SETTINGS["codex_bin"],
                codex_home=SETTINGS["codex_home"],
                timeout=SETTINGS["timeout"],
            )
            if error:
                msg = "That didn’t work. Next step: try again."
                append_log({"type": "message", "role": "assistant", "text": msg})
                self._send(200, {"assistant_text": msg, "auto_outputs": [], "auto_ran": []})
                return

            append_log({"type": "message", "role": "assistant", "text": assistant_text})

            auto_outputs = []
            auto_ran = []
            for tool in parse_tools(assistant_text):
                kind = tool["kind"]
                body = tool["body"]
                if kind == "read":
                    ok, content = run_read(body)
                    out = content if ok else "Could not read that file."
                    append_log(
                        {
                            "type": "tool",
                            "tool": {"kind": "read", "path": body, "status": "ok" if ok else "error"},
                            "text": out,
                        }
                    )
                    auto_outputs.append(out)
                    auto_ran.append(f"read:{body}")
                elif kind == "write":
                    path, _, content = body.partition("\n")
                    ok, backup = run_write(path.strip(), content)
                    out = "Wrote file." if ok else "Could not write that file."
                    undo_token = str(uuid.uuid4()) if ok else None
                    append_log(
                        {
                            "type": "tool",
                            "tool": {
                                "kind": "write",
                                "path": path.strip(),
                                "status": "ok" if ok else "error",
                                "backup": str(backup) if backup else None,
                            },
                            "undo_token": undo_token,
                            "text": out,
                        }
                    )
                    auto_outputs.append(out)
                    auto_ran.append(f"write:{path.strip()}")
                elif kind == "shell":
                    cmd = body
                    if is_safe_shell(cmd):
                        rc, out, err = run_shell(cmd, cwd=SETTINGS["cwd"], timeout=SETTINGS["timeout"])
                        text_out = (out + err).strip() or "(no output)"
                        append_log(
                            {
                                "type": "tool",
                                "tool": {"kind": "shell", "cmd": cmd, "status": "ok" if rc == 0 else "error"},
                                "text": text_out,
                            }
                        )
                        auto_outputs.append(text_out)
                        auto_ran.append(cmd)

            self._send(
                200,
                {
                    "assistant_text": assistant_text,
                    "auto_outputs": auto_outputs,
                    "auto_ran": auto_ran,
                },
            )
            return

        if parsed.path == "/api/run_shell":
            data = self._read_json()
            cmd = (data.get("cmd") or "").strip()
            if not cmd:
                self._send(400, {"error": "empty command", "next_step": "Edit the command and try again."})
                return
            rc, out, err = run_shell(cmd, cwd=SETTINGS["cwd"], timeout=SETTINGS["timeout"])
            text_out = (out + err).strip() or "(no output)"
            append_log(
                {
                    "type": "tool",
                    "tool": {"kind": "shell", "cmd": cmd, "status": "ok" if rc == 0 else "error"},
                    "text": text_out,
                }
            )
            self._send(200, {"text": text_out})
            return

        if parsed.path == "/api/undo":
            ok, msg = undo_last()
            if not ok:
                self._send(200, {"text": msg})
                return
            self._send(200, {"text": msg})
            return

        self._send(404, {"error": "not found", "next_step": "Go back and try again."})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--cwd", default=str(BASE_DIR.parent))
    parser.add_argument("--codex-bin", default=None)
    parser.add_argument("--codex-home", default=None)
    parser.add_argument("--timeout", type=int, default=600)
    args = parser.parse_args()

    ensure_runtime()
    SETTINGS["cwd"] = Path(args.cwd)
    SETTINGS["codex_bin"] = args.codex_bin or find_codex_bin()
    SETTINGS["codex_home"] = Path(args.codex_home) if args.codex_home else None
    SETTINGS["timeout"] = args.timeout

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Kosmos Core running at http://{args.host}:{args.port}")
    server.serve_forever()


SETTINGS = {
    "cwd": BASE_DIR.parent,
    "codex_bin": find_codex_bin(),
    "codex_home": None,
    "timeout": 600,
}


if __name__ == "__main__":
    main()
