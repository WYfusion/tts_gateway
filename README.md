# TTS Gateway

统一的多后端 TTS 网关，用一个 FastAPI 服务封装 GPT-SoVITS、CosyVoice、Qwen3-TTS 等本地推理后端，并提供一个可直接调试的 H5/PWA 客户端。

这个仓库只保存网关、Web 客户端、部署脚本和示例配置。模型权重、虚拟环境、本地 `.env`、用户上传音频、生成音频、SQLite 数据库和私有 `voices.yaml` 不应提交到 Git。

## Features

- **统一 API**：客户端通过 `/api/tts`、`/api/voices` 和 `/api/references` 调用不同 TTS 后端。
- **多模型后端**：内置 GPT-SoVITS、CosyVoice/CosyVoice3、Qwen3-TTS HTTP 适配器骨架。
- **参考音频管理**：支持预置参考音频和用户上传参考音频，包含回放、改名、改文本和删除。
- **异步任务**：提供 `/api/jobs` 创建异步合成任务，并通过 `/api/audio/{job_id}` 拉取结果。
- **安全边界清晰**：客户端只接触 Gateway，不暴露模型权重路径、参考音频真实路径或原生推理服务管理接口。
- **移动端 Demo**：`mobile_web/` 提供本地可运行的 H5/PWA 调试界面。

## Repository Layout

```text
tts_gateway/
├── gateway/                  # FastAPI Gateway
│   ├── app/
│   │   ├── api/routes/       # HTTP routes
│   │   ├── adapters/         # Backend adapters
│   │   ├── domain/           # Catalog, references, synthesis service
│   │   ├── infrastructure/   # SQLite repository
│   │   ├── container.py      # Service wiring
│   │   └── main.py           # FastAPI application entry
│   ├── configs/
│   │   └── voices.example.yaml
│   ├── scripts/              # Local service launch and smoke-test scripts
│   ├── tests/
│   └── requirements.txt
├── mobile_web/               # Browser client / PWA demo
├── deploy/                   # Nginx and host deployment helpers
└── docs/                     # Architecture, API, backend extension notes
```

## Requirements

- Python 3.10+
- `ffmpeg` available in `PATH`
- One or more local TTS backends, depending on the configured voices
- Linux host recommended for GPU-backed inference services

## Quick Start

### 1. Clone and enter the repository

```bash
git clone git@github.com:WYfusion/tts_gateway.git
cd tts_gateway
```

### 2. Create local configuration

```bash
cd gateway
cp .env.example .env
cp configs/voices.example.yaml configs/voices.yaml
```

Edit `gateway/.env` and `gateway/configs/voices.yaml` for your machine. Keep `voices.yaml` local because it usually contains absolute paths to model weights and reference audio files.

### 3. Install Gateway dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 4. Start backend services

Start only the backend services that are enabled in `configs/voices.yaml`.

GPT-SoVITS cluster helper:

```bash
bash scripts/run_gptsovits_cluster.sh list
bash scripts/run_gptsovits_cluster.sh start gpt_sovits_s2proplus_20speaker
```

CosyVoice3 local HTTP bridge:

```bash
bash scripts/run_cosyvoice3tts.sh
```

Qwen3-TTS is represented by the `qwen3tts_local` adapter. It expects a separate local service at the configured endpoint, exposing:

```text
POST /api/v1/tts
```

### 5. Start the Gateway

```bash
bash scripts/run_gateway.sh
```

The default Gateway URL is:

```text
http://127.0.0.1:8000
```

### 6. Run smoke tests

```bash
bash scripts/smoke_test.sh
```

The smoke test calls health, voice listing, and one synthesis request. It writes a local `test_gateway.*` audio file, which is intentionally ignored by Git.

## Web Client

Start the local browser client after the Gateway is running:

```bash
cd ../mobile_web
../gateway/.venv/bin/uvicorn dev_server:app --host 127.0.0.1 --port 5173 --reload
```

Open:

```text
http://127.0.0.1:5173
```

For production, serve `mobile_web/` behind HTTPS and reverse-proxy `/api/` to the Gateway, for example with `deploy/nginx.tts.conf`.

## Configuration

The Gateway reads environment variables from `gateway/.env`.

| Variable | Default | Description |
| --- | --- | --- |
| `APP_ENV` | `dev` | Runtime environment. In `dev`, CORS allows all origins. |
| `API_TOKEN` | `change-me-dev-token` | Bearer token required by protected API routes. |
| `VOICE_CONFIG` | `./configs/voices.yaml` | Local voice catalog file. |
| `DATA_DIR` | `./data` | Runtime data directory. |
| `UPLOAD_DIR` | `./data/uploads` | Uploaded reference audio directory. |
| `OUTPUT_DIR` | `./data/outputs` | Async synthesis output directory. |
| `MAX_UPLOAD_MB` | `20` | Upload size limit for reference audio. |
| `MAX_TEXT_CHARS` | `800` | Maximum synthesis text length. |
| `DEFAULT_AUDIO_FORMAT` | `aac` | Default response audio format. |
| `PUBLIC_BASE_URL` | `http://127.0.0.1:8000` | Base URL used for async job audio links. |
| `FFMPEG_BIN` | `ffmpeg` | FFmpeg executable path. |

## API Overview

Protected routes require:

```http
Authorization: Bearer <API_TOKEN>
```

Main endpoints:

- `GET /api/health` - health check
- `GET /api/voices` - list configured voices and speakers
- `GET /api/references?voice_id=<voice_id>` - list preset and uploaded references
- `POST /api/ref-audios/upload` - upload a user reference audio file
- `PATCH /api/ref-audios/{reference_id}` - update uploaded reference metadata
- `DELETE /api/ref-audios/{reference_id}` - delete uploaded reference
- `POST /api/tts` - synthesize audio synchronously
- `POST /api/jobs` - create an async synthesis job
- `GET /api/jobs/{job_id}` - inspect async job state
- `GET /api/audio/{job_id}` - download async job output

See [docs/api.md](docs/api.md) for request examples and response shapes.

## Development

Run tests from `gateway/`:

```bash
source .venv/bin/activate
pip install pytest
python -m pytest
```

Useful scripts:

- `gateway/scripts/run_gateway.sh` - start the FastAPI Gateway
- `gateway/scripts/run_gptsovits_cluster.sh` - list/start configured GPT-SoVITS services
- `gateway/scripts/run_cosyvoice3tts.sh` - start the CosyVoice3 bridge
- `gateway/scripts/smoke_test.sh` - run a minimal end-to-end API check

## Publishing the Initial Repository

For a local repository that has not been pushed to GitHub yet:

```bash
git remote add origin git@github.com:WYfusion/tts_gateway.git
git branch -M main
git add .
git commit -m "docs: prepare initial tts gateway repository"
git push -u origin main
```

## Security Notes

- Expose only HTTPS to users. Keep raw model services bound to `127.0.0.1` or a private network.
- Do not commit `.env`, `voices.yaml`, SQLite databases, uploaded audio, generated audio, or model checkpoints.
- Replace the default `API_TOKEN` before any non-local deployment.
- Validate user consent before storing uploaded reference audio.
- Keep model paths and reference audio paths server-side; clients should only send `voice_id` and `reference_id`.

## Documentation

- [Architecture](docs/architecture.md)
- [API](docs/api.md)
- [Adding a Backend](docs/add_backend.md)

## License

No license file is included yet. Add a `LICENSE` file before publishing if this repository will be open source.
