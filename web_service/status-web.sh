#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
pid_file="${WEB_PID_FILE:-$script_dir/web.pid}"
port="${PORT:-8765}"

if [ -f "$pid_file" ]; then
  pid="$(tr -cd '0-9' < "$pid_file")"
else
  pid=""
fi

if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
  echo "进程：运行中，PID=$pid"
else
  echo "进程：未运行"
fi

if health="$(curl -fsS --max-time 3 "http://127.0.0.1:${port}/api/health" 2>/dev/null)"; then
  echo "健康检查：通过"
  echo "$health"
else
  echo "健康检查：失败，端口=$port" >&2
  exit 1
fi
