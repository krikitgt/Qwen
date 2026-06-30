# Qwen — Termux local assistant

This repository contains a small Termux-native assistant that exposes a local HTTP API for running a restricted set of commands and Termux API actions on your Android device (tablet "qwen").

Security-first: the server binds to 127.0.0.1, requires a per-device token stored in `~/.termux_ai_token`, and only runs commands from a strict allowlist. Read README for usage and hardening.

Contents
- termux_ai.py — main Flask server script
- start-termux-ai.sh — helper script you can copy into `~/.termux/boot/` to auto-start on boot
- requirements.txt — Python deps
- README.md — installation and usage
- .gitignore — ignores token and logs
- LICENSE — MIT
