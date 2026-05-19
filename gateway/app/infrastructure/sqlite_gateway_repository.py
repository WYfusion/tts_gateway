from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path
from uuid import uuid4


class SqliteGatewayRepository:
    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)

    @classmethod
    def from_settings(cls, settings) -> 'SqliteGatewayRepository':
        return cls(settings.resolve_path(settings.data_dir) / 'gateway.sqlite3')

    def init_db(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as con:
            con.execute(
                '''CREATE TABLE IF NOT EXISTS user_references (
                    reference_id TEXT PRIMARY KEY,
                    owner TEXT NOT NULL,
                    voice_id TEXT NOT NULL,
                    speaker_id TEXT,
                    audio_path TEXT NOT NULL,
                    prompt_text TEXT NOT NULL,
                    prompt_lang TEXT NOT NULL,
                    created_at INTEGER NOT NULL,
                    meta_json TEXT NOT NULL
                )'''
            )
            con.execute(
                '''CREATE TABLE IF NOT EXISTS jobs (
                    job_id TEXT PRIMARY KEY,
                    owner TEXT NOT NULL,
                    status TEXT NOT NULL,
                    audio_path TEXT,
                    error TEXT,
                    created_at INTEGER NOT NULL,
                    updated_at INTEGER NOT NULL,
                    meta_json TEXT NOT NULL
                )'''
            )

    def create_uploaded_reference(
        self,
        owner: str,
        voice_id: str,
        speaker_id: str | None,
        audio_path: str,
        prompt_text: str,
        prompt_lang: str,
        meta: dict,
    ) -> str:
        ref_id = 'user_ref_' + uuid4().hex[:12]
        now = int(time.time())
        with sqlite3.connect(self.db_path) as con:
            con.execute(
                'INSERT INTO user_references VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)',
                (ref_id, owner, voice_id, speaker_id, audio_path, prompt_text, prompt_lang, now, json.dumps(meta, ensure_ascii=False)),
            )
        return ref_id

    def get_uploaded_reference(self, owner: str, reference_id: str) -> dict | None:
        with sqlite3.connect(self.db_path) as con:
            row = con.execute(
                'SELECT reference_id, voice_id, speaker_id, audio_path, prompt_text, prompt_lang, created_at, meta_json FROM user_references WHERE reference_id=? AND owner=?',
                (reference_id, owner),
            ).fetchone()
        if not row:
            return None
        return self._uploaded_reference_from_row(row)

    def list_uploaded_references(self, owner: str, voice_id: str, speaker_id: str | None = None) -> list[dict]:
        del speaker_id
        sql = '''SELECT reference_id, voice_id, speaker_id, audio_path, prompt_text, prompt_lang, created_at, meta_json
                 FROM user_references
                 WHERE owner=? AND voice_id=?
                 ORDER BY created_at DESC'''
        with sqlite3.connect(self.db_path) as con:
            rows = con.execute(sql, [owner, voice_id]).fetchall()
        return [self._uploaded_reference_from_row(row) for row in rows]

    def get_latest_uploaded_reference(self, owner: str, voice_id: str, speaker_id: str | None = None) -> dict | None:
        refs = self.list_uploaded_references(owner, voice_id, speaker_id)
        return refs[0] if refs else None

    def update_uploaded_reference(
        self,
        owner: str,
        reference_id: str,
        *,
        prompt_text: str,
        prompt_lang: str,
        display_name: str,
    ) -> dict | None:
        ref = self.get_uploaded_reference(owner, reference_id)
        if not ref:
            return None
        meta = dict(ref.get('meta') or {})
        meta['display_name'] = display_name
        with sqlite3.connect(self.db_path) as con:
            con.execute(
                'UPDATE user_references SET prompt_text=?, prompt_lang=?, meta_json=? WHERE reference_id=? AND owner=?',
                (prompt_text, prompt_lang, json.dumps(meta, ensure_ascii=False), reference_id, owner),
            )
        return self.get_uploaded_reference(owner, reference_id)

    def delete_uploaded_reference(self, owner: str, reference_id: str) -> dict | None:
        ref = self.get_uploaded_reference(owner, reference_id)
        if not ref:
            return None
        with sqlite3.connect(self.db_path) as con:
            con.execute('DELETE FROM user_references WHERE reference_id=? AND owner=?', (reference_id, owner))
        return ref

    def create_job(self, owner: str, meta: dict) -> str:
        job_id = 'tts_' + uuid4().hex[:16]
        now = int(time.time())
        with sqlite3.connect(self.db_path) as con:
            con.execute(
                'INSERT INTO jobs VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
                (job_id, owner, 'queued', None, None, now, now, json.dumps(meta, ensure_ascii=False)),
            )
        return job_id

    def update_job(self, job_id: str, status: str, audio_path: str | None = None, error: str | None = None) -> None:
        now = int(time.time())
        with sqlite3.connect(self.db_path) as con:
            con.execute(
                'UPDATE jobs SET status=?, audio_path=?, error=?, updated_at=? WHERE job_id=?',
                (status, audio_path, error, now, job_id),
            )

    def get_job(self, owner: str, job_id: str) -> dict | None:
        with sqlite3.connect(self.db_path) as con:
            row = con.execute(
                'SELECT job_id, status, audio_path, error, meta_json FROM jobs WHERE job_id=? AND owner=?',
                (job_id, owner),
            ).fetchone()
        if not row:
            return None
        return {
            'job_id': row[0],
            'status': row[1],
            'audio_path': row[2],
            'error': row[3],
            'meta': json.loads(row[4]),
        }

    def _uploaded_reference_from_row(self, row) -> dict:
        return {
            'reference_id': row[0],
            'voice_id': row[1],
            'speaker_id': row[2],
            'type': 'uploaded',
            'audio_path': row[3],
            'prompt_text': row[4],
            'prompt_lang': row[5],
            'created_at': row[6],
            'meta': json.loads(row[7]),
        }
