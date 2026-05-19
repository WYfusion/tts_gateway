import { $, setStatus } from './dom.js';
import { fetchWithFallback, headers, resolvePreviewUrl } from './apiClient.js';
import {
  currentReference,
  currentVoice,
  findUploadedReference,
  setReferences,
  setSelectedUploadedReferenceId,
  setVoices,
  state,
} from './store.js';

export async function loadVoices() {
  setStatus('加载模型中...');
  const res = await fetchWithFallback('/api/voices', { headers: headers() });
  if (!res.ok) throw new Error(await res.text());
  const data = await res.json();
  setVoices(data.voices || []);
  $('voiceSelect').innerHTML = state.voices
    .map((voice) => `<option value="${voice.voice_id}">${voice.name} (${voice.backend})</option>`)
    .join('');
  await updateVoiceUI();
  setStatus(`已加载 ${state.voices.length} 个模型`);
}

export function updateSelectionSummary() {
  const voice = currentVoice();
  const reference = currentReference();
  const voiceLabel = voice ? voice.name : '模型未加载';
  const referenceLabel = reference ? `${reference.name} (${reference.type})` : '参考音频未选择';

  $('currentVoiceBadge').textContent = voiceLabel;
  $('currentReferenceBadge').textContent = referenceLabel;
  $('selectedVoiceSummary').textContent = voiceLabel;
  $('selectedReferenceSummary').textContent = referenceLabel;
  $('workspaceVoiceSummary').textContent = voiceLabel;
  $('workspaceReferenceSummary').textContent = referenceLabel;
  $('referenceNote').textContent = reference
    ? `当前真正参与合成的是 ${reference.name} 对应的 reference_id。`
    : '真正参与合成的是这里当前选中的 reference_id。';
}

export async function updateVoiceUI() {
  const voice = currentVoice();
  if (!voice) return;
  const supportedModes = [
    voice.supports_zero_shot !== false ? '普通克隆' : null,
    voice.supports_cross_lingual ? '跨语种克隆' : null,
    voice.supports_instruction_control ? '指令控制' : null,
  ].filter(Boolean);
  $('voiceMeta').textContent =
    `${voice.description || ''} 语言: ${(voice.languages || []).join(', ')}; ` +
    `用户参考音频: ${voice.supports_user_reference ? '支持' : '不支持'}; ` +
    `合成模式: ${supportedModes.join(' / ')}`;
  await loadReferences();
}

export function rememberPresetSelection(referenceId) {
  const ref = state.presetReferences.find((item) => item.reference_id === referenceId);
  if (ref) state.lastSelectedPresetByVoice[$('voiceSelect').value] = referenceId;
}

export function preferredPresetReferenceId() {
  const voiceId = $('voiceSelect').value;
  const voice = currentVoice();
  return (
    state.lastSelectedPresetByVoice[voiceId] ||
    voice?.default_reference_id ||
    state.presetReferences[0]?.reference_id ||
    ''
  );
}

export function renderReferenceSelect(preferredReferenceId = null) {
  const currentSelected = $('referenceSelect').value;
  $('referenceSelect').innerHTML = state.allReferences
    .map((reference) => `<option value="${reference.reference_id}">${reference.name} (${reference.type})</option>`)
    .join('');

  const validIds = new Set(state.allReferences.map((reference) => reference.reference_id));
  const nextId =
    (preferredReferenceId && validIds.has(preferredReferenceId) && preferredReferenceId) ||
    (currentSelected && validIds.has(currentSelected) && currentSelected) ||
    preferredPresetReferenceId() ||
    state.allReferences[0]?.reference_id ||
    '';

  $('referenceSelect').value = nextId;
  const ref = currentReference();
  if (ref?.type !== 'uploaded') rememberPresetSelection(ref.reference_id);
  updateSelectionSummary();
}

function snippet(text) {
  if (!text) return '暂无参考文本';
  return text.length > 42 ? `${text.slice(0, 42)}...` : text;
}

