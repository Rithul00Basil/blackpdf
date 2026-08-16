/**
 * Inkpress — Images → PDF Tool
 * POST → get token JSON → navigate to GET /api/download/<token>
 */

const dropZone = document.getElementById('drop-zone');
const imgInput = document.getElementById('img-input');
const generateBtn = document.getElementById('generate-btn');
const filenameIn = document.getElementById('filename-input');
const imageList = document.getElementById('image-list');
const progressWrap = document.getElementById('progress-wrap');
const progressFill = document.getElementById('progress-fill');
const progressText = document.getElementById('progress-text');
const statusText = document.getElementById('status-text');
const imgCount = document.getElementById('img-count');

let files = [];

dropZone.addEventListener('click', () => imgInput.click());
dropZone.addEventListener('dragover', e => { e.preventDefault(); dropZone.classList.add('drag-over'); });
dropZone.addEventListener('dragleave', () => dropZone.classList.remove('drag-over'));
dropZone.addEventListener('drop', e => { e.preventDefault(); dropZone.classList.remove('drag-over'); addFiles(e.dataTransfer.files); });
imgInput.addEventListener('change', e => { addFiles(e.target.files); imgInput.value = ''; });

function addFiles(fileList) {
  for (const f of fileList) {
    if (!f.type.startsWith('image/')) continue;
    files.push({ file: f, url: URL.createObjectURL(f), name: f.name, size: f.size });
  }
  renderList();
}

function renderList() {
  imgCount.textContent = `${files.length} image${files.length !== 1 ? 's' : ''}`;
  generateBtn.disabled = files.length === 0;
  imageList.innerHTML = '';

  files.forEach((item, i) => {
    const el = document.createElement('div');
    el.className = 'image-item';
    el.draggable = true;
    el.dataset.index = i;
    el.innerHTML = `
      <span class="image-index">${i + 1}</span>
      <img class="image-thumb" src="${item.url}" alt="">
      <span class="image-name">${item.name}</span>
      <span class="image-size">${(item.size / 1024).toFixed(0)} KB</span>
      <button class="image-remove" data-idx="${i}">×</button>
    `;
    imageList.appendChild(el);
  });

  imageList.querySelectorAll('.image-remove').forEach(btn => {
    btn.addEventListener('click', e => {
      e.stopPropagation();
      const idx = parseInt(btn.dataset.idx);
      URL.revokeObjectURL(files[idx].url);
      files.splice(idx, 1);
      renderList();
    });
  });

  let dragIdx = null;
  imageList.querySelectorAll('.image-item').forEach(el => {
    el.addEventListener('dragstart', e => { dragIdx = parseInt(el.dataset.index); el.classList.add('dragging'); e.dataTransfer.effectAllowed = 'move'; });
    el.addEventListener('dragend', () => el.classList.remove('dragging'));
    el.addEventListener('dragover', e => { e.preventDefault(); e.dataTransfer.dropEffect = 'move'; });
    el.addEventListener('drop', e => {
      e.preventDefault();
      const dropIdx = parseInt(el.dataset.index);
      if (dragIdx !== null && dragIdx !== dropIdx) {
        const item = files.splice(dragIdx, 1)[0];
        files.splice(dropIdx, 0, item);
        renderList();
      }
      dragIdx = null;
    });
  });

  statusText.textContent = files.length > 0 ? `${files.length} image(s) ready` : 'Ready';
}

generateBtn.addEventListener('click', () => {
  if (files.length === 0) return;
  generateBtn.disabled = true;
  progressWrap.hidden = false;
  progressFill.style.width = '10%';
  progressText.textContent = 'Uploading images...';
  statusText.textContent = 'Processing...';

  const form = new FormData();
  form.append('order', files.map((_, i) => i).join(','));
  form.append('page_size', document.getElementById('page-size').value);
  form.append('orientation', document.getElementById('orientation').value);
  form.append('margin', document.getElementById('margin').value);
  form.append('quality', document.getElementById('quality').value);
  form.append('filename', filenameIn ? filenameIn.value : '');
  files.forEach(item => form.append('images', item.file));

  const xhr = new XMLHttpRequest();
  xhr.open('POST', '/api/img2pdf');

  xhr.upload.onprogress = e => {
    if (e.lengthComputable) {
      const pct = Math.round(e.loaded / e.total * 50) + 10;
      progressFill.style.width = pct + '%';
      progressText.textContent = 'Generating PDF...';
    }
  };

  xhr.onload = () => {
    if (xhr.status !== 200) {
      try {
        const err = JSON.parse(xhr.responseText);
        progressText.textContent = err.error || 'Generation failed';
      } catch { progressText.textContent = 'Generation failed'; }
      statusText.textContent = 'Error';
      generateBtn.disabled = false;
      return;
    }

    progressFill.style.width = '95%';
    progressText.textContent = 'Preparing download...';

    const resp = JSON.parse(xhr.responseText);
    window.location.href = `/api/download/${resp.token}`;

    progressFill.style.width = '100%';
    progressText.textContent = 'Done!';
    statusText.textContent = 'PDF generated';
    generateBtn.disabled = false;
  };

  xhr.onerror = () => {
    progressText.textContent = 'Network error';
    statusText.textContent = 'Error';
    generateBtn.disabled = false;
  };

  xhr.send(form);
});
