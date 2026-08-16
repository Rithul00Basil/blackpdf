# Inkpress Engineering Specification 🌑

Welcome to the **Inkpress** documentation demonstration. This document showcases modern Markdown features compiled into high-fidelity Dark-Mode PDF output.

---

## 1. System Architecture

```mermaid
flowchart TD
    MD[Markdown Input] --> P[Stateless Parser]
    P --> KT[KaTeX Math Engine]
    P --> MMD[Mermaid Vector Compiler]
    P --> PYG[Pygments Syntax Engine]
    KT --> CHR[Playwright Chromium]
    MMD --> CHR
    PYG --> CHR
    CHR --> PDF[Publication-Grade Dark PDF]
```

---

## 2. Mathematical Equations ($\LaTeX$)

Energy-momentum relation:
$$E^2 = (m_0 c^2)^2 + (pc)^2$$

Gaussian distribution:
$$f(x) = \frac{1}{\sigma \sqrt{2\pi}} e^{-\frac{1}{2}\left(\frac{x-\mu}{\sigma}\right)^2}$$

---

## 3. GitHub Callouts & Admonitions

> [!NOTE]
> Inkpress renders running headers, page numbers, and custom margin boxes using CSS Paged Media.

> [!WARNING]
> Ensure all local assets are accessible before triggering high-DPI rasterization.

> [!TIP]
> Use `inkpress` in your terminal to instantly launch the interactive Web Studio!

---

## 4. Python Implementation Snippet

```python
from inkpress.converter import convert_markdown_to_pdf
from pathlib import Path

def generate_report():
    input_file = Path("report.md")
    output_pdf = Path("report.pdf")
    
    file_size = convert_markdown_to_pdf(
        input_path=input_file,
        output_path=output_pdf,
        theme="black",
    )
    print(f"Generated {output_pdf.name}: {file_size / 1024:.1f} KB")
```

---

## 5. Structured Data Table

| Feature | Inkpress 2.0 | Traditional Converters |
| :--- | :--- | :--- |
| **OLED Dark Mode** | Native (`#000000`) | Filter Inversion Artifacts |
| **Mermaid Support** | Native Vector SVG (8K) | Rasterized Blur |
| **CLI & Web Studio** | Unified (`npx` + `pipx`) | Fragmented |
| **Concurrency** | 100% Stateless & Thread-Safe | Global State Race Conditions |
| **License** | Apache-2.0 Open Source | Proprietary / Mixed |
