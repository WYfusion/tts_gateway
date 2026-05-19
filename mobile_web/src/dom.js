export const $ = (id) => document.getElementById(id);

export function setStatus(message) {
  $('status').textContent = message;
}

