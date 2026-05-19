import { $ } from './dom.js';

export const state = {
  voices: [],
  allReferences: [],
  presetReferences: [],
  uploadedReferences: [],
  activePage: 'synth',
  selectedUploadedReferenceId: null,
  recordedBlob: null,
  recorder: null,
  lastSelectedPresetByVoice: {},
};

export function setVoices(voices) {
  state.voices = voices;
}

export function setReferences(references) {
  state.allReferences = references;
  state.uploadedReferences = references.filter((item) => item.type === 'uploaded');
  state.presetReferences = references.filter((item) => item.type !== 'uploaded');
}

export function setActivePage(page) {
  state.activePage = page;
}

export function setSelectedUploadedReferenceId(referenceId) {
  state.selectedUploadedReferenceId = referenceId;
}

export function setRecordedBlob(blob) {
  state.recordedBlob = blob;
}

export function setRecorder(recorder) {
  state.recorder = recorder;
}

export function currentVoice() {
  return state.voices.find((voice) => voice.voice_id === $('voiceSelect').value);
}

export function currentReference() {
  return state.allReferences.find((reference) => reference.reference_id === $('referenceSelect').value);
}

export function findUploadedReference(referenceId) {
  return state.uploadedReferences.find((reference) => reference.reference_id === referenceId);
}
