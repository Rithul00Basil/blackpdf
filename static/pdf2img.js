/**
 * Inkpress — PDF → Images Tool
 * POST → get token JSON → navigate to GET /api/download/<token>
 */

const dropZone = document.getElementById('drop-zone');
const pdfInput = document.getElementById('pdf-input');
const convertBtn = document.getElementById('convert-btn');
const fmtSelect = document.getElementById('format-select');
const dpiSelect = document.getElementById('dpi-select');
const filenameIn = document.getElementById('filename-input');
const progressWrap = document.getElementById('progress-wrap');
const progressFill = document.getElementById('progress-fill');
const progressText = document.getElementById('progress-text');
const fileInfo = document.getElementById('file-info');
const fileName = document.getElementById('file-name');
const clearBtn = document.getElementById('clear-btn');
const statusText = document.getElementById('status-text');

let selectedFile = null;

dropZone.addEventListener('click', () => pdfInput.click());
dropZone.addEventListener('dragover', e => { e.preventDefault(); dropZone.classList.add('drag-over'); });
dropZone.addEventListener('dragleave', () => dropZone.classList.remove('drag-over'));
dropZone.addEventListener('drop', e => {
             e.preventDefault();
             dropZone.classList.remove('drag-over');
             const f = e.dataTransfer.files[0];
             if (f && f.type === 'application/pdf') setFile(f);
});
pdfInput.addEventListener('change', e => { if (e.target.files[0]) setFile(e.target.files[0]); });

function setFile(f) {
             selectedFile = f;
             fileName.textContent = `${f.name}  ·  ${(f.size / 1024 / 1024).toFixed(2)} MB`;
             fileInfo.hidden = false;
             convertBtn.disabled = false;
             dropZone.style.display = 'none';
             statusText.textContent = 'PDF loaded';
             // Pre-fill filename
             if (filenameIn && !filenameIn.value) {
                          filenameIn.value = f.name.replace(/\.pdf$/i, '') + '-pages.zip';
             }
}

clearBtn.addEventListener('click', () => {
             selectedFile = null;
             fileInfo.hidden = true;
             convertBtn.disabled = true;
             dropZone.style.display = '';
             pdfInput.value = '';
             progressWrap.hidden = true;
             progressFill.style.width = '0%';
             if (filenameIn) filenameIn.value = '';
             statusText.textContent = 'Ready';
});

convertBtn.addEventListener('click', () => {
             if (!selectedFile) return;
             convertBtn.disabled = true;
             progressWrap.hidden = false;
             progressFill.style.width = '15%';
             progressText.textContent = 'Uploading...';
             statusText.textContent = 'Converting...';

             const form = new FormData();
             form.append('file', selectedFile);
             form.append('format', fmtSelect.value);
             form.append('dpi', dpiSelect.value);
             form.append('filename', filenameIn ? filenameIn.value : '');

             const xhr = new XMLHttpRequest();
             xhr.open('POST', '/api/pdf2img');
             // No responseType='blob' — we expect JSON {token: ...}

             xhr.upload.onprogress = e => {
                          if (e.lengthComputable) {
                                       const pct = Math.round(e.loaded / e.total * 50) + 15;
                                       progressFill.style.width = pct + '%';
                                       progressText.textContent = 'Converting pages...';
                          }
             };

             xhr.onload = () => {
                          if (xhr.status !== 200) {
                                       try {
                                                    const err = JSON.parse(xhr.responseText);
                                                    progressText.textContent = err.error || 'Conversion failed';
                                       } catch { progressText.textContent = 'Conversion failed'; }
                                       statusText.textContent = 'Error';
                                       convertBtn.disabled = false;
                                       return;
                          }

                          progressFill.style.width = '85%';
                          progressText.textContent = 'Preparing download...';

                          const resp = JSON.parse(xhr.responseText);
                          const token = resp.token;

                          // Navigate to GET endpoint — browser treats this as a file download
                          window.location.href = `/api/download/${token}`;

                          progressFill.style.width = '100%';
                          progressText.textContent = 'Done!';
                          statusText.textContent = 'Export complete';
                          convertBtn.disabled = false;
             };

             xhr.onerror = () => {
                          progressText.textContent = 'Network error';
                          statusText.textContent = 'Error';
                          convertBtn.disabled = false;
             };

             xhr.send(form);
});