export function renderUploadedReferenceManager(preferredReferenceId = null) {
  const existingSelected = state.selectedUploadedReferenceId;
  const editor = $('uploadedRefEditor');
  const empty = $('uploadedRefEmpty');
  const list = $('uploadedRefList');
  const divider = $('uploadedRefDivider');

  $('uploadedRefCount').textContent = `${state.uploadedReferences.length} 条`;

  if (!state.uploadedReferences.length) {
    setSelectedUploadedReferenceId(null);
    list.innerHTML = '';
    editor.hidden = true;
    divider.hidden = true;
    empty.classList.add('is-visible');
    empty.textContent = '当前模型下还没有你上传的参考音频。录一段 5 到 10 秒的素材后，它会出现在这里。';
    $('uploadedRefPlayer').removeAttribute('src');
    $('uploadedRefPlayer').load();
    return;
  }

  empty.classList.remove('is-visible');
  editor.hidden = false;
  divider.hidden = false;
  const validIds = new Set(state.uploadedReferences.map((reference) => reference.reference_id));
  const selectedId =
    (preferredReferenceId && validIds.has(preferredReferenceId) && preferredReferenceId) ||
    (existingSelected && validIds.has(existingSelected) && existingSelected) ||
    state.uploadedReferences[0].reference_id;
  setSelectedUploadedReferenceId(selectedId);

  list.innerHTML = state.uploadedReferences
    .map((reference) => {
      const isActive = selectedId === reference.reference_id;
      const isCurrent = $('referenceSelect').value === reference.reference_id;
      const duration = reference.duration_ms ? `${(reference.duration_ms / 1000).toFixed(2)}s` : '上传素材';
      return `
        <button type="button" class="asset-item${isActive ? ' is-active' : ''}" data-reference-id="${reference.reference_id}">
          <div class="asset-copy">
            <div class="asset-title-row">
              <span class="asset-title">${reference.name || '未命名录音'}</span>
              ${isCurrent ? '<span class="badge current">当前用于合成</span>' : ''}
            </div>
            <div class="asset-snippet">${snippet(reference.prompt_text)}</div>
          </div>
          <div class="asset-side">
            <span class="badge uploaded">${duration}</span>
            <span>${reference.reference_id}</span>
          </div>
        </button>
      `;
    })
    .join('');

  list.querySelectorAll('.asset-item').forEach((node) => {
    node.addEventListener('click', () => {
      selectUploadedReference(node.dataset.referenceId);
    });
  });

  syncUploadedReferenceEditor();
}

export function syncUploadedReferenceEditor() {
  const refId = state.selectedUploadedReferenceId;
  const ref = findUploadedReference(refId);
  if (!ref) return;
  $('uploadedRefName').value = ref.name || '';
  $('uploadedRefPromptText').value = ref.prompt_text || '';
  $('uploadedRefPromptLang').value = ref.prompt_lang || 'zh';
  $('uploadedRefMeta').textContent = ref.duration_ms
    ? `时长 ${(ref.duration_ms / 1000).toFixed(2)} 秒${$('referenceSelect').value === ref.reference_id ? '，当前正用于合成。' : '。'}`
    : $('referenceSelect').value === ref.reference_id ? '当前正用于合成。' : '';
  $('uploadedRefPlayer').src = resolvePreviewUrl(ref.preview_url);
}

export function selectUploadedReference(referenceId) {
  setSelectedUploadedReferenceId(referenceId);
  renderUploadedReferenceManager(referenceId);
}

export async function loadReferences(preferredReferenceId = null, preferredManagerReferenceId = null) {
  const voiceId = $('voiceSelect').value;
  if (!voiceId) return;
  const res = await fetchWithFallback(`/api/references?voice_id=${encodeURIComponent(voiceId)}`, {
    headers: headers(),
  });
  if (!res.ok) throw new Error(await res.text());
  const data = await res.json();
  setReferences(data.references || []);
  renderReferenceSelect(preferredReferenceId);
  renderUploadedReferenceManager(preferredManagerReferenceId);
}

export async function saveUploadedReference() {
  const referenceId = state.selectedUploadedReferenceId;
  if (!referenceId) return;
  const body = {
    name: $('uploadedRefName').value.trim(),
    prompt_text: $('uploadedRefPromptText').value.trim(),
    prompt_lang: $('uploadedRefPromptLang').value,
  };
  if (!body.name) return alert('请填写录音名称');
  if (!body.prompt_text) return alert('请填写参考文本');
  $('uploadStatus').textContent = '保存中...';
  const res = await fetchWithFallback(`/api/ref-audios/${referenceId}`, {
    method: 'PATCH',
    headers: headers(true),
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(await res.text());
  await loadReferences($('referenceSelect').value, referenceId);
  $('uploadStatus').textContent = `已保存: ${body.name}`;
}

export function fallbackPresetAfterDeletion() {
  const preferredId = preferredPresetReferenceId();
  if (state.presetReferences.some((reference) => reference.reference_id === preferredId)) return preferredId;
  return state.presetReferences[0]?.reference_id || '';
}

export async function deleteUploadedReference() {
  const referenceId = state.selectedUploadedReferenceId;
  if (!referenceId) return;
  if (!confirm('确认删除这条上传的参考音频吗？')) return;

  const deletingCurrentSelection = $('referenceSelect').value === referenceId;
  const fallbackReferenceId = deletingCurrentSelection ? fallbackPresetAfterDeletion() : $('referenceSelect').value;

  $('uploadStatus').textContent = '删除中...';
  const res = await fetchWithFallback(`/api/ref-audios/${referenceId}`, {
    method: 'DELETE',
    headers: headers(),
  });
  if (!res.ok) throw new Error(await res.text());

  const remainingUploaded = state.uploadedReferences.filter((reference) => reference.reference_id !== referenceId);
  const nextManagerRefId = remainingUploaded[0]?.reference_id || null;
  await loadReferences(fallbackReferenceId, nextManagerRefId);
  $('uploadStatus').textContent = `已删除: ${referenceId}`;
}

export function selectManagedReference() {
  const refId = state.selectedUploadedReferenceId;
  if (refId) {
    $('referenceSelect').value = refId;
    updateSelectionSummary();
    renderUploadedReferenceManager(refId);
  }
}
