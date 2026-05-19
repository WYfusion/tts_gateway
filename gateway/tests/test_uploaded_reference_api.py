import asyncio
import importlib
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path


TEST_VOICES_YAML = """
voices:
  test_voice:
    name: Test Voice
    description: test
    backend: mock
    supports_user_reference: true
    default_speaker_id: alpha
    default_reference_id: alpha_default
    speakers:
      alpha:
        name: Alpha
        default_reference_id: alpha_default
      beta:
        name: Beta
        default_reference_id: beta_default
    references:
      alpha_default:
        name: Alpha Default
        speaker_id: alpha
        audio_path: /tmp/alpha.wav
        prompt_text: alpha
        prompt_lang: zh
      beta_default:
        name: Beta Default
        speaker_id: beta
        audio_path: /tmp/beta.wav
        prompt_text: beta
        prompt_lang: zh
"""


def clear_app_modules():
    for name in list(sys.modules):
        if name == "app" or name.startswith("app."):
            del sys.modules[name]


class UploadedReferenceApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmpdir = tempfile.TemporaryDirectory()
        root = Path(cls.tmpdir.name)
        cls.data_dir = root / "data"
        cls.upload_dir = cls.data_dir / "uploads"
        cls.output_dir = cls.data_dir / "outputs"
        cls.voice_config = root / "voices.yaml"
        cls.voice_config.write_text(TEST_VOICES_YAML, encoding="utf-8")

        os.environ["APP_ENV"] = "dev"
        os.environ["VOICE_CONFIG"] = str(cls.voice_config)
        os.environ["DATA_DIR"] = str(cls.data_dir)
        os.environ["UPLOAD_DIR"] = str(cls.upload_dir)
        os.environ["OUTPUT_DIR"] = str(cls.output_dir)

        clear_app_modules()
        cls.main = importlib.import_module("app.main")
        cls.storage = importlib.import_module("app.storage")

        cls.alpha_audio = cls.upload_dir / "alpha.wav"
        cls.beta_audio = cls.upload_dir / "beta.wav"
        cls.upload_dir.mkdir(parents=True, exist_ok=True)
        cls.alpha_audio.write_bytes(b"alpha")
        cls.beta_audio.write_bytes(b"beta")

        cls.alpha_ref = cls.storage.create_uploaded_reference(
            owner="dev-user",
            voice_id="test_voice",
            speaker_id="alpha",
            audio_path=str(cls.alpha_audio),
            prompt_text="alpha uploaded",
            prompt_lang="zh",
            meta={"display_name": "Alpha Upload"},
        )
        cls.beta_ref = cls.storage.create_uploaded_reference(
            owner="dev-user",
            voice_id="test_voice",
            speaker_id="beta",
            audio_path=str(cls.beta_audio),
            prompt_text="beta uploaded",
            prompt_lang="zh",
            meta={"display_name": "Beta Upload"},
        )

    @classmethod
    def tearDownClass(cls):
        cls.tmpdir.cleanup()
        clear_app_modules()

    def test_lists_uploaded_references_for_entire_voice_by_default(self):
        payload = asyncio.run(
            self.main.list_references(
                voice_id="test_voice",
                speaker_id=None,
                owner="dev-user",
            )
        )

        items = [item for item in payload["references"] if item.type == "uploaded"]
        self.assertEqual(len(items), 2)
        self.assertCountEqual(
            [item.reference_id for item in items],
            [self.alpha_ref, self.beta_ref],
        )
        self.assertEqual(
            {item.reference_id: item.speaker_id for item in items},
            {self.alpha_ref: "alpha", self.beta_ref: "beta"},
        )

    def test_reference_listing_keeps_uploaded_refs_voice_scoped(self):
        payload = asyncio.run(
            self.main.list_references(
                voice_id="test_voice",
                speaker_id="alpha",
                owner="dev-user",
            )
        )

        uploaded = [item for item in payload["references"] if item.type == "uploaded"]
        presets = [item for item in payload["references"] if item.type != "uploaded"]
        self.assertEqual(len(uploaded), 2)
        self.assertCountEqual(
            [item.reference_id for item in uploaded],
            [self.alpha_ref, self.beta_ref],
        )
        self.assertEqual(
            {item.reference_id: item.speaker_id for item in presets},
            {"alpha_default": "alpha", "beta_default": "beta"},
        )

    def test_uploaded_reference_supports_update_and_preview_url(self):
        payload = asyncio.run(
            self.main.update_uploaded_reference(
                self.alpha_ref,
                self.main.UpdateUploadedReferenceIn(
                    name="Alpha Renamed",
                    prompt_text="alpha updated",
                    prompt_lang="zh",
                ),
                owner="dev-user",
            )
        )

        self.assertEqual(payload.reference_id, self.alpha_ref)
        self.assertEqual(payload.name, "Alpha Renamed")
        self.assertEqual(payload.prompt_text, "alpha updated")
        self.assertTrue(payload.preview_url.endswith(f"/api/ref-audios/{self.alpha_ref}/audio"))

    def test_uploaded_reference_delete_removes_record_and_audio(self):
        ref_id = self.storage.create_uploaded_reference(
            owner="dev-user",
            voice_id="test_voice",
            speaker_id=None,
            audio_path=str(self.alpha_audio),
            prompt_text="to delete",
            prompt_lang="zh",
            meta={"display_name": "Delete Me"},
        )
        extra_audio = self.upload_dir / "delete.wav"
        extra_audio.write_bytes(b"delete")
        with sqlite3.connect(self.storage.DB_PATH) as con:
            con.execute(
                "UPDATE user_references SET audio_path=? WHERE reference_id=?",
                (str(extra_audio), ref_id),
            )

        payload = asyncio.run(
            self.main.delete_uploaded_reference(
                ref_id,
                owner="dev-user",
            )
        )

        self.assertEqual(payload["reference_id"], ref_id)
        self.assertIsNone(self.storage.get_uploaded_reference("dev-user", ref_id))
        self.assertFalse(extra_audio.exists())


if __name__ == "__main__":
    unittest.main()
