/**
 * Copyright (c) 2026 Rithul Basil and Inkpress Contributors
 * SPDX-License-Identifier: Apache-2.0
 *
 * Inkpress — Markdown→PDF Tool Live Preview & Client Controller.
 */

const mdInput = document.getElementById('md-input');
const preview = document.getElementById('preview-content');
const downloadBtn = document.getElementById('download-btn');
const fileInput = document.getElementById('file-input');
const filenameIn = document.getElementById('filename-input');
const statusText = document.getElementById('status-text');
const charCount = document.getElementById('char-count');
const themeToggle = document.getElementById('theme-toggle');
const themeInput = document.getElementById('theme-input');
const themeIcon = themeToggle ? themeToggle.querySelector('.theme-icon') : null;
const themeLabel = themeToggle ? themeToggle.querySelector('.theme-label') : null;

let currentTheme = 'black'; // 'black' | 'white'
let debounceTimer = null;
let activeAbortController = null;

// ── Theme Toggle ────────────────────────────────────────────────────────────
function applyTheme(theme) {
  currentTheme = theme;
  if (themeInput) themeInput.value = theme;

  const previewBody = document.querySelector('.preview-body');
  if (previewBody) {
    previewBody.classList.toggle('preview-white', theme === 'white');
  }

  if (themeIcon) themeIcon.textContent = theme === 'white' ? '\u2600' : '\u263e';
  if (themeLabel) themeLabel.textContent = theme === 'white' ? 'Light' : 'Dark';
  if (themeToggle) {
    themeToggle.setAttribute('aria-pressed', theme === 'white' ? 'true' : 'false');
    themeToggle.classList.toggle('btn-theme--light', theme === 'white');
  }
}

if (themeToggle) {
  themeToggle.addEventListener('click', () => {
    applyTheme(currentTheme === 'black' ? 'white' : 'black');
    if (mdInput && mdInput.value.trim().length > 0) {
      updatePreview();
    }
  });
}

function renderKaTeX() {
  if (typeof renderMathInElement === 'function' && preview) {
    try {
      renderMathInElement(preview, {
        delimiters: [
          { left: '$$', right: '$$', display: true },
          { left: '$', right: '$', display: false },
          { left: '\\(', right: '\\)', display: false },
          { left: '\\[', right: '\\]', display: true },
        ],
        throwOnError: false,
      });
    } catch (err) {
      console.warn('KaTeX render warning:', err);
    }
  }
}

async function downloadMermaidFromPreview(source, index) {
  const baseName = `mermaid-diagram-${index}`;
  const nameInput = window.prompt('Diagram file name (without extension):', baseName);
  if (nameInput === null) return;

  const cleanBase = (nameInput.trim() || baseName).replace(/\.(png|svg)$/i, '');
  const finalName = `${cleanBase}.png`;

  if (statusText) statusText.textContent = 'Rendering Mermaid image (8K)...';

  const form = new FormData();
  form.append('diagram', source);
  form.append('format', 'png');
  form.append('theme', currentTheme === 'white' ? 'light' : 'dark');
  form.append('filename', finalName);
  form.append('quality', '8k');

  try {
    const res = await fetch('/api/mermaid2img', {
      method: 'POST',
      body: form,
    });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.error || 'Diagram export failed');
    }

    window.location.href = `/api/download/${data.token}`;
    if (statusText) statusText.textContent = 'Diagram download started';
  } catch (err) {
    if (statusText) statusText.textContent = err?.message || 'Diagram export failed';
  }
}

async function renderMermaid() {
  if (typeof mermaid === 'undefined' || !preview) return;

  const mermaidTheme = currentTheme === 'white' ? 'default' : 'dark';
  mermaid.initialize({
    startOnLoad: false,
    securityLevel: 'strict',
    suppressErrorRendering: true,
    theme: mermaidTheme,
  });

  const MERMAID_KEYWORDS = /^(?:flowchart|graph|sequenceDiagram|classDiagram|stateDiagram(?:-v2)?|erDiagram|journey|gantt|pie|mindmap|timeline|gitGraph|quadrantChart|xychart(?:-beta)?|requirementDiagram|C4Context|C4Container|C4Component|C4Dynamic|C4Deployment)\b/i;
  const sourceBlocks = [];
  const seenNodes = new Set();

  preview.querySelectorAll('pre code.language-mermaid').forEach((code) => {
    const pre = code.closest('pre') || code;
    if (seenNodes.has(pre)) return;
    seenNodes.add(pre);
    const source = (code.textContent || '').trim();
    if (source) sourceBlocks.push({ source, node: pre });
  });

  preview.querySelectorAll('.codehilite').forEach((wrapper) => {
    const code = wrapper.querySelector('pre code');
    if (!code) return;
    const source = (code.textContent || '').trim();
    if (!MERMAID_KEYWORDS.test(source)) return;
    if (seenNodes.has(wrapper)) return;
    seenNodes.add(wrapper);
    sourceBlocks.push({ source, node: wrapper });
  });

  if (!sourceBlocks.length) return;

  const nodes = sourceBlocks.map((item, index) => {
    const wrapper = document.createElement('div');
    wrapper.className = 'mermaid-preview-card';

    const actions = document.createElement('div');
    actions.className = 'mermaid-preview-actions';

    const actionBtn = document.createElement('button');
    actionBtn.type = 'button';
    actionBtn.className = 'mermaid-download-btn';
    actionBtn.textContent = 'Download Image';
    actionBtn.addEventListener('click', () => {
      downloadMermaidFromPreview(item.source, index + 1);
    });
    actions.appendChild(actionBtn);

    const host = document.createElement('div');
    host.className = 'mermaid';
    host.setAttribute('data-mermaid-block', String(index));
    host.textContent = item.source;

    wrapper.appendChild(actions);
    wrapper.appendChild(host);

    item.node.replaceWith(wrapper);
    return host;
  });

  try {
    await mermaid.run({ nodes });
  } catch {
    try {
      await mermaid.run({ querySelector: '.mermaid' });
    } catch (e) {
      console.warn('Mermaid fallback error:', e);
    }
  }
}

