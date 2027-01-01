#!/usr/bin/env bash
for i in $(ip -o link show | awk -F': ' '{print $2}' | grep -E '^w[0-9]{3}$'); do
  sudo -n ip link del "$i" >/dev/null 2>&1 || true
done
echo "remaining=$(ip -o link show | awk -F': ' '{print $2}' | grep -cE '^w[0-9]{3}$' || true)"
