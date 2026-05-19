import { $ } from './dom.js';

export const DEFAULT_API_BASE = 'http://127.0.0.1:8001';

export function apiBase() {
  return ($('apiBase').value || localStorage.getItem('apiBase') || DEFAULT_API_BASE).replace(/\/$/, '');
}

export function apiToken() {
  return $('apiToken').value || localStorage.getItem('apiToken') || 'change-me-dev-token';
}

export function apiUrl(path) {
  return `${apiBase()}${path.startsWith('/') ? path : `/${path}`}`;
}

export function headers(json = false) {
  const value = { Authorization: `Bearer ${apiToken()}` };
  if (json) value['Content-Type'] = 'application/json';
  return value;
}

export function resolvePreviewUrl(url) {
  return url ? (url.startsWith('http') ? url : apiUrl(url)) : '';
}

export async function fetchWithFallback(path, options = {}) {
  try {
    return await fetch(apiUrl(path), options);
  } catch (error) {
    if (apiBase() !== DEFAULT_API_BASE) {
      $('apiBase').value = DEFAULT_API_BASE;
      localStorage.setItem('apiBase', DEFAULT_API_BASE);
      return fetch(apiUrl(path), options);
    }
    throw error;
  }
}

