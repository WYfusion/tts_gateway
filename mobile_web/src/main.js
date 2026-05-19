import { $ } from './dom.js';
import { DEFAULT_API_BASE } from './apiClient.js';
import {
  deleteUploadedReference,
  loadReferences,
  loadVoices,
  rememberPresetSelection,
  renderUploadedReferenceManager,
  saveUploadedReference,
  selectManagedReference,
  updateSelectionSummary,
  updateVoiceUI,
} from './referenceWorkspace.js';
import { startRecording, stopRecording, uploadRecording } from './recorder.js';
import { syncInstructionField, syncSynthesisControls, synthesize } from './synthesizer.js';
import { currentReference, setActivePage, state } from './store.js';

function switchPage(page) {
  setActivePage(page);
  document.querySelectorAll('.page').forEach((node) => {
    const isActive = node.dataset.page === page;
    node.hidden = !isActive;
    node.classList.toggle('is-active', isActive);
  });
  document.querySelectorAll('.tab-button').forEach((node) => {
    const isActive = node.dataset.pageTarget === page;
    node.classList.toggle('is-active', isActive);
  });
  localStorage.setItem('mobileActivePage', page);
}

function syncSettingsPanel(expanded) {
  $('settingsPanel').hidden = !expanded;
  $('toggleSettings').textContent = expanded ? '收起设置' : '连接设置';
  localStorage.setItem('mobileSettingsExpanded', expanded ? '1' : '0');
}

$('saveSettings').onclick = () => {
  localStorage.setItem('apiBase', $('apiBase').value || DEFAULT_API_BASE);
  localStorage.setItem('apiToken', $('apiToken').value || 'change-me-dev-token');
  loadVoices()
    .then(() => syncSynthesisControls())
    .catch((err) => {
      $('status').textContent = '加载失败: ' + err.message;
    });
};

$('voiceSelect').onchange = () => {
  updateVoiceUI()
    .then(() => syncSynthesisControls())
    .catch((err) => alert(err.message));
};
$('synthesisMode').onchange = syncInstructionField;
$('targetTextLang').onchange = syncInstructionField;

$('referenceSelect').onchange = () => {
  const ref = currentReference();
  if (ref?.type !== 'uploaded') rememberPresetSelection(ref.reference_id);
  updateSelectionSummary();
  if (state.uploadedReferences.length) renderUploadedReferenceManager(state.selectedUploadedReferenceId);
};

$('reloadRefs').onclick = () => loadReferences().catch((err) => alert(err.message));
$('startRec').onclick = () => startRecording().catch((err) => alert('无法录音: ' + err.message));
$('stopRec').onclick = stopRecording;
$('uploadRec').onclick = () => uploadRecording().catch((err) => {
  $('uploadStatus').textContent = '上传失败: ' + err.message;
});
$('useUploadedRef').onclick = selectManagedReference;
$('saveUploadedRef').onclick = () => saveUploadedReference().catch((err) => {
  $('uploadStatus').textContent = '保存失败: ' + err.message;
});
$('deleteUploadedRef').onclick = () => deleteUploadedReference().catch((err) => {
  $('uploadStatus').textContent = '删除失败: ' + err.message;
});
$('synthBtn').onclick = () => synthesize().catch((err) => alert('合成失败: ' + err.message));
$('toggleSettings').onclick = () => {
  syncSettingsPanel($('settingsPanel').hidden);
};
document.querySelectorAll('.tab-button').forEach((node) => {
  node.addEventListener('click', () => switchPage(node.dataset.pageTarget));
});

$('apiBase').value = localStorage.getItem('apiBase') || DEFAULT_API_BASE;
$('apiToken').value = localStorage.getItem('apiToken') || 'change-me-dev-token';
syncSettingsPanel(localStorage.getItem('mobileSettingsExpanded') === '1');
switchPage(localStorage.getItem('mobileActivePage') || 'synth');
loadVoices()
  .then(() => syncSynthesisControls())
  .catch((err) => {
    $('status').textContent = '自动加载失败: ' + err.message;
  });
