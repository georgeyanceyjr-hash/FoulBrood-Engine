#!/bin/zsh
# Second job runner for the Nokamute work (28 Nov, user: beat Nokamute 100%, batches of 100 then 1,000).
# Runs nkq/*.job one at a time, alongside the main queue (which keeps the other cores). Stop: touch nkq/STOP.
cd "$(dirname "$0")/.."
export PATH="$HOME/.cargo/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
mkdir -p nkq
echo "nk runner started $(date)"
while [ ! -e nkq/STOP ]; do
  j=$(ls nkq/*.job 2>/dev/null | sort | head -1)
  if [ -n "$j" ]; then
    echo "== $(date) running $j"
    mv "$j" "$j.running"
    ( source "$j.running" )
    mv "$j.running" "$j.done"
    echo "== $(date) finished $j"
  else
    sleep 20
  fi
done
echo "nk runner stopped $(date)"
