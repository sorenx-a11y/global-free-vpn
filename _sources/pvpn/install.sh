#!/usr/bin/env bash
# Installs the pvpn command for the current user (Linux/macOS).
# Afterwards you can type:  pvpn guest servers   /   pvpn connect NL
set -euo pipefail
cd "$(dirname "$0")"

if command -v pipx >/dev/null 2>&1; then
  pipx install .
elif command -v pip3 >/dev/null 2>&1; then
  pip3 install --user .
else
  python3 -m pip install --user .
fi

echo "Enrolling a credentialless guest session (no account needed)..."
python3 -m pvpn guest login || echo "Could not enroll now - 'pvpn connect' will enroll automatically on first use."

if command -v pvpn >/dev/null 2>&1; then
  pvpn --version
  echo "Installed. Try: pvpn servers  /  pvpn connect NL"
else
  echo "pvpn was installed to ~/.local/bin (pip --user)."
  echo "Make sure ~/.local/bin is on your PATH, then run: pvpn servers  /  pvpn connect NL"
fi
