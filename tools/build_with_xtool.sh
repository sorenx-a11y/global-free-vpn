#!/usr/bin/env bash
# 在 Windows 的 WSL2 里用 xtool 编译 GlassVPN（iOS App）。
#
# 前置：xtool 工具链已安装在 ~/xtool-build（见 tools/setup_xtool_wsl.sh）
# 用法：
#   wsl -d vphone-make -- bash /mnt/c/.../glassvpn/tools/build_with_xtool.sh            # debug .app
#   wsl -d vphone-make -- bash /mnt/c/.../glassvpn/tools/build_with_xtool.sh -c release --ipa
#
# 产物： ./xtool/xtool/GlassVPN.app（或 GlassVPN.ipa）
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
XTOOL_DIR="$ROOT/xtool"
BASE="$HOME/xtool-build"

export PATH="$BASE/bin:$BASE/swift/usr/bin:$PATH"

if [ ! -x "$BASE/xtool-extracted/squashfs-root/AppRun" ]; then
    echo "未找到 xtool，请先准备 ~/xtool-build 工具链" >&2
    exit 1
fi

cd "$XTOOL_DIR"
"$BASE/xtool-extracted/squashfs-root/AppRun" dev build "$@"
