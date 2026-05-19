import { $ } from './dom.js';
import { fetchWithFallback, headers } from './apiClient.js';
import { setRecordedBlob, setRecorder, state } from './store.js';
import { loadReferences } from './referenceWorkspace.js';

export async function startRecording() {
  setRecordedBlob(null);
  const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  const chunks = [];
  const recorder = new MediaRecorder(stream);

  recorder.ondataavailable = (event) => chunks.push(event.data);
  recorder.onstop = () => {
    setRecordedBlob(new Blob(chunks, { type: recorder.mimeType || 'audio/webm' }));
    $('recordPreview').src = URL.createObjectURL(state.recordedBlob);
    $('uploadRec').disabled = false;
    stream.getTracks().forEach((track) => track.stop());
  };

  setRecorder(recorder);
  recorder.start();
  $('startRec').disabled = true;
  $('stopRec').disabled = false;
  $('uploadStatus').textContent = '录音中...';
}

export function stopRecording() {
  if (state.recorder && state.recorder.state !== 'inactive') state.recorder.stop();
  $('startRec').disabled = false;
  $('stopRec').disabled = true;
  $('uploadStatus').textContent = '录音完成，可上传';
}

export async function uploadRecording() {
  if (!state.recordedBlob) return alert('请先录音');
  const prompt = $('promptText').value.trim();
  if (!prompt) return alert('请填写参考音频对应文本');

  const formData = new FormData();
  formData.append('voice_id', $('voiceSelect').value);
  formData.append('prompt_text', prompt);
  formData.append('prompt_lang', $('recordPromptLang').value || 'zh');
  formData.append('consent', 'true');
  formData.append('audio_file', state.recordedBlob, 'record.webm');

  $('uploadStatus').textContent = '上传中...';
  const res = await fetchWithFallback('/api/ref-audios/upload', {
    method: 'POST',
    headers: headers(),
    body: formData,
  });
  if (!res.ok) throw new Error(await res.text());
  const data = await res.json();
  await loadReferences(data.reference_id, data.reference_id);
  $('uploadStatus').textContent = `上传完成，当前已选中: ${data.reference_id}`;
}
