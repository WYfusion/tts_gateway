import unittest

from app.adapters.cosyvoice3_local import CosyVoice3LocalAdapter
from app.schemas import TTSRequest


class _Registry:
    settings = {'request_timeout_sec': 123}


class _Response:
    def __init__(self, status_code=200, content=b'audio', text='ok'):
        self.status_code = status_code
        self.content = content
        self.text = text


class _AsyncClient:
    calls = []
    response = _Response()

    def __init__(self, timeout):
        self.timeout = timeout

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def post(self, url, json):
        self.__class__.calls.append({'url': url, 'json': json, 'timeout': self.timeout})
        return self.__class__.response


class CosyVoice3LocalAdapterTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.adapter = CosyVoice3LocalAdapter(_Registry())
        self.req = TTSRequest(
            voice_id='cosyvoice3_local_example',
            text='测试文本',
            text_lang='zh',
            reference_id='zhongli',
            format='wav',
            speed=1.1,
            streaming=False,
            synthesis_mode='instruction_control',
            voice_prompt='语气更沉稳，停顿自然',
            extra={'temperature': 0.8},
        )
        self.voice = {
            'endpoint': 'http://127.0.0.1:9903',
            'prompt_text_prefix': 'You are a helpful assistant.<|endofprompt|>',
        }
        self.reference = {
            'audio_path': '/tmp/zhongli.wav',
            'prompt_text': '那些事，自会有玉京台的大人物考虑。',
            'prompt_lang': 'zh',
        }

    async def test_maps_gateway_request_to_local_bridge_payload(self):
        from app.adapters import cosyvoice3_local as module

        original_client = module.httpx.AsyncClient
        try:
            _AsyncClient.calls = []
            _AsyncClient.response = _Response(status_code=200, content=b'voice-bytes')
            module.httpx.AsyncClient = _AsyncClient
            audio, media_type = await self.adapter.synthesize(
                voice_id='cosyvoice3_local_example',
                voice=self.voice,
                reference=self.reference,
                req=self.req,
                aux_references=[],
            )
        finally:
            module.httpx.AsyncClient = original_client

        self.assertEqual(audio, b'voice-bytes')
        self.assertEqual(media_type, 'audio/wav')
        self.assertEqual(len(_AsyncClient.calls), 1)
        call = _AsyncClient.calls[0]
        self.assertEqual(call['url'], 'http://127.0.0.1:9903/api/v1/tts')
        self.assertEqual(call['timeout'], 123)
        self.assertEqual(
            call['json'],
            {
                'text': '测试文本',
                'text_lang': 'zh',
                'reference_audio_path': '/tmp/zhongli.wav',
                'prompt_text': '那些事，自会有玉京台的大人物考虑。',
                'prompt_lang': 'zh',
                'prompt_text_prefix': 'You are a helpful assistant.<|endofprompt|>',
                'format': 'wav',
                'speed': 1.1,
                'streaming': False,
                'synthesis_mode': 'instruction_control',
                'voice_prompt': '语气更沉稳，停顿自然',
                'extra': {'temperature': 0.8},
            },
        )

    async def test_raises_gateway_error_on_backend_failure(self):
        from app.adapters import cosyvoice3_local as module

        original_client = module.httpx.AsyncClient
        try:
            _AsyncClient.calls = []
            _AsyncClient.response = _Response(status_code=500, text='backend failed')
            module.httpx.AsyncClient = _AsyncClient
            with self.assertRaises(Exception) as ctx:
                await self.adapter.synthesize(
                    voice_id='cosyvoice3_local_example',
                    voice=self.voice,
                    reference=self.reference,
                    req=self.req,
                    aux_references=[],
                )
        finally:
            module.httpx.AsyncClient = original_client

        self.assertIn('CosyVoice3 synth failed', str(ctx.exception))
