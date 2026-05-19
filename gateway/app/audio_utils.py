from __future__ import annotations
from pathlib import Path
from uuid import uuid4
import subprocess
import wave
from fastapi import UploadFile, HTTPException
from .settings import settings

ALLOWED_SUFFIXES = {'.wav', '.mp3', '.m4a', '.aac', '.pcm', '.ogg', '.webm'}
MIN_REF_MS = 3000
MAX_REF_MS = 10000


def wav_duration_ms(path: str | Path) -> int:
    with wave.open(str(path), 'rb') as wf:
        frames = wf.getnframes()
        rate = wf.getframerate()
        if rate <= 0:
            raise ValueError('invalid wav sample rate')
        return int(frames * 1000 / rate)


async def save_and_normalize_upload(file: UploadFile, owner: str) -> tuple[str, int]:
    suffix = Path(file.filename or '').suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise HTTPException(status_code=400, detail=f'Unsupported audio format: {suffix}')

    owner_dir = settings.resolve_path(settings.upload_dir) / owner
    owner_dir.mkdir(parents=True, exist_ok=True)
    raw_path = owner_dir / f'raw_{uuid4().hex}{suffix}'
    wav_path = owner_dir / f'ref_{uuid4().hex}.wav'

    max_bytes = settings.max_upload_mb * 1024 * 1024
    size = 0
    with raw_path.open('wb') as f:
        while True:
            chunk = await file.read(1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            if size > max_bytes:
                raise HTTPException(status_code=413, detail='File too large')
            f.write(chunk)

    # 不要在这里激进裁剪静音。
    # GPT-SoVITS 要求参考音频 3~10 秒，silenceremove 可能把 5 秒录音裁成 <3 秒。
    cmd = [
        settings.ffmpeg_bin, '-y', '-i', str(raw_path),
        '-ac', '1', '-ar', '32000',
        '-af', 'loudnorm',
        '-c:a', 'pcm_s16le',
        str(wav_path)
    ]
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if p.returncode != 0:
        raise HTTPException(status_code=400, detail='ffmpeg failed: ' + p.stderr[-500:])

    try:
        raw_path.unlink(missing_ok=True)
    except Exception:
        pass

    try:
        duration_ms = wav_duration_ms(wav_path)
    except Exception as e:
        wav_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f'failed to read normalized wav duration: {e}')

    if duration_ms < MIN_REF_MS or duration_ms > MAX_REF_MS:
        wav_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=400,
            detail=(
                f'参考音频转码后时长为 {duration_ms/1000:.2f}s，GPT-SoVITS 要求 3~10s。'
                '请录制 4~8 秒连续说话，避免长时间静音。'
            ),
        )

    return str(wav_path.resolve()), duration_ms
