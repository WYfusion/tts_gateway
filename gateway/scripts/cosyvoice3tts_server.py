#!/usr/bin/env python3
from __future__ import annotations

import argparse
import atexit
import io
import shutil
import subprocess
import sys
import tempfile
import types
import wave
from os import PathLike
from pathlib import Path
from typing import Any, Literal

import torch
import torchaudio
from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field
import uvicorn


def patch_hf_hub_compat() -> None:
    try:
        import huggingface_hub  # pylint: disable=import-outside-toplevel
    except Exception:
        return
    if not hasattr(huggingface_hub, 'cached_download') and hasattr(huggingface_hub, 'hf_hub_download'):
        huggingface_hub.cached_download = huggingface_hub.hf_hub_download


def patch_modelscope_stub() -> None:
    if 'modelscope' in sys.modules:
        return
    module = types.ModuleType('modelscope')

    def snapshot_download(model_id: str):
        return model_id

    module.snapshot_download = snapshot_download
    sys.modules['modelscope'] = module


def append_runtime_paths(cosyvoice_repo: Path, matcha_tts_dir: Path | None) -> None:
    repo = str(cosyvoice_repo.resolve())
    if repo not in sys.path:
        sys.path.append(repo)
    if matcha_tts_dir is not None:
        matcha = str(matcha_tts_dir.resolve())
        if matcha not in sys.path:
            sys.path.append(matcha)


def copy_model_tree(base_model_dir: Path, runtime_model_dir: Path) -> None:
    if runtime_model_dir.exists():
        shutil.rmtree(runtime_model_dir)
    runtime_model_dir.mkdir(parents=True, exist_ok=True)
    for src in base_model_dir.iterdir():
        dst = runtime_model_dir / src.name
        if src.is_dir():
            shutil.copytree(src, dst)
        else:
            shutil.copy2(src, dst)


def prepare_runtime_model_dir(base_model_dir: Path, runtime_model_dir: Path, llm_checkpoint: Path | None) -> Path:
    if not (base_model_dir / 'cosyvoice3.yaml').exists():
        raise RuntimeError(f'Base model directory does not contain cosyvoice3.yaml: {base_model_dir}')

    if llm_checkpoint is None:
        return base_model_dir

    copy_model_tree(base_model_dir, runtime_model_dir)
    checkpoint = torch.load(llm_checkpoint, map_location='cpu')
    if isinstance(checkpoint, dict):
        checkpoint.pop('epoch', None)
        checkpoint.pop('step', None)
    torch.save(checkpoint, runtime_model_dir / 'llm.pt')
    return runtime_model_dir


def resolve_runtime_model_dir(
    model_dir: Path | None,
    base_model_dir: Path,
    runtime_model_dir: Path,
    llm_checkpoint: Path | None,
) -> tuple[Path, bool]:
    if model_dir is not None:
        if not (model_dir / 'cosyvoice3.yaml').exists():
            raise RuntimeError(f'Model directory does not contain cosyvoice3.yaml: {model_dir}')
        return model_dir, False
    return prepare_runtime_model_dir(base_model_dir, runtime_model_dir, llm_checkpoint), llm_checkpoint is not None


def pcm16_wav_bytes(tts_speech: torch.Tensor, sample_rate: int) -> bytes:
    waveform = tts_speech.detach().cpu().squeeze(0).clamp(-1, 1).numpy()
    pcm16 = (waveform * 32767.0).astype('int16')
    with io.BytesIO() as buffer:
        with wave.open(buffer, 'wb') as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(pcm16.tobytes())
        return buffer.getvalue()


def transcode_audio(wav_bytes: bytes, fmt: str, ffmpeg_bin: str) -> bytes:
    if fmt == 'wav':
        return wav_bytes

    suffix = '.aac' if fmt == 'aac' else '.ogg'
    with tempfile.TemporaryDirectory(prefix='cosyvoice3tts_audio_') as tmpdir:
        in_path = Path(tmpdir) / 'input.wav'
        out_path = Path(tmpdir) / f'output{suffix}'
        in_path.write_bytes(wav_bytes)
        cmd = [ffmpeg_bin, '-y', '-i', str(in_path), '-vn', '-ac', '1']
        if fmt == 'aac':
            cmd.extend(['-c:a', 'aac', '-b:a', '128k'])
        elif fmt == 'ogg':
            cmd.extend(['-c:a', 'libvorbis', '-q:a', '4'])
        else:
            raise HTTPException(status_code=400, detail=f'Unsupported output format: {fmt}')
        cmd.append(str(out_path))
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if result.returncode != 0 or not out_path.exists():
            raise HTTPException(status_code=500, detail='ffmpeg transcode failed: ' + result.stderr[-500:])
        return out_path.read_bytes()


