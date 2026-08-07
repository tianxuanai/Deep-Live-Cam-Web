#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
project_dir="$(cd "$script_dir/.." && pwd)"
venv_dir="${VENV_DIR:-$project_dir/.venv}"

find_python() {
  if [ -n "${PYTHON_BIN:-}" ]; then
    command -v "$PYTHON_BIN"
    return
  fi
  local candidate
  for candidate in python3.14 python3.13 python3.12 python3.11 python3; do
    if command -v "$candidate" >/dev/null 2>&1; then
      command -v "$candidate"
      return
    fi
  done
  return 1
}

python_bin="$(find_python || true)"
if [ -z "$python_bin" ]; then
  echo "错误：需要 Python 3.11–3.14。" >&2
  exit 1
fi

python_version="$($python_bin -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
case "$python_version" in
  3.11|3.12|3.13|3.14) ;;
  *) echo "错误：检测到 Python $python_version，需要 3.11–3.14。" >&2; exit 1 ;;
esac

if [ ! -x "$venv_dir/bin/python" ]; then
  echo "创建虚拟环境：$venv_dir（Python $python_version）"
  "$python_bin" -m venv "$venv_dir"
fi

"$venv_dir/bin/python" -m pip install --upgrade pip setuptools wheel
"$venv_dir/bin/python" -m pip install \
  -r "$project_dir/requirements.txt" \
  -r "$script_dir/requirements-web.txt"

if command -v nvidia-smi >/dev/null 2>&1; then
  echo "检测到 NVIDIA GPU，安装 ONNX Runtime 所需的 cuDNN 9 运行库。"
  "$venv_dir/bin/python" -m pip install 'nvidia-cudnn-cu12>=9,<10'
fi

model_dir="$project_dir/models"
fp32_model_path="$model_dir/inswapper_128.onnx"
model_url="https://huggingface.co/hacksider/deep-live-cam/resolve/main/inswapper_128.onnx"
mkdir -p "$model_dir"

if [ ! -s "$fp32_model_path" ]; then
  echo "下载人脸交换模型。继续即表示你已阅读并接受上游及模型提供方的许可条款。"
  if [ -n "${DLC_MODEL_FILE:-}" ] && [ -s "$DLC_MODEL_FILE" ]; then
    model_path="$fp32_model_path"
    cp "$DLC_MODEL_FILE" "$model_path"
  else
    model_path="$fp32_model_path"
    partial_path="$model_path.part"
    if command -v curl >/dev/null 2>&1; then
      curl -fL --retry 3 --connect-timeout 15 \
        --max-time "${MODEL_DOWNLOAD_TIMEOUT:-900}" --continue-at - \
        "$model_url" -o "$partial_path"
    elif command -v wget >/dev/null 2>&1; then
      wget -c --timeout=15 "$model_url" -O "$partial_path"
    else
      echo "错误：需要 curl 或 wget 下载模型。" >&2
      exit 1
    fi
    mv "$partial_path" "$model_path"
  fi
fi

echo "安装完成。首次启动还会由 InsightFace 下载人脸检测模型。"
echo "启动命令：./web_service/start-web.sh"