async function updatePreview() {
  if (!mdInput || !preview) return;

  const text = mdInput.value;
  if (charCount) charCount.textContent = `${text.length.toLocaleString()} chars`;
  if (downloadBtn) downloadBtn.disabled = text.trim().length === 0;

  if (text.trim().length === 0) {
    preview.innerHTML = `
      <div class="empty-state">
        <div class="empty-icon">∅</div>
        <p>Start typing markdown on the left</p>
      </div>`;
    return;
  }

  // Cancel any in-flight preview request
  if (activeAbortController) {
    activeAbortController.abort();
  }
  activeAbortController = new AbortController();

  try {
    if (statusText) statusText.textContent = 'Rendering...';
    const r = await fetch('/preview', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ markdown: text, theme: currentTheme }),
      signal: activeAbortController.signal,
    });
    const d = await r.json();
    preview.innerHTML = d.html;
    renderKaTeX();
    await renderMermaid();
    if (statusText) statusText.textContent = 'Ready';
  } catch (err) {
    if (err.name !== 'AbortError') {
      if (statusText) statusText.textContent = 'Render error';
    }
  }
}

if (mdInput) {
  mdInput.addEventListener('input', () => {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(updatePreview, 250);
  });

  // Tab key indentation
  mdInput.addEventListener('keydown', e => {
    if (e.key === 'Tab') {
      e.preventDefault();
      const s = mdInput.selectionStart, end = mdInput.selectionEnd;
      mdInput.value = mdInput.value.substring(0, s) + '  ' + mdInput.value.substring(end);
      mdInput.selectionStart = mdInput.selectionEnd = s + 2;
    } else if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
      e.preventDefault();
      if (downloadBtn && !downloadBtn.disabled) {
        downloadBtn.click();
      }
    } else if ((e.ctrlKey || e.metaKey) && e.key === 's') {
      e.preventDefault();
      if (downloadBtn && !downloadBtn.disabled) {
        downloadBtn.click();
      }
    } else if ((e.ctrlKey || e.metaKey) && e.key === 'o') {
      e.preventDefault();
      if (fileInput) fileInput.click();
    }
  });

  // Drag and Drop files onto editor
  ['dragover', 'dragenter'].forEach(evt => {
    mdInput.addEventListener(evt, e => {
      e.preventDefault();
      e.stopPropagation();
      mdInput.classList.add('dragover');
    });
  });

  ['dragleave', 'drop'].forEach(evt => {
    mdInput.addEventListener(evt, e => {
      e.preventDefault();
      e.stopPropagation();
      mdInput.classList.remove('dragover');
    });
  });

  mdInput.addEventListener('drop', e => {
    const files = e.dataTransfer.files;
    if (files && files.length > 0) {
      const f = files[0];
      const r = new FileReader();
      r.onload = ev => {
        mdInput.value = ev.target.result;
        updatePreview();
        if (statusText) statusText.textContent = `Loaded: ${f.name}`;
        if (filenameIn && !filenameIn.value) {
          filenameIn.value = f.name.replace(/\.(md|markdown|txt)$/i, '') + '.pdf';
        }
      };
      r.readAsText(f);
    }
  });
}

if (fileInput) {
  fileInput.addEventListener('change', e => {
    const f = e.target.files[0];
    if (!f) return;
    const r = new FileReader();
    r.onload = ev => {
      mdInput.value = ev.target.result;
      updatePreview();
      if (statusText) statusText.textContent = `Loaded: ${f.name}`;
      if (filenameIn && !filenameIn.value) {
        filenameIn.value = f.name.replace(/\.(md|markdown|txt)$/i, '') + '.pdf';
      }
    };
    r.readAsText(f);
  });
}

if (downloadBtn) {
  downloadBtn.addEventListener('click', () => {
    const text = mdInput.value.trim();
    if (!text) return;

    if (statusText) statusText.textContent = 'Generating PDF...';
    downloadBtn.disabled = true;
    const orig = downloadBtn.textContent;
    downloadBtn.innerHTML = '<span class="spinner"></span>';

    const form = document.createElement('form');
    form.method = 'POST';
    form.action = '/download';
    form.style.display = 'none';

    const mdField = document.createElement('input');
    mdField.type = 'hidden';
    mdField.name = 'markdown';
    mdField.value = text;
    form.appendChild(mdField);

    const fnField = document.createElement('input');
    fnField.type = 'hidden';
    fnField.name = 'filename';
    fnField.value = filenameIn ? filenameIn.value : '';
    form.appendChild(fnField);

    const themeField = document.createElement('input');
    themeField.type = 'hidden';
    themeField.name = 'theme';
    themeField.value = currentTheme;
    form.appendChild(themeField);

    document.body.appendChild(form);
    form.submit();
    document.body.removeChild(form);

    setTimeout(() => {
      downloadBtn.textContent = orig;
      downloadBtn.disabled = false;
      if (statusText) statusText.textContent = 'PDF export requested';
    }, 2500);
  });
}

// Initial trigger if content already populated
if (mdInput && mdInput.value.trim().length > 0) {
  updatePreview();
}
