#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
project_dir="$(cd "$script_dir/.." && pwd)"
pid_file="${WEB_PID_FILE:-$script_dir/web.pid}"

if [ ! -f "$pid_file" ]; then
  echo "Deep Live Cam 服务未运行（没有 PID 文件）。"
  exit 0
fi

pid="$(tr -cd '0-9' < "$pid_file")"
if [ -z "$pid" ] || ! kill -0 "$pid" 2>/dev/null; then
  rm -f "$pid_file"
  echo "Deep Live Cam 服务未运行，已清理失效 PID 文件。"
  exit 0
fi

command_line="$(ps -p "$pid" -o command= 2>/dev/null || true)"
if ! printf '%s' "$command_line" | grep -Fq "$project_dir/" \
  || ! printf '%s' "$command_line" | grep -Fq "web_service.app:app"; then
  echo "错误：PID $pid 不是当前 Deep Live Cam 服务，拒绝停止。" >&2
  exit 1
fi

kill -TERM "$pid"
for _ in $(seq 1 20); do
  if ! kill -0 "$pid" 2>/dev/null; then
    rm -f "$pid_file"
    echo "Deep Live Cam 服务已停止，PID=$pid"
    exit 0
  fi
  sleep 1
done

echo "服务未能在 20 秒内退出，发送 KILL，PID=$pid" >&2
kill -KILL "$pid"
rm -f "$pid_file"
echo "Deep Live Cam 服务已强制停止。"
