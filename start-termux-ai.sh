#!/data/data/com.termux/files/usr/bin/sh
# start-termux-ai.sh
# Copy this script to ~/.termux/boot/ to auto-start the assistant on boot (requires Termux:Boot from F-Droid)
# Make sure the token file exists at ~/.termux_ai_token and is chmod 600

# Change working directory to home repo location if you cloned the repo
cd $HOME/Qwen || cd $HOME/termux_ai || true

# Start in background and redirect logs
nohup python termux_ai.py >> $HOME/termux_ai.log 2>&1 &
