#!/usr/bin/env python3
import argparse
import json
import os
import subprocess
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from shutil import which
from urllib.parse import urlparse
from uuid import uuid4

from kosmos12_runtime import TRANSCRIPT_PATH, build_context, ensure_runtime, log_message

BASE_DIR = Path(__file__).resolve().parent
UI_DIR = BASE_DIR / "ui"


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


def tool_instructions():
    return (
        "KOSMOS TOOL MODE:\n"
        "If a terminal command is needed, include a block exactly like:\n"
        "```tool shell\n"
        "<command>\n"
        "```\n"
        "Only include tool blocks when a command is needed.\n"
    )


def run_codex(prompt, thread_id, cwd, model, codex_bin, codex_home, timeout, context_turns, tool_mode):
    context = build_context(thread_id=thread_id, limit=context_turns)
    final_prompt = f"{context}\n\nUSER:\n{prompt}"
    if tool_mode:
        final_prompt = tool_instructions() + "\n\n" + final_prompt

    tmp = tempfile.NamedTemporaryFile(delete=False)
    tmp_path = tmp.name
    tmp.close()
    cmd = [codex_bin, "exec", "--json", "--output-last-message", tmp_path, "-C", str(cwd)]
    if model:
        cmd += ["-m", model]
    cmd += [final_prompt]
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
        if parsed.path == "/api/meta":
            self._send(
                200,
                {
                    "transcript_path": str(TRANSCRIPT_PATH),
                },
            )
            return
        if parsed.path == "/api/transcript":
            ensure_runtime()
            data = TRANSCRIPT_PATH.read_bytes()
            self._send(200, data, "text/plain; charset=utf-8")
            return
        self._send(404, {"error": "not found"})

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/new_thread":
            thread_id = uuid4().hex
            self._send(200, {"thread_id": thread_id})
            return
        if parsed.path == "/api/send":
            data = self._read_json()
            text = data.get("text", "")
            thread_id = data.get("thread_id")
            project = data.get("project") or SETTINGS["project"]
            if not text:
                self._send(400, {"error": "empty message"})
                return
            log_message("user", text, project=project, thread_id=thread_id, author="Human")
            assistant_text, error = run_codex(
                text,
                thread_id=thread_id,
                cwd=SETTINGS["cwd"],
                model=SETTINGS["model"],
                codex_bin=SETTINGS["codex_bin"],
                codex_home=SETTINGS["codex_home"],
                timeout=SETTINGS["timeout"],
                context_turns=SETTINGS["context_turns"],
                tool_mode=SETTINGS["tool_mode"],
            )
            if error:
                assistant_text = f"[ERROR] {error}"
                log_message("assistant", assistant_text, project=project, thread_id=thread_id, author="System")
                self._send(200, {"assistant_text": assistant_text, "thread_id": thread_id, "error": True})
                return
            log_message("assistant", assistant_text, project=project, thread_id=thread_id, author="AI")
            self._send(200, {"assistant_text": assistant_text, "thread_id": thread_id})
            return
        if parsed.path == "/api/run_shell":
            data = self._read_json()
            cmd = (data.get("cmd") or "").strip()
            thread_id = data.get("thread_id")
            project = data.get("project") or SETTINGS["project"]
            if not cmd:
                self._send(400, {"error": "empty command"})
                return
            rc, out, err = run_shell(cmd, cwd=SETTINGS["cwd"], timeout=SETTINGS["timeout"])
            tool_text = f"[TOOL shell]\n$ {cmd}\n\n{out}{err}"
            log_message("assistant", tool_text, project=project, thread_id=thread_id, author="Tool")
            self._send(
                200,
                {
                    "returncode": rc,
                    "stdout": out,
                    "stderr": err,
                    "combined": tool_text,
                },
            )
            return
        self._send(404, {"error": "not found"})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--cwd", default=str(BASE_DIR.parent))
    parser.add_argument("--model", default=None)
    parser.add_argument("--project", default="Kosmos1.2")
    parser.add_argument("--codex-bin", default=None)
    parser.add_argument("--codex-home", default=None)
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--context-turns", type=int, default=6)
    parser.add_argument("--tool-mode", action=argparse.BooleanOptionalAction, default=True)
    args = parser.parse_args()

    ensure_runtime()
    SETTINGS["cwd"] = Path(args.cwd)
    SETTINGS["model"] = args.model
    SETTINGS["project"] = args.project
    SETTINGS["codex_bin"] = args.codex_bin or find_codex_bin()
    SETTINGS["codex_home"] = Path(args.codex_home) if args.codex_home else None
    SETTINGS["timeout"] = args.timeout
    SETTINGS["context_turns"] = args.context_turns
    SETTINGS["tool_mode"] = args.tool_mode

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Kosmos 1.2 Surface running at http://{args.host}:{args.port}")
    server.serve_forever()


SETTINGS = {
    "cwd": BASE_DIR.parent,
    "model": None,
    "project": "Kosmos1.2",
    "codex_bin": find_codex_bin(),
    "codex_home": None,
    "timeout": 600,
    "context_turns": 6,
    "tool_mode": True,
}


if __name__ == "__main__":
    main()
