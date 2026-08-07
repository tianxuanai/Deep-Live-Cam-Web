#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
project_dir="$(cd "$script_dir/.." && pwd)"
pid_file="${WEB_PID_FILE:-$script_dir/web.pid}"
log_file="${WEB_LOG_FILE:-$script_dir/web.log}"
port="${PORT:-8765}"

is_service_pid() {
  local pid="$1"
  kill -0 "$pid" 2>/dev/null || return 1
  local command_line
  command_line="$(ps -p "$pid" -o command= 2>/dev/null || true)"
  printf '%s' "$command_line" | grep -Fq "$project_dir/" || return 1
  printf '%s' "$command_line" | grep -Fq "web_service.app:app"
}

if [ -f "$pid_file" ]; then
  pid="$(tr -cd '0-9' < "$pid_file")"
  if [ -n "$pid" ] && is_service_pid "$pid"; then
    echo "Deep Live Cam 服务已经运行，PID=$pid"
    exit 0
  fi
  rm -f "$pid_file"
fi

if curl -fsS --max-time 2 "http://127.0.0.1:${port}/api/health" >/dev/null 2>&1; then
  echo "错误：端口 ${port} 上已有服务，但它不受 $pid_file 管理。" >&2
  exit 1
fi

touch "$log_file"
nohup "$script_dir/run-web.sh" >>"$log_file" 2>&1 </dev/null &
pid=$!
printf '%s\n' "$pid" > "$pid_file"

for _ in $(seq 1 "${STARTUP_TIMEOUT:-300}"); do
  if ! is_service_pid "$pid"; then
    echo "错误：服务启动失败，请查看日志：$log_file" >&2
    tail -n 30 "$log_file" >&2 || true
    rm -f "$pid_file"
    exit 1
  fi
  if curl -fsS --max-time 2 "http://127.0.0.1:${port}/api/health" >/dev/null 2>&1; then
    echo "Deep Live Cam 服务启动成功，PID=$pid，端口=$port"
    echo "日志：$log_file"
    exit 0
  fi
  sleep 1
done

echo "错误：服务未在 ${STARTUP_TIMEOUT:-300} 秒内通过健康检查，请查看：$log_file" >&2
exit 1
