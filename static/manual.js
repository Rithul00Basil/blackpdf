/**
 * Inkpress in-app manual
 * Copyright (c) 2026 Rithul Basil and Contributors
 * SPDX-License-Identifier: Apache-2.0
 */

const INKPRESS_MANUAL = [
  {
    id: "overview",
    title: "Overview",
    html: `
      <p>Inkpress is a local document studio. Nothing is uploaded. The browser talks to a server on your machine.</p>
      <p>Four tools share the same home screen:</p>
      <ul>
        <li><strong>Markdown → PDF</strong> — write or paste Markdown, preview it, export a dark or light PDF.</li>
        <li><strong>Mermaid</strong> — edit diagrams, export stills, and animate a camera path to video.</li>
        <li><strong>PDF → Images</strong> — rasterize each page of a PDF into a ZIP of images.</li>
        <li><strong>Images → PDF</strong> — drop images, reorder them, bind a PDF.</li>
      </ul>
      <p>The Python package and CLI are still named <code>inkpress</code> so existing scripts keep working. The product name in the UI is Inkpress.</p>
    `,
  },
  {
    id: "markdown",
    title: "Markdown → PDF",
    html: `
      <p>Open <code>/md</code>. Type on the left. The preview updates as you type.</p>
      <ul>
        <li><strong>Upload</strong> — load a <code>.md</code>, <code>.markdown</code>, or <code>.txt</code> file. You can also drop a file onto the editor.</li>
        <li><strong>Dark / Light</strong> — Dark is OLED. Light is an academic paper theme.</li>
        <li><strong>Export</strong> — writes a PDF using the current theme. Set the filename first if you care about the download name.</li>
      </ul>
      <p>Supported Markdown extras:</p>
      <ul>
        <li>GitHub-style tables, fenced code, and smart punctuation.</li>
        <li>Admonitions: <code>[!NOTE]</code>, <code>[!TIP]</code>, <code>[!IMPORTANT]</code>, <code>[!WARNING]</code>, <code>[!CAUTION]</code>.</li>
        <li>Math: inline <code>$E=mc^2$</code> and display <code>$$...$$</code> via KaTeX.</li>
        <li>Mermaid fences in the document render in preview and can be downloaded as images.</li>
        <li>Hindi / Devanagari is shaped if a system font is present. CLI also has a Pandoc + XeLaTeX path.</li>
      </ul>
      <p>Shortcuts: <code>Tab</code> indents. <code>Ctrl+Enter</code> or <code>Ctrl+S</code> exports. <code>Ctrl+O</code> opens a file.</p>
    `,
  },
  {
    id: "mermaid",
    title: "Mermaid studio",
    html: `
      <p>Open <code>/mermaid2img</code>. The left pane is source. The right pane is a pan/zoom canvas.</p>
      <h4>Editor</h4>
      <ul>
        <li>Start typing a flowchart, sequence, ERD, git graph, or mindmap. Errors show as a pill at the bottom of the editor, not as a pink Mermaid crash on the page.</li>
        <li><strong>Format</strong> trims trailing space. <strong>Clear</strong> resets to a tiny stub.</li>
        <li><strong>Examples</strong> (or <code>Ctrl+E</code>) opens built-in diagrams. <strong>Save current</strong> stores your source in this browser under <em>Mine</em>.</li>
      </ul>
      <h4>Canvas</h4>
      <ul>
        <li>Theme and backdrop change the card around the diagram. Padding is 0 / 20 / 40 / 80.</li>
        <li>Scale (1x–16K) and format (PNG, SVG, WebP, PDF, JPG) apply to <strong>Export</strong>.</li>
        <li>Scroll to zoom. Drag to pan. HUD: fit, center, grid, navigator.</li>
        <li>The navigator is a mini-map. Click or drag it to jump the viewport.</li>
        <li><strong>PNG</strong> / <strong>SVG</strong> copy to the clipboard. <strong>Export</strong> downloads. PDF goes through the server.</li>
      </ul>
    `,
  },
  {
    id: "animate",
    title: "Animation studio",
    html: `
      <p>Click <strong>Animate</strong> after a diagram is on the canvas.</p>
      <h4>Motion</h4>
      <ul>
        <li><strong>Background</strong> — presets, or A/B colors with Solid / Gradient. This is the video frame, not the editor backdrop.</li>
        <li><strong>Zoom</strong> — how tight the camera gets while a move is playing.</li>
        <li><strong>Vignette / Halo / Grid</strong> — optional. Halo is off by default.</li>
        <li><strong>Custom path</strong> — draw on the preview. The line is the camera track. The diagram stays centered until you press play. Then the camera follows the stroke. <strong>Draw</strong> starts over. <strong>Clear</strong> deletes it.</li>
        <li>Ken Burns, Node Flow, and the four pans are built-in moves.</li>
      </ul>
      <h4>Pacing</h4>
      <ul>
        <li>Duration 3–60s, speed 0.5x–2.0x, outro hold, and easing (Linear / Cubic / Quint).</li>
      </ul>
      <h4>Canvas tab</h4>
      <ul>
        <li>16:9, 9:16, or 1:1. Scale 720p / 1080p / 4K. Format MP4, WebM, or GIF.</li>
      </ul>
      <h4>Transport</h4>
      <ul>
        <li>Play, step frame, loop, scrub the timeline. Space plays when the studio is open. Arrows step. <code>L</code> loops. <code>G</code> toggles guides. <code>R</code> resets. Esc closes.</li>
        <li><strong>Render Video</strong> records the preview (WebM in-browser) or sends a job to the server for MP4/GIF if FFmpeg is available.</li>
      </ul>
    `,
  },
  {
    id: "pdf-images",
    title: "PDF and images",
    html: `
      <h4>PDF → Images</h4>
      <p>Drop a PDF. Choose PNG, JPG, or WebP and a DPI (150 / 300 / 600). Convert downloads a ZIP named <code>page_001…</code>.</p>
      <h4>Images → PDF</h4>
      <p>Drop one or more images. Drag rows to reorder. Set page size, orientation, margin, and JPEG quality. Generate writes one PDF.</p>
    `,
  },
  {
    id: "cli",
    title: "CLI",
    html: `
      <p>The command is still <code>inkpress</code> (and <code>inkpress</code> if installed from this tree).</p>
      <pre>inkpress                  # open the studio
inkpress init             # check deps, install Chromium
inkpress serve --port 8080
inkpress notes.md -o out.pdf
inkpress notes.md -w      # light theme
inkpress img2pdf ./scans -o book.pdf
inkpress pdf2img doc.pdf</pre>
      <p>Server default: <code>http://localhost:5000</code>.</p>
    `,
  },
  {
    id: "privacy",
    title: "Privacy",
    html: `
      <p>Rendering happens on your computer. Downloads are short-lived tokens in memory. The Chromium renderer blocks <code>file://</code>, localhost, and private networks so a Markdown file cannot read your disk or LAN.</p>
      <p>Examples you save with <strong>Save current</strong> live in this browser’s <code>localStorage</code> only.</p>
    `,
  },
];

