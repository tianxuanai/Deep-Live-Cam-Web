# Deep Live Cam Web

<p align="center">
  <strong>把本机浏览器摄像头接到本机或私有 GPU 服务器，实时返回换脸画面。</strong><br>
  Browser camera in. Private inference. Live face-swap frames back.
</p>

<p align="center">
  <a href="./LICENSE"><img alt="License: AGPL-3.0" src="https://img.shields.io/badge/license-AGPL--3.0-3b82f6"></a>
  <img alt="Python 3.11–3.14" src="https://img.shields.io/badge/python-3.11%E2%80%933.14-3776ab">
  <img alt="FastAPI and WebSocket" src="https://img.shields.io/badge/transport-FastAPI%20%2B%20WebSocket-05998b">
  <img alt="Validated on RTX 4090" src="https://img.shields.io/badge/validated-RTX%204090-76b900">
</p>

<p align="center">
  <a href="./assets/readme/deep-live-cam-web-wanzheng.mov">
    <img src="./assets/readme/web-ui.png" width="100%" alt="Deep Live Cam Web browser interface with source-face upload, camera controls and live output panel">
  </a>
</p>

<p align="center">
  <a href="./assets/readme/deep-live-cam-web-wanzheng.mov"><strong>▶ 观看完整演示视频（1 分 59 秒）</strong></a>
</p>

