# 架构说明

## 目标架构

```text
手机端 H5/PWA/小程序/App
    |
    | HTTPS 443
    v
Nginx
    |
    | http://127.0.0.1:8000
    v
TTS Gateway
    |
    +-- GPT-SoVITS hot instance: 127.0.0.1:9880
    +-- GPT-SoVITS cold pool:    127.0.0.1:9890
    +-- CosyVoice local/http:    127.0.0.1:9901
    +-- Qwen3-TTS local/http:    127.0.0.1:9902
```

## 为什么要 Gateway

- 隐藏真实模型权重路径和参考音频路径。
- 统一不同 TTS 架构的调用协议。
- 实现模型、参考音频选择。
- 实现用户录音上传、转码、鉴权、限流、审计。
- 对 GPT-SoVITS 冷门模型热切换加锁，避免串模型。

## 当前代码分层

```text
gateway/app/
├── api/routes/          # HTTP 路由，只做请求/响应映射
├── domain/              # VoiceCatalog、ReferenceLibrary、SynthesisService
├── infrastructure/      # SqliteGatewayRepository
├── adapters/            # GPT-SoVITS/CosyVoice/Qwen3-TTS 适配器
├── container.py         # 组装 catalog/repository/services
└── main.py              # FastAPI app 入口兼容层

mobile_web/src/
├── apiClient.js         # API base、鉴权头、请求回退
├── store.js             # 轻量状态，共享 tab / voice / reference
├── referenceWorkspace.js# 参考音频工作台与 reference 渲染
├── recorder.js          # 录音与上传
├── synthesizer.js       # 合成请求
└── main.js              # 双页切换与页面事件绑定
```

这样做的目标是让“新增模型后端”“修改参考音频管理”“修改 H5 交互”分别落在不同层里，不再横切改动单个大文件。

当前 H5 采用双页结构：

- `合成`：共享当前 `voice_id` / `reference_id`，完成一次合成主流程
- `参考音频`：只管理当前模型下的上传素材，并可显式设为当前参考音频

## 核心对象

### voice_id

一个可选的 TTS 模型能力，可以是 GPT-SoVITS、CosyVoice、Qwen3-TTS 或其他架构。

### speaker_id

服务端内部元数据。当前 H5 不直接暴露它，实际合成以 `reference_id` 为准；如后端模型需要原生 speaker，可由 `reference_id` 反推出对应 speaker。

### reference_id

参考音频或虚拟音色描述。分为：

- preset: 服务端预置音频。
- uploaded: 用户手机端上传录音。
- virtual: 没有真实音频，例如 Qwen3-TTS 的 voice design 文本描述。

## 热模型和冷模型

- hot: 常驻实例，延迟低，占显存。
- cold: 共用 cold_pool，请求时通过模型切换接口加载权重，必须加锁。

## 安全边界

手机端只能访问 Gateway：

- `/api/voices`
- `/api/references`
- `/api/ref-audios/upload`
- `/api/ref-audios/{reference_id}/audio`
- `/api/ref-audios/{reference_id}`
- `/api/tts`
- `/api/jobs`

手机端不能访问：

- GPT-SoVITS `/set_gpt_weights`
- GPT-SoVITS `/set_sovits_weights`
- GPT-SoVITS `/control`
- 真实服务器路径
