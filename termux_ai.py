#!/usr/bin/env python3
"""
Simple Termux-local assistant API.
- Binds to 127.0.0.1:5000 by default.
- Uses a token stored in ~/.termux_ai_token (600 perms).
- Runs only allowlisted commands and provides mapped termux-api actions.
"""
import os
import shlex
import subprocess
import json
from flask import Flask, request, jsonify, abort
from pathlib import Path
from datetime import datetime

HOME = Path.home()
TOKEN_FILE = HOME / ".termux_ai_token"
if not TOKEN_FILE.exists():
    raise SystemExit("Token file ~/.termux_ai_token not found. Create it and place a strong token inside (chmod 600).")

API_TOKEN = TOKEN_FILE.read_text().strip()

app = Flask(__name__)
LOGFILE = HOME / "termux_ai.log"

# Allowlist: only base commands (no shell metacharacters). Add only what you need.
ALLOWLIST = {
    "ls": ["ls"],
    "uptime": ["uptime"],
    "df": ["df"],
    "free": ["free"],
    "whoami": ["whoami"],
    "id": ["id"],
    "ps": ["ps"],
    "top": ["top"],  # runs in batch mode below
    "getprop": ["getprop"],  # android props
    "termux-battery-status": ["termux-battery-status"],
    "termux-telephony-call": ["termux-telephony-call"],
    "termux-sms-send": ["termux-sms-send"],
    "termux-notification": ["termux-notification"],
    "termux-location": ["termux-location"],
    "input": ["input"],  # be careful: can send keyevents
    "am": ["am"],        # activity manager (be careful)
}

# termux-actions mapping for higher-level calls
def run_subprocess(argv, timeout=30, capture_output=True):
    start = datetime.utcnow().isoformat()
    try:
        if capture_output:
            p = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout, text=True)
            result = {"rc": p.returncode, "stdout": p.stdout, "stderr": p.stderr}
        else:
            p = subprocess.Popen(argv)
            result = {"rc": 0, "pid": p.pid}
    except subprocess.TimeoutExpired as e:
        result = {"rc": -1, "stdout": "", "stderr": f"Timeout: {e}"}
    except Exception as e:
        result = {"rc": -2, "stdout": "", "stderr": str(e)}
    # log
    with open(LOGFILE, "a") as f:
        f.write(json.dumps({"time": start, "argv": argv, "result_rc": result.get("rc")}) + "\n")
    return result

def check_token(req):
    token = None
    if req.is_json:
        token = req.json.get("token")
    if not token:
        token = req.headers.get("X-Termux-AI-Token")
    if not token:
        token = req.args.get("token")
    return token == API_TOKEN

@app.route("/ping", methods=["GET"])
def ping():
    if not check_token(request):
        abort(401)
    return jsonify({"ok": True, "time": datetime.utcnow().isoformat()})

@app.route("/run", methods=["POST"])
def run_cmd():
    if not check_token(request):
        abort(401)
    data = request.get_json(force=True)
    cmd = data.get("cmd")
    args = data.get("args", [])
    # Basic validation
    if not cmd or cmd not in ALLOWLIST:
        return jsonify({"error": "command not allowed"}), 403
    # Prevent passing shell metacharacters - use argv list only
    argv = [cmd] + [str(a) for a in args]
    # For dangerous commands (like top) force batch mode
    if cmd == "top":
        argv = ["top", "-b", "-n", str(data.get("count", 1))]
    return jsonify(run_subprocess(argv))

@app.route("/action", methods=["POST"])
def action():
    """Higher-level termux-api actions.
    Example: {"token":"...","action":"notify","title":"Hi","text":"Hello"}
    Supported actions: notify, battery, location, sms_send, make_call
    """
    if not check_token(request):
        abort(401)
    d = request.get_json(force=True)
    a = d.get("action")
    if a == "notify":
        title = d.get("title", "termux-ai")
        text = d.get("text", "")
        argv = ["termux-notification", "--title", title, "--content", text]
        return jsonify(run_subprocess(argv))
    if a == "battery":
        return jsonify(run_subprocess(["termux-battery-status"]))
    if a == "location":
        # returns JSON
        return jsonify(run_subprocess(["termux-location", "request", "--provider", "network", "--timeout", "10"]))
    if a == "sms_send":
        to = d.get("to")
        text = d.get("text", "")
        if not to:
            return jsonify({"error":"no recipient 'to' provided"}), 400
        return jsonify(run_subprocess(["termux-sms-send", "-n", str(to), str(text)]))
    if a == "call":
        to = d.get("to")
        if not to:
            return jsonify({"error":"no 'to' number provided"}), 400
        return jsonify(run_subprocess(["termux-telephony-call", str(to)]))
    return jsonify({"error":"unknown action"}), 400

@app.route("/status", methods=["GET"])
def status():
    if not check_token(request):
        abort(401)
    # battery + uptime + free
    battery = run_subprocess(["termux-battery-status"])
    uptime = run_subprocess(["uptime"])
    free = run_subprocess(["free", "-h"])
    return jsonify({"battery": battery, "uptime": uptime, "free": free})

if __name__ == "__main__":
    # bind only to localhost to avoid exposure
    app.run(host="127.0.0.1", port=5000, debug=False)
