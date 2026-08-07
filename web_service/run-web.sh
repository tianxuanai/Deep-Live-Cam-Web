#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
project_dir="$(cd "$script_dir/.." && pwd)"
cd "$project_dir"

export QT_QPA_PLATFORM="offscreen"

venv_dir="${VENV_DIR:-$project_dir/.venv}"
if [ ! -x "$venv_dir/bin/python" ] && [ -x "$project_dir/venv312/bin/python" ]; then
  venv_dir="$project_dir/venv312"
fi
if [ ! -x "$venv_dir/bin/python" ]; then
  echo "错误：没有找到 Python 虚拟环境，请先运行 ./web_service/setup-web.sh" >&2
  exit 1
fi

exec "$venv_dir/bin/python" -m uvicorn web_service.app:app \
  --host "${HOST:-127.0.0.1}" --port "${PORT:-8765}" --workers 1
