# 浏览器实时换脸版

这个仓库在上游 Deep-Live-Cam 的完整代码基础上，增加了一个浏览器实时体验层：摄像头留在访问者自己的浏览器，JPEG 帧经 WebSocket 发送到本机或私有 GPU 服务器推理，再实时返回浏览器显示。

## 已验证环境

- Ubuntu Linux
- NVIDIA RTX 4090
- CUDAExecutionProvider
- 浏览器通过 SSH 本地端口转发访问

服务也会自动选择 CoreML、OpenVINO、DirectML 或 CPU，但这些后端尚未在本发布版本中做同等的端到端验证。

在 NVIDIA 机器上，安装脚本会补齐 ONNX Runtime 所需的 cuDNN 9 Python 运行库；正式验收时可设置 `DLC_EXECUTION_PROVIDER=cuda DLC_REQUIRE_ACCELERATOR=1`，一旦 CUDA 静默回退到 CPU，服务会拒绝启动。

## 两条命令启动

```bash
./web_service/setup-web.sh
./web_service/start-web.sh
```

安装脚本会创建 `.venv`、安装上游和 Web 依赖，并下载 `inswapper_128.onnx`。首次启动时，InsightFace 还会下载人脸检测模型，因此健康检查可能需要几分钟。

需要 Python 3.11–3.14。如果合适版本不在默认 `PATH`，可以显式指定；无法直接访问模型站点时，也可以使用已经自行下载并确认许可的模型文件：

```bash
PYTHON_BIN=/path/to/python3.12 DLC_MODEL_FILE=/path/to/inswapper_128.onnx ./web_service/setup-web.sh
```

服务默认只监听 `127.0.0.1:8765`。同机浏览器打开：

```text
http://127.0.0.1:8765
```

如果模型跑在远程 GPU 服务器上，在自己的电脑执行标准 SSH 隧道命令：

```bash
ssh -N -L 8765:127.0.0.1:8765 user@gpu-server
```

然后仍在本机浏览器打开 `http://127.0.0.1:8765`。仓库不会包含任何人的私有 SSH Host、用户名、跳板机或端口配置。

## 服务管理

```bash
./web_service/status-web.sh
./web_service/restart-web.sh
./web_service/stop-web.sh
```

常用环境变量：

```bash
PORT=8877 ./web_service/start-web.sh
CUDA_VISIBLE_DEVICES=1 ./web_service/start-web.sh
DLC_EXECUTION_PROVIDER=cpu ./web_service/start-web.sh
```

不要把 `HOST` 改成 `0.0.0.0` 后直接暴露到公网：当前体验服务没有用户认证，且源人脸在单个服务进程内共享，定位是本机或单用户私有隧道体验。

## 动态帧冒烟测试

准备一张源人脸和两张不同的目标帧后执行：

```bash
.venv/bin/python web_service/smoke-test.py source.jpg frame-a.jpg frame-b.jpg
```

脚本会上传源图、通过 WebSocket 分别处理两张帧、验证返回值是可解码 JPEG，并检查两次输出哈希不同，避免出现“连接成功但画面冻结”的假通过。

## 能力边界与许可

- 这是脸内区交换，不会完整替换头发、眼镜、头型、衣服或身体。
- 只处理已经获得授权的人脸素材；公开内容应明确标注为 AI 生成或换脸内容。
- 项目代码沿用上游的 AGPL-3.0。InsightFace 代码许可与其预训练模型许可不是一回事；模型文件不随仓库分发，请在使用前自行确认模型提供方的授权范围，尤其不要默认可商用。
