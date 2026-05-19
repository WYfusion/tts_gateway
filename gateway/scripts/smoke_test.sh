#!/usr/bin/env bash
set -euo pipefail
TOKEN=${API_TOKEN:-change-me-dev-token}
BASE=${BASE:-http://127.0.0.1:8000}

curl -s "$BASE/api/health" | python -m json.tool
curl -s -H "Authorization: Bearer $TOKEN" "$BASE/api/voices" | python -m json.tool
curl -X POST "$BASE/api/tts" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"voice_id":"gpt_sovits_s2proplus_20speaker","text":"嗯，事实是这样的，巴尔与巴尔泽布其实是一对双生魔神。","text_lang":"zh","format":"aac"}' \
  --output test_gateway.aac
ls -lh test_gateway.aac
