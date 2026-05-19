import { $ } from './dom.js';
import { fetchWithFallback, headers } from './apiClient.js';
import { currentReference, currentVoice } from './store.js';

const MODE_LABELS = {
  zero_shot: '普通克隆',
  cross_lingual: '跨语种克隆',
  instruction_control: '指令控制',
};

function availableModes(voice) {
  if (!voice) return ['zero_shot'];
  const modes = [];
  if (voice.supports_zero_shot !== false) modes.push('zero_shot');
  if (voice.supports_cross_lingual) modes.push('cross_lingual');
  if (voice.supports_instruction_control) modes.push('instruction_control');
  return modes.length ? modes : ['zero_shot'];
}

export function syncInstructionField() {
  const voice = currentVoice();
  const mode = $('synthesisMode').value || 'zero_shot';
  const hasAdvancedModes = Boolean(voice && (voice.supports_cross_lingual || voice.supports_instruction_control));

  $('textLangField').hidden = hasAdvancedModes;
  $('modeZeroShotView').hidden = !(hasAdvancedModes && mode === 'zero_shot');
  $('modeCrossLingualView').hidden = !(hasAdvancedModes && mode === 'cross_lingual');
  $('modeInstructionView').hidden = !(hasAdvancedModes && mode === 'instruction_control');
  $('activeModeBadge').textContent = MODE_LABELS[mode];

  if (hasAdvancedModes && mode === 'cross_lingual') {
    $('ttsTextLabel').textContent = '要合成的文本';
    $('ttsText').placeholder = '直接输入目标语种文本';
  } else if (hasAdvancedModes && mode === 'instruction_control') {
    $('ttsTextLabel').textContent = '要合成的文本';
    $('ttsText').placeholder = '输入需要按指令表达的文本';
  } else {
    $('ttsTextLabel').textContent = '要合成的文本';
    $('ttsText').placeholder = '输入要合成的文本';
  }
}

export function syncSynthesisControls() {
  const voice = currentVoice();
  const modes = availableModes(voice);
  const hasAdvancedModes = modes.some((mode) => mode !== 'zero_shot');

  $('advancedModePanel').hidden = !hasAdvancedModes;
  $('synthesisMode').innerHTML = modes
    .map((mode) => `<option value="${mode}">${MODE_LABELS[mode]}</option>`)
    .join('');
  syncInstructionField();
}

export async function synthesize() {
  const text = $('ttsText').value.trim();
  if (!text) return alert('请输入要合成的文本');
  const synthesisMode = $('synthesisMode').value || 'zero_shot';
  const instructionText = $('instructionText').value.trim();
  const voice = currentVoice();
  const reference = currentReference();
  const hasAdvancedModes = Boolean(voice && (voice.supports_cross_lingual || voice.supports_instruction_control));
  if (synthesisMode === 'instruction_control' && !instructionText) {
    return alert('请输入说话指令');
  }

  const inferredDefaultTextLang =
    reference?.prompt_lang ||
    voice?.languages?.[0] ||
    $('textLang').value ||
    'zh';
  const textLang =
    hasAdvancedModes && synthesisMode === 'cross_lingual'
      ? $('targetTextLang').value
      : hasAdvancedModes
        ? inferredDefaultTextLang
        : $('textLang').value;

  $('synthBtn').disabled = true;
  $('synthBtn').textContent = '合成中...';
  try {
    const body = {
      voice_id: $('voiceSelect').value,
      reference_id: $('referenceSelect').value || null,
      prefer_uploaded_reference: false,
      text,
      text_lang: textLang,
      format: $('audioFormat').value,
      speed: Number($('speed').value || 1),
      streaming: false,
      synthesis_mode: synthesisMode,
    };
    if (instructionText) {
      body.voice_prompt = instructionText;
      body.extra = { instruct_text: instructionText };
    }
    const res = await fetchWithFallback('/api/tts', {
      method: 'POST',
      headers: headers(true),
      body: JSON.stringify(body),
    });
    if (!res.ok) throw new Error(await res.text());
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    $('audioPlayer').src = url;
    $('audioPlayer').play().catch(() => {});
    $('downloadLink').href = url;
    $('downloadLink').classList.add('show');
  } finally {
    $('synthBtn').disabled = false;
    $('synthBtn').textContent = '合成并播放';
  }
}
