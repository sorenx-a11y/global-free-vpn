#!/usr/bin/env bash
set -u
BASE="/mnt/c/Users/tzx/Documents/deepseek-harness/default-workspace/glassvpn"
DIR="${1:-$BASE/_sources/warp_speed_confs}"
OUT="${2:-$BASE/_sources/warp_speed_results.tsv}"
: > "$OUT"
cleanup() {
  sudo -n wg-quick down /tmp/wgtest.conf >/dev/null 2>&1 || true
  sudo -n ip link del wgtest >/dev/null 2>&1 || true
  sudo -n ip rule del not fwmark 51820 table 51820 >/dev/null 2>&1 || true
  sudo -n ip rule del table main suppress_prefixlength 0 >/dev/null 2>&1 || true
  sudo -n ip route flush table 51820 >/dev/null 2>&1 || true
}
trap cleanup EXIT
for f in "$DIR"/*.conf; do
  idx="$(basename "$f" .conf)"
  cp "$f" /tmp/wgtest.conf; chmod 600 /tmp/wgtest.conf
  cleanup >/dev/null 2>&1
  sudo -n wg-quick up /tmp/wgtest.conf >/dev/null 2>&1 || { echo -e "$idx\t0\t\t\t\t" >> "$OUT"; continue; }
  sleep "${WAIT:-1.5}"
  hs="$(sudo -n wg show wgtest latest-handshakes 2>/dev/null | awk '{print $2}' | head -1)"
  [ -n "$hs" ] || hs="0"
  code=""; bytes=""; time=""; speed=""
  if [ "$hs" != "0" ]; then
    S="$(timeout 12 curl --noproxy '*' -sS -o /dev/null -w '%{http_code}|%{size_download}|%{time_total}|%{speed_download}' --max-time 10 'https://speed.cloudflare.com/__down?bytes=3000000' 2>/dev/null || true)"
    code="$(printf '%s' "$S" | cut -d'|' -f1)"
    bytes="$(printf '%s' "$S" | cut -d'|' -f2)"
    time="$(printf '%s' "$S" | cut -d'|' -f3)"
    speed="$(printf '%s' "$S" | cut -d'|' -f4)"
  fi
  printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$idx" "$hs" "$code" "$bytes" "$time" "$speed" >> "$OUT"
  echo "DONE $idx hs=$hs code=$code speed=$speed" >&2
done
echo "ALL DONE" >&2
