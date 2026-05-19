# 添加新 TTS 后端

## 1. 新建适配器

在 `gateway/app/adapters/` 下新建文件，例如：

```python
from app.schemas import TTSRequest
from .base import TTSAdapter

class MyTTSAdapter(TTSAdapter):
    async def synthesize(self, *, voice_id, voice, reference, req: TTSRequest, aux_references):
        # 把 Gateway 的统一参数转换成你的模型参数。
        audio_bytes = b"..."
        return audio_bytes, "audio/wav"
```

## 2. 注册适配器

编辑 `gateway/app/domain/synthesis_service.py`：

```python
self.adapters = {
    'my_tts': MyTTSAdapter(catalog),
}
```

## 3. 配置 voices.yaml

```yaml
voices:
  my_voice:
    name: 新模型
    backend: my_tts
    mode: hot
    endpoint: http://127.0.0.1:9910
    languages: [zh]
    supports_user_reference: true
    default_speaker_id: default
    default_reference_id: default_ref
    speakers:
      default:
        name: 默认
        default_reference_id: default_ref
    references:
      default_ref:
        type: preset
        name: 默认参考
        audio_path: /srv/mytts/ref.wav
        prompt_text: 参考音频文本
        prompt_lang: zh
```

手机端通常无需修改，因为它只认统一协议；只要新后端仍然遵守 `voice_id/reference_id/text` 这套抽象即可。

## CosyVoice3 推荐接法

对于 CosyVoice3 这类重量级本地模型，推荐不要直接塞进 Gateway 进程，而是：

1. 在 `gateway/app/adapters/` 里新增一个很薄的 adapter
2. 单独起一个只监听 `127.0.0.1` 的本地 HTTP 服务
3. 让这个服务固定暴露 `POST /api/v1/tts`
4. 在 `voices.yaml` 中通过 `backend + endpoint` 注册成普通 `voice_id`

当前仓库已经提供：

- `gateway/app/adapters/cosyvoice3_local.py`
- `gateway/scripts/cosyvoice3tts_server.py`
- `gateway/scripts/run_cosyvoice3tts.sh`

这样 Web 端就可以在 GPT-SoVITS、CosyVoice3、Qwen3-TTS 之间切换，而不需要改主流程。
