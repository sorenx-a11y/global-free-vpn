#!/usr/bin/env bash
set -u
BASE="/mnt/c/Users/tzx/Documents/deepseek-harness/default-workspace/glassvpn/_sources"
DIR="$BASE/warp_scan"
RESULT="$BASE/warp_handshakes.txt"
: > "$RESULT"
TOTAL=870
BATCH=60
i=0
while [ "$i" -lt "$TOTAL" ]; do
  end=$((i+BATCH))
  [ "$end" -gt "$TOTAL" ] && end="$TOTAL"
  for ((j=i; j<end; j++)); do
    name=$(printf "w%03d" "$j")
    sudo -n wg-quick up "$DIR/$name.conf" >/tmp/wup_$name.log 2>&1 &
  done
  wait
  sleep 2
  for ((j=i; j<end; j++)); do
    name=$(printf "w%03d" "$j")
    hs=$(sudo -n wg show "$name" latest-handshakes 2>/dev/null | awk '{print $2}' | head -1)
    if [ -n "$hs" ] && [ "$hs" != "0" ]; then
      echo "$j" >> "$RESULT"
    fi
  done
  for ((j=i; j<end; j++)); do
    name=$(printf "w%03d" "$j")
    sudo -n wg-quick down "$DIR/$name.conf" >/dev/null 2>&1 &
  done
  wait
  i=$end
  echo "batch $i/$TOTAL ok=$(wc -l < "$RESULT")" >&2
done
echo "DONE $(wc -l < "$RESULT")" >&2
