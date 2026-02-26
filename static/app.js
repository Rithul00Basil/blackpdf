/**
 * BlackPDF — Markdown→PDF Tool
 * Download via hidden form POST → server 303 redirects to GET download
 * Chrome always respects filename from a GET Content-Disposition.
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
let currentMermaidTheme = null;

// ── Theme Toggle ────────────────────────────────────────────────────────────
function applyTheme(theme) {
  currentTheme = theme;
  if (themeInput) themeInput.value = theme;

  const previewBody = document.querySelector('.preview-body');
  if (previewBody) {
    previewBody.classList.toggle('preview-white', theme === 'white');
  }

  if (themeIcon) themeIcon.textContent = theme === 'white' ? '\u2600' : '\u263e';
  if (themeLabel) themeLabel.textContent = theme === 'white' ? 'LIGHT' : 'DARK';
  if (themeToggle) {
    themeToggle.setAttribute('aria-pressed', theme === 'white' ? 'true' : 'false');
    themeToggle.classList.toggle('btn-theme--light', theme === 'white');
  }
}

if (themeToggle) {
  themeToggle.addEventListener('click', () => {
    applyTheme(currentTheme === 'black' ? 'white' : 'black');
    if (mdInput.value.trim().length > 0) {
      updatePreview();
    }
  });
}
// ────────────────────────────────────────────────────────────────────────────

function renderKaTeX() {
  if (typeof renderMathInElement === 'function') {
    renderMathInElement(preview, {
      delimiters: [
        { left: '$$', right: '$$', display: true },
        { left: '$', right: '$', display: false },
        { left: '\\(', right: '\\)', display: false },
        { left: '\\[', right: '\\]', display: true },
      ],
      throwOnError: false,
    });
  }
}

async function downloadMermaidFromPreview(source, index) {
  const baseName = `mermaid-diagram-${index}`;
  const nameInput = window.prompt('Diagram file name (without extension):', baseName);
  if (nameInput === null) return;

  const cleanBase = (nameInput.trim() || baseName).replace(/\.(png|svg)$/i, '');
  const finalName = `${cleanBase}.png`;

  statusText.textContent = 'Rendering Mermaid image (8K)...';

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
    statusText.textContent = 'Diagram download started';
  } catch (err) {
    statusText.textContent = err?.message || 'Diagram export failed';
  }
}

async function renderMermaid() {
  if (typeof mermaid === 'undefined') return;

  const mermaidKeyword = /^(?:flowchart|graph|sequenceDiagram|classDiagram|stateDiagram(?:-v2)?|erDiagram|journey|gantt|pie|mindmap|timeline|gitGraph|quadrantChart|xychart(?:-beta)?|requirementDiagram|C4Context|C4Container|C4Component|C4Dynamic|C4Deployment)\b/i;
  const mermaidHeaderLine = /^\s*mermaid(?:\s+[^\n]*)?\s*\n/i;
  const normalizeMermaidSource = source =>
    (source || '').replace(/\r\n/g, '\n').replace(mermaidHeaderLine, '').trim();
  const sourceBlocks = [];
  const seenNodes = new Set();

  Array.from(preview.querySelectorAll('pre code.language-mermaid')).forEach(code => {
    const pre = code.closest('pre');
    const node = pre || code;
    if (seenNodes.has(node)) return;
    seenNodes.add(node);
    const source = normalizeMermaidSource(code.textContent || '');
    if (!source) return;
    sourceBlocks.push({ source, node });
  });

  Array.from(preview.querySelectorAll('.codehilite')).forEach(wrapper => {
    const code = wrapper.querySelector('pre code');
    if (!code) return;
    const source = normalizeMermaidSource(code.textContent || '');
    if (!mermaidKeyword.test(source.trimStart())) return;
    if (seenNodes.has(wrapper)) return;
    seenNodes.add(wrapper);
    sourceBlocks.push({ source, node: wrapper });
  });

  if (!sourceBlocks.length) return;

  const desiredTheme = currentTheme === 'white' ? 'default' : 'dark';
  if (currentMermaidTheme !== desiredTheme) {
    mermaid.initialize({
      startOnLoad: false,
      securityLevel: 'loose',
      theme: desiredTheme,
    });
    currentMermaidTheme = desiredTheme;
  }

  const nodes = sourceBlocks.map((item, index) => {
    const source = item.source || '';
    const wrapper = document.createElement('div');
    wrapper.className = 'mermaid-preview-card';

    const actions = document.createElement('div');
    actions.className = 'mermaid-preview-actions';

    const actionBtn = document.createElement('button');
    actionBtn.type = 'button';
    actionBtn.className = 'mermaid-download-btn';
    actionBtn.textContent = 'Download Image';
    actionBtn.addEventListener('click', () => {
      downloadMermaidFromPreview(source, index + 1);
    });
    actions.appendChild(actionBtn);

    const host = document.createElement('div');
    host.className = 'mermaid';
    host.setAttribute('data-mermaid-block', String(index));
    host.textContent = source;

    wrapper.appendChild(actions);
    wrapper.appendChild(host);

    item.node.replaceWith(wrapper);
    return host;
  });

  try {
    await mermaid.run({ nodes });
  } catch {
    await mermaid.run({ querySelector: '.mermaid' });
  }
}

async function updatePreview() {
  const text = mdInput.value;
  charCount.textContent = `${text.length.toLocaleString()} chars`;
  downloadBtn.disabled = text.trim().length === 0;

  if (text.trim().length === 0) {
    preview.innerHTML = `
      <div class="empty-state">
        <div class="empty-icon">∅</div>
        <p>Start typing markdown on the left</p>
      </div>`;
    return;
  }

  try {
    const r = await fetch('/preview', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ markdown: text, theme: currentTheme }),
    });
    const d = await r.json();
    preview.innerHTML = d.html;
    renderKaTeX();
    await renderMermaid();
    statusText.textContent = 'Ready';
  } catch {
    statusText.textContent = 'Render error';
  }
}

mdInput.addEventListener('input', () => {
  clearTimeout(debounceTimer);
  debounceTimer = setTimeout(updatePreview, 300);
});

fileInput.addEventListener('change', e => {
  const f = e.target.files[0];
  if (!f) return;
  const r = new FileReader();
  r.onload = ev => {
    mdInput.value = ev.target.result;
    updatePreview();
    statusText.textContent = `Loaded: ${f.name}`;
    // Pre-fill filename from uploaded file
    if (filenameIn && !filenameIn.value) {
      filenameIn.value = f.name.replace(/\.(md|markdown|txt)$/i, '') + '.pdf';
    }
  };
  r.readAsText(f);
});

/**
 * PDF download via hidden <form> POST.
 * Server generates PDF → stores with token → 303 redirects to GET /api/download/<token>.
 * Chrome respects GET Content-Disposition → correct filename.
 */
downloadBtn.addEventListener('click', () => {
  const text = mdInput.value.trim();
  if (!text) return;

  statusText.textContent = 'Generating PDF...';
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

  // Pass custom filename
  const fnField = document.createElement('input');
  fnField.type = 'hidden';
  fnField.name = 'filename';
  fnField.value = filenameIn ? filenameIn.value : '';
  form.appendChild(fnField);

  // Pass current theme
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
    statusText.textContent = 'PDF exported';
  }, 3000);
});

mdInput.addEventListener('keydown', e => {
  if (e.key === 'Tab') {
    e.preventDefault();
    const s = mdInput.selectionStart, end = mdInput.selectionEnd;
    mdInput.value = mdInput.value.substring(0, s) + '  ' + mdInput.value.substring(end);
    mdInput.selectionStart = mdInput.selectionEnd = s + 2;
  }
});
