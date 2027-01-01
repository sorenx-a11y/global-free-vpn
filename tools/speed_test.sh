#!/usr/bin/env bash
set -u
BASE="/mnt/c/Users/tzx/Documents/deepseek-harness/default-workspace/glassvpn"
DIR="${1:-$BASE/_sources/test_confs}"
OUT="${2:-$BASE/_sources/speed_results.tsv}"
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
  cp "$f" /tmp/wgtest.conf
  chmod 600 /tmp/wgtest.conf
  cleanup >/dev/null 2>&1
  upok=0
  if sudo -n wg-quick up /tmp/wgtest.conf >/tmp/wgup.$idx.log 2>&1; then
    upok=1
  fi
  sleep "${WAIT:-2}"
  hs="$(sudo -n wg show wgtest latest-handshakes 2>/dev/null | awk '{print $2}' | head -1)"
  [ -n "$hs" ] || hs="0"
  loc=""; colo=""; ip=""
  cf_code=""; cf_bytes=""; cf_time=""; cf_speed=""
  ovh_code=""; ovh_bytes=""; ovh_time=""; ovh_speed=""
  if [ "$upok" = "1" ] && [ "$hs" != "0" ]; then
    TRACE="$(timeout 5 curl --noproxy '*' -sS https://1.1.1.1/cdn-cgi/trace 2>/dev/null || true)"
    loc="$(printf '%s\n' "$TRACE" | sed -n 's/^loc=//p' | head -1)"
    colo="$(printf '%s\n' "$TRACE" | sed -n 's/^colo=//p' | head -1)"
    ip="$(printf '%s\n' "$TRACE" | sed -n 's/^ip=//p' | head -1)"
    SPEED="$(timeout 14 curl --noproxy '*' -sS -o /dev/null -w '%{http_code}|%{size_download}|%{time_total}|%{speed_download}' --max-time 12 'https://speed.cloudflare.com/__down?bytes=3000000' 2>/dev/null || true)"
    cf_code="$(printf '%s' "$SPEED" | cut -d'|' -f1)"
    cf_bytes="$(printf '%s' "$SPEED" | cut -d'|' -f2)"
    cf_time="$(printf '%s' "$SPEED" | cut -d'|' -f3)"
    cf_speed="$(printf '%s' "$SPEED" | cut -d'|' -f4)"
    if [ "$cf_code" != "200" ]; then
      SPEED2="$(timeout 14 curl --noproxy '*' -sS -o /dev/null -w '%{http_code}|%{size_download}|%{time_total}|%{speed_download}' --max-time 12 'https://proof.ovh.net/files/1Mb.dat' 2>/dev/null || true)"
      ovh_code="$(printf '%s' "$SPEED2" | cut -d'|' -f1)"
      ovh_bytes="$(printf '%s' "$SPEED2" | cut -d'|' -f2)"
      ovh_time="$(printf '%s' "$SPEED2" | cut -d'|' -f3)"
      ovh_speed="$(printf '%s' "$SPEED2" | cut -d'|' -f4)"
    fi
  fi
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' \
    "$idx" "$upok" "$hs" "$loc" "$colo" "$ip" \
    "$cf_code" "$cf_bytes" "$cf_time" "$cf_speed" \
    "$ovh_code" "$ovh_bytes" "$ovh_time" "$ovh_speed" >> "$OUT"
  echo "DONE $idx up=$upok hs=$hs loc=$loc cf=$cf_code/$cf_speed ovh=$ovh_code/$ovh_speed" >&2
done
echo "ALL DONE" >&2
