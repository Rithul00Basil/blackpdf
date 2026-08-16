#!/usr/bin/env bash
# Copyright (c) 2026 Rithul Basil and Inkpress Contributors
# SPDX-License-Identifier: Apache-2.0
# ==============================================================================
# Inkpress POSIX Global Installer for Linux and macOS
# ==============================================================================
set -euo pipefail

INSTALL_DIR="${HOME}/.local/share/inkpress"
BIN_DIR="${HOME}/.local/bin"
VENV_DIR="${INSTALL_DIR}/venv"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

echo -e "\033[1;36m==> Inkpress Installer (Linux/macOS)\033[0m"

# 1. Locate Python 3.9+
PYTHON_BIN=""
for candidate in python3 python3.12 python3.11 python3.10 python3.9; do
    if command -v "$candidate" >/dev/null 2>&1; then
        version=$("$candidate" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
        major=$(echo "$version" | cut -d. -f1)
        minor=$(echo "$version" | cut -d. -f2)
        if [ "$major" -eq 3 ] && [ "$minor" -ge 9 ]; then
            PYTHON_BIN=$(command -v "$candidate")
            break
        fi
    fi
done

if [ -z "$PYTHON_BIN" ]; then
    echo -e "\033[1;31mError: Python 3.9 or higher is required but was not found.\033[0m" >&2
    exit 1
fi

echo -e "\033[0;32m✓ Found Python:\033[0m $PYTHON_BIN ($($PYTHON_BIN --version))"

# 2. Setup Venv
mkdir -p "$INSTALL_DIR" "$BIN_DIR"
echo -e "\033[0;34m==> Creating virtual environment at $VENV_DIR...\033[0m"
"$PYTHON_BIN" -m venv "$VENV_DIR"

# 3. Install Package
echo -e "\033[0;34m==> Installing Inkpress and dependencies...\033[0m"
"${VENV_DIR}/bin/pip" install --upgrade pip setuptools wheel --quiet
"${VENV_DIR}/bin/pip" install -e "$REPO_ROOT" --quiet

# 4. Install Playwright Chromium
echo -e "\033[0;34m==> Installing Playwright Chromium browser...\033[0m"
if [[ "$OSTYPE" == "linux-gnu"* ]]; then
    "${VENV_DIR}/bin/python" -m playwright install --with-deps chromium || "${VENV_DIR}/bin/python" -m playwright install chromium
else
    "${VENV_DIR}/bin/python" -m playwright install chromium
fi

# 5. Link Entry Points into ~/.local/bin
echo -e "\033[0;34m==> Symlinking binaries into $BIN_DIR...\033[0m"
for tool in inkpress mdpdf inkpress-server images-to-pdf imgpdf; do
    ln -sf "${VENV_DIR}/bin/${tool}" "${BIN_DIR}/${tool}"
done

# 6. Check PATH
if [[ ":$PATH:" != *":$BIN_DIR:"* ]]; then
    echo -e "\033[1;33mNotice: $BIN_DIR is not in your current PATH.\033[0m"
    echo "Add the following line to your ~/.bashrc, ~/.zshrc, or profile:"
    echo -e "\033[1;32m  export PATH=\"\$HOME/.local/bin:\$PATH\"\033[0m"
fi

echo -e "\033[1;32m✓ Inkpress installed successfully!\033[0m"