function ensureInkpressManual() {
  if (document.getElementById("inkpress-manual")) return;

  const wrap = document.createElement("div");
  wrap.id = "inkpress-manual";
  wrap.className = "ink-manual hidden";
  wrap.setAttribute("aria-hidden", "true");
  wrap.innerHTML = `
    <div class="ink-manual-card" role="dialog" aria-labelledby="ink-manual-title" aria-modal="true">
      <header class="ink-manual-header">
        <h2 id="ink-manual-title">Manual</h2>
        <button type="button" class="ink-manual-close" data-close-manual aria-label="Close">✕</button>
      </header>
      <div class="ink-manual-body">
        <nav class="ink-manual-nav" aria-label="Manual sections"></nav>
        <div class="ink-manual-content" id="ink-manual-content"></div>
      </div>
    </div>
  `;
  document.body.appendChild(wrap);

  const nav = wrap.querySelector(".ink-manual-nav");
  INKPRESS_MANUAL.forEach((section, index) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "ink-manual-link" + (index === 0 ? " active" : "");
    btn.textContent = section.title;
    btn.addEventListener("click", () => showManualSection(section.id));
    nav.appendChild(btn);
  });

  wrap.addEventListener("click", (e) => {
    if (e.target === wrap || e.target.closest("[data-close-manual]")) closeInkpressManual();
  });

  showManualSection(INKPRESS_MANUAL[0].id);
}

function showManualSection(id) {
  const section = INKPRESS_MANUAL.find((item) => item.id === id) || INKPRESS_MANUAL[0];
  const content = document.getElementById("ink-manual-content");
  if (content) {
    content.innerHTML = `<h3>${section.title}</h3>${section.html}`;
  }
  document.querySelectorAll(".ink-manual-link").forEach((btn) => {
    btn.classList.toggle("active", btn.textContent === section.title);
  });
}

function openInkpressManual(sectionId) {
  ensureInkpressManual();
  const wrap = document.getElementById("inkpress-manual");
  wrap.classList.remove("hidden");
  wrap.setAttribute("aria-hidden", "false");
  if (sectionId) showManualSection(sectionId);
}

function closeInkpressManual() {
  const wrap = document.getElementById("inkpress-manual");
  if (!wrap) return;
  wrap.classList.add("hidden");
  wrap.setAttribute("aria-hidden", "true");
}

document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("[data-open-manual]").forEach((btn) => {
    btn.addEventListener("click", () => openInkpressManual(btn.dataset.manualSection || null));
  });
  window.addEventListener("keydown", (e) => {
    if (e.key === "?" && !e.ctrlKey && !e.metaKey && !e.altKey) {
      const tag = (e.target && e.target.tagName) || "";
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      e.preventDefault();
      const wrap = document.getElementById("inkpress-manual");
      if (wrap && !wrap.classList.contains("hidden")) closeInkpressManual();
      else openInkpressManual();
    }
    if (e.key === "Escape") closeInkpressManual();
  });
});
