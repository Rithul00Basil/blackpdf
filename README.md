# BlackPDF 🌑

A premium, local-first conversion suite designed to turn markdown into beautiful **dark-mode or light-mode** PDFs, extract images from PDFs, and combine images back into PDFs.

![BlackPDF](https://img.shields.io/badge/Status-Active-success) ![License](https://img.shields.io/badge/License-MIT-blue)

BlackPDF isn't just a utility—it's an aesthetic experience. Designed with a strict grayscale/accent color palette and a "dark mode everything" philosophy, it now includes a **☾ Dark / ☀ Light toggle** for PDF output, an interactive WebGL landing page, and premium UI elements.

## Features

- **Markdown → PDF**: Converts markdown to styled, print-ready PDFs with a **Dark / Light mode toggle**:
  - **Dark mode**: Edge-to-edge black, white text, Monokai code highlighting
  - **Light mode**: Clean white, serif body text, academic-grade layout with navy accents
  - Tables, checkboxes, blockquotes, and deep syntax highlighting via Pygments
  - Live preview editor (preview updates to match selected theme)
  - $\LaTeX$ Math rendering via KaTeX support (renders both in preview and final PDF)
- **PDF → Images**: Extract every page from a PDF as high-resolution PNG, JPG, or WebP files, and download them individually or as a `.zip` archive.
- **Images → PDF**: Combine multiple images into a high-quality PDF. Features a drag-and-drop sortable interface to reorder images before conversion.
- **Premium Aesthetics**: Built with `Inter`, `Space Grotesk`, and `JetBrains Mono`. Features custom responsive WebGL background animations and custom scrollbars. 

## Requirements

- Python 3.10+
- A Chromium-based browser (for Playwright PDF printing)

## Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/YOUR_USERNAME/blackpdf.git
   cd blackpdf
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Install Playwright browsers:**
   ```bash
   playwright install chromium
   ```

## Usage

### 1. Web Interface (Recommended)
Run the Flask server to launch the entire suite with the WebGL landing page:
```bash
python server.py
```
Then navigate to `http://localhost:5000` in your web browser.

> **Windows PowerShell Tip:** You can add the following to your `$PROFILE` to launch BlackPDF from anywhere:
> ```powershell
> function pdf {
>     if ($args[0] -eq 'server' -and $args[1] -eq 'start') {
>         python path\to\blackpdf\server.py
>     } else {
>         Write-Host 'Usage: pdf server start'
>     }
> }
> ```

### 2. Command Line Interface
You can also run the Markdown→PDF converter directly from the command line without launching the server:
```bash
python blackpdf.py input.md -o output.pdf
```

## Built With

- **Backend:** Python, Flask, PyMuPDF (`fitz`), Pillow
- **Frontend:** Vanilla JavaScript, HTML5, CSS3, Three.js (WebGL)
- **PDF Rendering:** Playwright (Headless Chromium), Python-Markdown, Pygments, KaTeX

## License

This project is open source and available under the [MIT License](LICENSE).