def install_load_wav_compat_patch() -> None:
    import cosyvoice.cli.frontend as cosyvoice_frontend  # pylint: disable=import-outside-toplevel
    import cosyvoice.utils.file_utils as cosyvoice_file_utils  # pylint: disable=import-outside-toplevel

    def robust_load_wav(wav: str | PathLike[str] | torch.Tensor, target_sr: int, min_sr: int = 16000) -> torch.Tensor:
        if isinstance(wav, torch.Tensor):
            speech = wav.detach().cpu()
            if speech.ndim == 1:
                speech = speech.unsqueeze(0)
            elif speech.ndim == 2 and speech.shape[0] > 1:
                speech = speech.mean(dim=0, keepdim=True)
            elif speech.ndim != 2:
                raise ValueError(f'Unsupported waveform tensor shape: {tuple(speech.shape)}')
            return speech

        speech, sample_rate = torchaudio.load(str(wav), backend='soundfile')
        speech = speech.mean(dim=0, keepdim=True)
        if sample_rate != target_sr:
            assert sample_rate >= min_sr, f'wav sample rate {sample_rate} must be greater than {target_sr}'
            speech = torchaudio.transforms.Resample(orig_freq=sample_rate, new_freq=target_sr)(speech)
        return speech

    cosyvoice_file_utils.load_wav = robust_load_wav
    cosyvoice_frontend.load_wav = robust_load_wav


class CosyVoice3Request(BaseModel):
    text: str = Field(min_length=1)
    text_lang: str = 'zh'
    reference_audio_path: str
    prompt_text: str = Field(min_length=1)
    prompt_lang: str = 'zh'
    prompt_text_prefix: str | None = None
    format: str = 'wav'
    speed: float = Field(default=1.0, ge=0.5, le=2.0)
    streaming: bool = False
    synthesis_mode: Literal['zero_shot', 'cross_lingual', 'instruction_control'] = 'zero_shot'
    voice_prompt: str | None = None
    extra: dict[str, Any] = {}


app = FastAPI(title='cosyvoice3tts-local')
state: dict[str, Any] = {}


def has_endofprompt_marker(text: str) -> bool:
    return '<|endofprompt|>' in text


def build_zero_shot_prompt(prompt_text: str, prompt_text_prefix: str | None) -> str:
    if has_endofprompt_marker(prompt_text):
        return prompt_text
    prefix = prompt_text_prefix or 'You are a helpful assistant.<|endofprompt|>'
    return f'{prefix}{prompt_text}'


def build_cross_lingual_text(tts_text: str) -> str:
    if has_endofprompt_marker(tts_text):
        return tts_text
    return f'You are a helpful assistant.<|endofprompt|>{tts_text}'


def build_instruction_prompt(instruct_text: str, prompt_text_prefix: str | None) -> str:
    if has_endofprompt_marker(instruct_text):
        return instruct_text

    normalized = instruct_text.strip()
    if not normalized:
        raise HTTPException(status_code=400, detail='instruction_control mode requires instruct_text')

    if prompt_text_prefix and has_endofprompt_marker(prompt_text_prefix):
        head = prompt_text_prefix.replace('<|endofprompt|>', '').strip()
        if head:
            return f'{head} {normalized}<|endofprompt|>'
    return f'You are a helpful assistant. {normalized}<|endofprompt|>'


@app.get('/healthz')
async def healthz():
    return {'ok': True, 'model_dir': str(state['runtime_model_dir'])}


