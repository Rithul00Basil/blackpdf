# Global `inkpress` & `mdpdf` Command Guide (PowerShell)

Use this guide to run Inkpress conversions and launch the studio from any PowerShell terminal.

---

## 1. Commands Available

- `inkpress` — Launches the Web Studio server and automatically opens your browser.
- `inkpress init` — Verifies dependencies and downloads the Playwright Chromium engine.
- `inkpress <file.md>` / `mdpdf <file.md>` — Converts Markdown to Dark/Light PDF.
- `images-to-pdf <folder>` / `imgpdf <folder>` — Combines image folders into a single PDF.

---

## 2. Usage Examples

### Launch Web Server & Browser
```powershell
inkpress
```

### Convert Markdown to PDF
```powershell
# Default Dark Mode
inkpress .\notes.md -o .\notes.pdf

# Academic Light Mode
inkpress .\notes.md -w -o .\notes_light.pdf

# Using custom stylesheet
inkpress .\notes.md -s .\static\pdf.css
```

### Combine Images from a Folder to PDF
```powershell
# Combine all images in ./scans into a PDF
images-to-pdf .\scans -o .\scans.pdf
```

---

## 3. Global Installation Setup

To configure Inkpress globally in an isolated environment on Windows:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\install.ps1
```

This adds launcher commands to your User `PATH` so they can be run from any folder or terminal session.
