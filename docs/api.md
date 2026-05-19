# API 说明

## GET /api/voices

获取可用模型、说话人和能力。

## GET /api/references

参数：

- `voice_id`

返回指定模型下的预设参考音频和该模型下的用户上传参考音频。

## POST /api/ref-audios/upload

`multipart/form-data`：

- `voice_id`
- `prompt_text`
- `prompt_lang`
- `consent=true`
- `audio_file`

返回：

```json
{
  "reference_id": "user_ref_xxx",
  "type": "uploaded",
  "status": "ready",
  "name": "我的录音"
}
```

## GET /api/ref-audios/{reference_id}/audio

获取某条已上传参考音频的可回放音频。

## PATCH /api/ref-audios/{reference_id}

更新某条已上传参考音频的显示名称和参考文本。

## DELETE /api/ref-audios/{reference_id}

删除某条已上传参考音频。

## POST /api/tts

请求：

```json
{
  "voice_id": "gpt_sovits_s2proplus_20speaker",
  "reference_id": "paimon",
  "text": "你好，这是测试。",
  "text_lang": "zh",
  "format": "aac",
  "streaming": false,
  "speed": 1.0
}
```

响应：音频二进制。

## POST /api/jobs

异步合成接口。返回 `job_id`。

## GET /api/jobs/{job_id}

查询异步任务状态。

## GET /api/audio/{job_id}

获取异步任务音频。