@app.post('/api/v1/tts')
async def synthesize(request: CosyVoice3Request):
    if request.streaming:
        raise HTTPException(status_code=400, detail='CosyVoice3 local bridge does not support streaming yet')

    reference_audio_path = Path(request.reference_audio_path)
    if not reference_audio_path.exists():
        raise HTTPException(status_code=400, detail=f'Reference audio not found: {reference_audio_path}')

    if request.format not in {'wav', 'aac', 'ogg'}:
        raise HTTPException(status_code=400, detail=f'Unsupported output format: {request.format}')

    prompt_text = request.prompt_text.strip()
    prompt_text_prefix = request.prompt_text_prefix
    if prompt_text_prefix is None:
        prompt_text_prefix = state.get('instruct_prefix')

    cosyvoice = state['cosyvoice']
    prompt_wav = str(reference_audio_path)

    try:
        if request.synthesis_mode == 'zero_shot':
            prompt_text = build_zero_shot_prompt(prompt_text, prompt_text_prefix)
            results = cosyvoice.inference_zero_shot(
                request.text,
                prompt_text,
                prompt_wav,
                stream=False,
                speed=request.speed,
            )
        elif request.synthesis_mode == 'cross_lingual':
            tts_text = build_cross_lingual_text(request.text)
            results = cosyvoice.inference_cross_lingual(
                tts_text,
                prompt_wav,
                stream=False,
                speed=request.speed,
            )
        elif request.synthesis_mode == 'instruction_control':
            instruct_text = (
                str(request.extra.get('instruct_text', '')).strip()
                or (request.voice_prompt or '').strip()
            )
            instruct_text = build_instruction_prompt(instruct_text, prompt_text_prefix)
            results = cosyvoice.inference_instruct2(
                request.text,
                instruct_text,
                prompt_wav,
                stream=False,
                speed=request.speed,
            )
        else:  # pragma: no cover - guarded by pydantic
            raise HTTPException(status_code=400, detail=f'Unsupported synthesis mode: {request.synthesis_mode}')
        first = next(iter(results), None)
    except StopIteration:
        first = None
    except HTTPException:
        raise
    except Exception as exc:  # pragma: no cover - defensive runtime error path
        raise HTTPException(status_code=500, detail=f'CosyVoice3 inference failed: {exc}') from exc

    if not first or 'tts_speech' not in first:
        raise HTTPException(status_code=500, detail='CosyVoice3 returned no audio')

    wav_bytes = pcm16_wav_bytes(first['tts_speech'], cosyvoice.sample_rate)
    payload = transcode_audio(wav_bytes, request.format, state['ffmpeg_bin'])
    return Response(content=payload, media_type=f'audio/{request.format}')


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Local CosyVoice3 HTTP bridge for tts_gateway')
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=9903)
    parser.add_argument('--cosyvoice-repo', default='/home/rtx5090/data/wy/LLM/CosyVoice')
    parser.add_argument('--matcha-tts-dir', default=None)
    parser.add_argument('--model-dir', default=None)
    parser.add_argument('--base-model-dir', default='/home/rtx5090/data/wy/LLM/CosyVoice/pretrained_models/Fun-CosyVoice3-0.5B')
    parser.add_argument('--llm-checkpoint', default=None)
    parser.add_argument('--runtime-model-dir', default='/tmp/cosyvoice3tts_runtime')
    parser.add_argument('--instruct-prefix', default='You are a helpful assistant.<|endofprompt|>')
    parser.add_argument('--ffmpeg-bin', default='ffmpeg')
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    cosyvoice_repo = Path(args.cosyvoice_repo)
    matcha_tts_dir = Path(args.matcha_tts_dir) if args.matcha_tts_dir else cosyvoice_repo / 'third_party' / 'Matcha-TTS'
    model_dir = Path(args.model_dir) if args.model_dir else None
    base_model_dir = Path(args.base_model_dir)
    llm_checkpoint = Path(args.llm_checkpoint) if args.llm_checkpoint else None
    runtime_model_dir = Path(args.runtime_model_dir)

    if not cosyvoice_repo.exists():
        raise SystemExit(f'CosyVoice repo not found: {cosyvoice_repo}')
    if model_dir is None and not base_model_dir.exists():
        raise SystemExit(f'Base model dir not found: {base_model_dir}')
    if llm_checkpoint is not None and not llm_checkpoint.exists():
        raise SystemExit(f'LLM checkpoint not found: {llm_checkpoint}')
    if model_dir is not None and not model_dir.exists():
        raise SystemExit(f'Model dir not found: {model_dir}')

    patch_hf_hub_compat()
    patch_modelscope_stub()
    append_runtime_paths(cosyvoice_repo, matcha_tts_dir)

    from cosyvoice.cli.cosyvoice import AutoModel  # pylint: disable=import-outside-toplevel
    install_load_wav_compat_patch()

    runtime_dir, should_cleanup_runtime_dir = resolve_runtime_model_dir(
        model_dir,
        base_model_dir,
        runtime_model_dir,
        llm_checkpoint,
    )
    if should_cleanup_runtime_dir:
        atexit.register(lambda: shutil.rmtree(runtime_dir, ignore_errors=True))

    cosyvoice = AutoModel(model_dir=str(runtime_dir))
    state['cosyvoice'] = cosyvoice
    state['ffmpeg_bin'] = args.ffmpeg_bin
    state['runtime_model_dir'] = runtime_dir
    state['instruct_prefix'] = args.instruct_prefix

    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == '__main__':
    main()
