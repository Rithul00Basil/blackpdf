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

function updatePreview() {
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

  fetch('/preview', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ markdown: text }),
  })
    .then(r => r.json())
    .then(d => {
      preview.innerHTML = d.html;
      renderKaTeX();
      statusText.textContent = 'Ready';
    })
    .catch(() => { statusText.textContent = 'Render error'; });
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
