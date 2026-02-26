const mermaidInput = document.getElementById('mermaid-input');
const preview = document.getElementById('mermaid-preview');
const themeSelect = document.getElementById('theme-select');
const formatSelect = document.getElementById('format-select');
const filenameIn = document.getElementById('filename-input');
const downloadBtn = document.getElementById('download-btn');
const statusText = document.getElementById('status-text');
const charCount = document.getElementById('char-count');

let debounceTimer = null;

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

function setPreviewTheme() {
  preview.classList.toggle('preview-white', themeSelect.value === 'light');
}

function syncFilenameForFormat() {
  const ext = formatSelect.value;
  const current = (filenameIn.value || '').trim();
  filenameIn.placeholder = `mermaid-diagram.${ext}`;
  if (!current) return;
  filenameIn.value = current.replace(/\.(png|svg)$/i, `.${ext}`);
}

async function renderMermaidPreview() {
  const source = mermaidInput.value;
  const trimmed = source.trim();
  charCount.textContent = `${source.length.toLocaleString()} chars`;
  downloadBtn.disabled = trimmed.length === 0;

  if (!trimmed) {
    preview.innerHTML = `
      <div class="empty-state">
        <div class="empty-icon">MERMAID</div>
        <p>PASTE DIAGRAM SOURCE TO PREVIEW</p>
      </div>`;
    statusText.textContent = 'Ready';
    return;
  }

  if (typeof mermaid === 'undefined') {
    statusText.textContent = 'Mermaid library not loaded';
    downloadBtn.disabled = true;
    return;
  }

  const theme = themeSelect.value === 'light' ? 'default' : 'dark';

  try {
    mermaid.initialize({
      startOnLoad: false,
      securityLevel: 'loose',
      theme,
    });

    preview.innerHTML = '<div class="mermaid-stage"><div class="mermaid mermaid-preview-diagram"></div></div>';
    const node = preview.querySelector('.mermaid-preview-diagram');
    node.textContent = source;

    try {
      await mermaid.run({ nodes: [node] });
    } catch {
      await mermaid.run({ querySelector: '.mermaid-preview-diagram' });
    }

    statusText.textContent = 'Preview ready';
  } catch (err) {
    preview.innerHTML = `
      <div class="empty-state">
        <div class="empty-icon">ERROR</div>
        <p>${escapeHtml((err && err.message) || 'Mermaid parse error')}</p>
      </div>`;
    statusText.textContent = 'Render error';
    downloadBtn.disabled = true;
  }
}

async function exportImage() {
  const source = mermaidInput.value.trim();
  if (!source) return;

  downloadBtn.disabled = true;
  const originalText = downloadBtn.textContent;
  downloadBtn.innerHTML = '<span class="spinner"></span>';
  statusText.textContent = 'Rendering image...';

  const form = new FormData();
  form.append('diagram', source);
  form.append('format', formatSelect.value);
  form.append('theme', themeSelect.value);
  form.append('filename', filenameIn.value || '');
  form.append('quality', '8k');

  try {
    const res = await fetch('/api/mermaid2img', {
      method: 'POST',
      body: form,
    });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.error || 'Export failed');
    }

    window.location.href = `/api/download/${data.token}`;
    statusText.textContent = 'Download started';
  } catch (err) {
    statusText.textContent = (err && err.message) || 'Export failed';
  } finally {
    downloadBtn.textContent = originalText;
    downloadBtn.disabled = source.length === 0;
  }
}

mermaidInput.addEventListener('input', () => {
  clearTimeout(debounceTimer);
  debounceTimer = setTimeout(renderMermaidPreview, 250);
});

mermaidInput.addEventListener('keydown', e => {
  if (e.key === 'Tab') {
    e.preventDefault();
    const s = mermaidInput.selectionStart;
    const end = mermaidInput.selectionEnd;
    mermaidInput.value = mermaidInput.value.substring(0, s) + '  ' + mermaidInput.value.substring(end);
    mermaidInput.selectionStart = mermaidInput.selectionEnd = s + 2;
  }
});

themeSelect.addEventListener('change', () => {
  setPreviewTheme();
  renderMermaidPreview();
});

formatSelect.addEventListener('change', syncFilenameForFormat);
downloadBtn.addEventListener('click', exportImage);

setPreviewTheme();
syncFilenameForFormat();

if (!mermaidInput.value.trim()) {
  mermaidInput.value = [
    'flowchart TD',
    'A[Draft] --> B{Review}',
    'B -->|Approved| C[Publish]',
    'B -->|Changes| D[Revise]',
    'D --> B',
  ].join('\n');
}

renderMermaidPreview();