这是基于 [hacksider/Deep-Live-Cam](https://github.com/hacksider/Deep-Live-Cam) 的浏览器实时体验版。上游项目以桌面程序为主；这个仓库新增 FastAPI、WebSocket、浏览器摄像头前端、自动安装脚本和完整的服务生命周期管理。

摄像头始终由访问者的浏览器调用。模型可以运行在同一台电脑，也可以运行在通过 SSH 隧道访问的私有 GPU 服务器。

## 动态效果

<p align="center">
  <img src="./assets/readme/aiip.gif" width="100%" alt="Deep Live Cam Web AI 插画源脸实时换脸效果">
  <br>
  <sub>AI 插画源脸</sub>
</p>

<p align="center">
  <img src="./assets/readme/dc.gif" width="100%" alt="Deep Live Cam Web 真人源脸实时换脸效果示例一">
  <br>
  <sub>真人源脸示例一</sub>
</p>

<p align="center">
  <img src="./assets/readme/wbq.gif" width="100%" alt="Deep Live Cam Web 真人源脸实时换脸效果示例二">
  <br>
  <sub>真人源脸示例二</sub>
</p>

> [!IMPORTANT]
> 这是单用户、本机或私有隧道体验服务。它没有登录、会话隔离和限流，请勿监听 `0.0.0.0` 后直接暴露到公网。

## 这个版本增加了什么

- 浏览器直接调用本机摄像头，不要求 GPU 服务器连接摄像头设备。
- JPEG 帧通过 WebSocket 送往后端，处理结果实时返回浏览器。
- 一次安装脚本自动创建虚拟环境、安装 Web 依赖并准备模型。
- 提供启动、停止、重启、状态和动态帧冒烟测试脚本。
- 自动选择已安装的 ONNX Runtime Provider；可强制要求 CUDA，避免静默回退 CPU。
- 默认仅监听 `127.0.0.1:8765`，适合本机或标准 SSH 本地端口转发。

## 工作方式

```mermaid
flowchart LR
    A[本机浏览器摄像头] -->|JPEG / WebSocket| B[FastAPI 服务]
    B --> C[人脸检测]
    C --> D[inswapper_128]
    D --> E[JPEG 编码]
    E -->|WebSocket| F[浏览器实时画面]
```

视频帧在内存中处理，Web 服务不会主动把摄像头帧写入服务器磁盘。源人脸保存在当前服务进程内存中，因此同一进程只适合一个可信用户使用。

## 两条命令开始体验

需要：

- Python 3.11–3.14
- Git
- `curl` 或 `wget`
- 现代浏览器
- 可选 NVIDIA GPU；首次安装会下载体积较大的 CUDA／cuDNN Python 运行依赖

```bash
git clone https://github.com/tianxuanai/Deep-Live-Cam-Web.git
cd Deep-Live-Cam-Web

./web_service/setup-web.sh
./web_service/start-web.sh
```

浏览器打开：

```text
http://127.0.0.1:8765
```

选择一张正面、清晰、无遮挡的源人脸图片，然后点击“启动摄像头”。浏览器会请求本机摄像头权限。

## 在私有 GPU 服务器上运行

先在 GPU 服务器完成安装并启动服务：

```bash
./web_service/setup-web.sh
DLC_EXECUTION_PROVIDER=cuda DLC_REQUIRE_ACCELERATOR=1 ./web_service/start-web.sh
```

在自己的电脑建立标准 SSH 本地端口转发：

```bash
ssh -N -L 8765:127.0.0.1:8765 user@gpu-server
```

然后仍然在自己的电脑打开 `http://127.0.0.1:8765`。浏览器会把 `localhost` 视为安全摄像头来源；GPU 服务器地址不需要暴露给浏览器。

仓库不会包含任何人的 SSH Host、用户名、跳板机、密钥或私有端口配置。本地隧道脚本已被 `.gitignore` 排除。

## 服务管理

```bash
# 查看运行状态和实际 ONNX Provider
./web_service/status-web.sh

# 重启
./web_service/restart-web.sh

# 停止
./web_service/stop-web.sh
```

常用环境变量：

```bash
# 换一个端口
PORT=8877 ./web_service/start-web.sh

# 指定 NVIDIA GPU
CUDA_VISIBLE_DEVICES=1 ./web_service/start-web.sh

# 指定 Provider
DLC_EXECUTION_PROVIDER=cuda ./web_service/start-web.sh
DLC_EXECUTION_PROVIDER=coreml ./web_service/start-web.sh
DLC_EXECUTION_PROVIDER=cpu ./web_service/start-web.sh

# CUDA 不可用时直接失败，禁止静默回退 CPU
DLC_EXECUTION_PROVIDER=cuda DLC_REQUIRE_ACCELERATOR=1 ./web_service/start-web.sh
```

服务日志位于 `web_service/web.log`。

## 模型下载受限时

默认安装脚本会下载 `inswapper_128.onnx`。如果服务器无法直接访问模型站点，可以先自行下载并确认授权，再指定本地文件：

```bash
PYTHON_BIN=/path/to/python3.12 \
DLC_MODEL_FILE=/path/to/inswapper_128.onnx \
./web_service/setup-web.sh
```

模型文件不会提交到此仓库。

## 验证不是“连接成功但画面冻结”

健康检查：

```bash
curl http://127.0.0.1:8765/api/health
```

动态帧冒烟测试：

```bash
.venv/bin/python web_service/smoke-test.py \
  source.jpg frame-a.jpg frame-b.jpg
```

测试会：

1. 上传源人脸；
2. 通过 WebSocket 发送两张不同目标帧；
3. 验证两次返回都是可解码 JPEG；
4. 验证两次输出 SHA-256 不同。

### 发布版本验收记录

当前 Web 版本已经在以下环境完成一次干净安装和端到端验收：

- Ubuntu Linux
- 全新 Python 3.12 虚拟环境
- NVIDIA RTX 4090
- 实际 `CUDAExecutionProvider`
- GPU 显存占用可见
- 两张动态输入帧返回不同结果
- 启动、停止、重启和端口释放通过
- 上游单元测试 `3 passed`

这是一份发布验收记录，不是跨硬件性能承诺。CoreML、OpenVINO、DirectML 和 CPU 会在对应 Provider 已安装时被服务选择，但尚未做与 RTX 4090 同等级的端到端验收。

## 它能换什么，不能换什么

当前模型主要替换脸内区的身份特征，例如眼睛、眉毛、鼻子、嘴和部分皮肤纹理。

它不会完整替换：

- 头发与发际线
- 眼镜
- 头骨轮廓与耳朵
- 脖子、衣服和身体
- 背景

如果目标是整头替换、完整数字分身或让一张肖像整体动起来，需要评估整头生成或肖像重演路线，而不是继续调高锐度。

## 常见问题

### `Address already in use`

已有程序占用 8765 时，可以停止旧服务，或使用其他端口：

```bash
PORT=8877 ./web_service/start-web.sh
```

SSH 隧道两端也要使用同一个新端口。

### 健康接口显示 CPU

强制 CUDA 验收：

```bash
DLC_EXECUTION_PROVIDER=cuda DLC_REQUIRE_ACCELERATOR=1 ./web_service/restart-web.sh
```

若 CUDA Provider 不可用或实际回退，服务会拒绝启动。查看 `web_service/web.log` 获取缺失依赖信息。

### 页面已连接，但画面不变化

运行动态帧冒烟测试。它会检查两张不同输入帧是否返回不同哈希，避免只根据 WebSocket 已连接状态判断成功。

## 项目结构

```text
web_service/
├── app.py               # FastAPI、源人脸上传、WebSocket 推理
├── index.html           # 浏览器摄像头界面
├── setup-web.sh         # 首次安装
├── start-web.sh         # 后台启动与健康检查
├── stop-web.sh          # 安全停止受管进程
├── restart-web.sh       # 重启
├── status-web.sh        # 状态与实际 Provider
├── run-web.sh           # uvicorn 入口
└── smoke-test.py        # 动态帧冒烟测试
```

上游桌面版代码仍保留在仓库中，可以继续参考 `run.py` 与 `modules/`。本 README 以这个仓库新增的浏览器实时体验为主。

## 安全、授权与使用边界

- 只使用本人或已经获得明确授权的人脸素材。
- 公开发布时清楚标注 AI 生成／换脸内容，并遵守平台规则与当地法律。
- 当前 Web 服务没有身份验证、会话隔离、审计和限流，不适合直接公网部署。
- 项目代码沿用上游 [AGPL-3.0](./LICENSE)。
- InsightFace 代码许可与预训练模型许可不是一回事。模型不随仓库分发；使用前请自行确认模型提供方的授权范围，尤其不要默认用于商业项目。

## 上游项目

本仓库建立在 [hacksider/Deep-Live-Cam](https://github.com/hacksider/Deep-Live-Cam) 之上。感谢上游维护者以及 InsightFace、ONNX Runtime、FastAPI 等项目。

浏览器版的详细中文说明见 [WEB_DEMO_ZH.md](./WEB_DEMO_ZH.md)。
