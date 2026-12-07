#!/bin/bash
# HotFrass bot for hivegame.com. Double-click to start; close the window (or Ctrl-C) to stop.
# Connects to hivegame.com as the HotFrass bot account, accepts challenges sent directly to it,
# and plays every move with ThoraxRex on this Mac. Your password is asked for each time and is
# only kept in this window's memory -- it is not written to any file.
cd "$(dirname "$0")/hydra" || exit 1
export PATH="$HOME/.cargo/bin:$PATH"
T="$(cd .. && pwd)"

# Engine files: the version last tested live (edit these three lines to change engine, net or book).
mkdir -p engine
cp -f "$T/h2h/pp/thoraxrex" engine/thoraxrex
cp -f "$T/h2h/pp/thoraxrex-net.txt" engine/thoraxrex-net.txt
cp -f "$T/tools/thoraxrex-book-v5.txt" engine/thoraxrex-book.txt
chmod +x engine/thoraxrex hotfrass-engine.sh

if [ ! -x target/release/hive-hydra ] || [ src -nt target/release/hive-hydra ]; then
  echo "Building the bot client (first run only, a few minutes)..."
  cargo build --release || { echo "BUILD FAILED"; read -r -p "Press return to close."; exit 1; }
fi

cat > hive-hydra.yaml <<YAML
max_concurrent_processes: 1
base_url: "https://hivegame.com"
bots:
  - name: hotfrass
    ai_command: $PWD/hotfrass-engine.sh
    bestmove_command_args: time 00:00:25
    email: set-at-start
    password: set-at-start
    # Accept open challenges from these bots by itself: one game at a time, base time of
    # 10 minutes or more, at most 4 games per run. Remove the names to switch this off.
    accept_open_from: [Antsy, Formi]
    min_base_secs: 600
    max_auto_games: 4
YAML

echo "HotFrass bot for hivegame.com"
read -r -p "HotFrass login (the username HotFrass, or the email the account was registered with): " HIVE_HYDRA_BOT_HOTFRASS_EMAIL
read -r -s -p "HotFrass account password (not shown, not saved): " HIVE_HYDRA_BOT_HOTFRASS_PASSWORD; echo
export HIVE_HYDRA_BOT_HOTFRASS_EMAIL HIVE_HYDRA_BOT_HOTFRASS_PASSWORD
echo "Starting. Engine: $(printf 'info\nexit\n' | ./hotfrass-engine.sh 2>/dev/null | head -1). Log: hydra/logs/"
caffeinate -i ./target/release/hive-hydra -c hive-hydra.yaml
read -r -p "Bot stopped. Press return to close."
