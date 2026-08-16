# Inkpress

Local document studio for Markdown, Mermaid, PDF, and video. Runs on your machine. Nothing is uploaded.

**INK**`PRESS`

---

## What it does

| Tool | URL | Purpose |
| --- | --- | --- |
| Home | `/` | Launch pad |
| Markdown → PDF | `/md` | Live preview, dark or light PDF |
| Mermaid | `/mermaid2img` | Diagram editor, still export, camera animation |
| PDF → Images | `/pdf2img` | Rasterize pages to a ZIP |
| Images → PDF | `/img2pdf` | Combine and order images into one PDF |

In the UI, press **?** or **Manual** for the same guide.

---

## Run the studio

```bash
inkpress
# or
python -m inkpress
```

Opens `http://localhost:5000`.

```bash
inkpress init                 # check deps, install Chromium
inkpress serve --port 8080    # server only
```

---

## CLI

```bash
# Markdown → PDF (dark)
inkpress notes.md -o notes.pdf

# Light / academic
inkpress notes.md -w -o notes-light.pdf

# Hindi / Devanagari via Pandoc + XeLaTeX
inkpress notes.md --renderer pandoc

# Images → PDF
inkpress img2pdf ./scans -o book.pdf

# PDF → images
inkpress pdf2img doc.pdf
```

Aliases: `mdpdf` (same as `inkpress` for Markdown), `imgpdf` / `images-to-pdf` for folders.

---

## Install

**From this tree**

```bash
git clone https://github.com/rithulbm/inkpress.git
cd inkpress
pip install -e ".[full]"
playwright install chromium
inkpress
```

**pipx**

```bash
pipx install "inkpress[full]"
playwright install chromium
```

**npm / npx**

```bash
npx inkpress
npm install -g inkpress
```

**Windows installer**

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\install.ps1
```

**Linux / macOS**

```bash
chmod +x scripts/install.sh
./scripts/install.sh
```

**Docker**

```bash
docker compose up -d
```

Then open `http://localhost:5000`.

---

## Mermaid studio

- Left: source. Right: pan/zoom canvas.
- Theme, backdrop, padding, scale (1x–16K), format (PNG, SVG, WebP, JPG, PDF).
- **Examples** (`Ctrl+E`) — built-in diagrams. **Save current** keeps yours in this browser.
- Syntax errors stay in the editor pill. They do not dump a pink SVG on the page.
- Navigator: click or drag to pan.
- **PNG** / **SVG** copy. **Export** downloads. PDF is rendered on the server.

### Animate

Open **Animate** after a diagram is visible.

- **Background** — presets, or A/B colors as solid or gradient. This is the video frame.
- **Zoom** — how tight the camera is *while playing*.
- **Vignette / Halo / Grid** — optional. Off until you turn them on.
- **Custom path** — draw on the preview. The stroke is the camera track. The diagram stays centered until you play. Then the camera follows the line. Draw / Clear to redo.
- Ken Burns, Node Flow, and the four pans are built-in moves.
- **Pacing** — duration 3–60s, speed, outro hold, easing.
- **Canvas** — 16:9, 9:16, 1:1; 720p / 1080p / 4K; MP4, WebM, GIF.
- Transport: play, frame step, loop, scrub. Space, arrows, `L`, `G`, `R`, Esc.
- **Render Video** records the preview (WebM in the browser) or uses the server (Playwright + FFmpeg) for MP4/GIF.

---

## Markdown → PDF

- Type or drop a `.md` file. Preview updates live.
- Dark (OLED) or Light (serif paper).
- Tables, fenced code, GitHub admonitions, KaTeX (`$…$` / `$$…$$`), Mermaid fences.
- Devanagari if a system font exists (`Nirmala UI`, `Mangal`, `Noto Sans Devanagari`).
- Shortcuts: `Tab`, `Ctrl+Enter` / `Ctrl+S` export, `Ctrl+O` open.

---

## PDF and images

**PDF → Images** — drop a PDF, pick PNG/JPG/WebP and DPI (150/300/600). Download is a ZIP (`page_001…`).

**Images → PDF** — drop images, drag to reorder, set size / orientation / margin / quality, generate.

---

## Tests

```bash
pip install -e ".[dev]"
pytest tests/ -v
ruff check .
```

---

## Privacy

All work stays on the host. Download tokens live in memory for a few minutes. The Chromium renderer blocks `file://`, loopback, and private networks.

Saved Mermaid examples are `localStorage` in your browser only.

---

## License

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

Author: Rithul Basil and Inkpress Contributors.

[Security](SECURITY.md) · [Contributing](CONTRIBUTING.md) · [Code of Conduct](CODE_OF_CONDUCT.md)
