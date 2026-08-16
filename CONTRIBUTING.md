# Contributing to Inkpress 🌑

Thank you for your interest in contributing to **Inkpress**! We are committed to building an aesthetic, fast, and reliable Markdown-to-PDF and document conversion suite.

All contributions—code, bug reports, documentation, and design ideas—are warmly welcome.

---

## Code of Conduct

By participating in this project, you agree to abide by our [Code of Conduct](CODE_OF_CONDUCT.md). Please report unacceptable behavior following the guidelines therein.

---

## How to Contribute

### 1. Reporting Bugs
- Search existing [Issues](https://github.com/rithulbm/inkpress/issues) to verify if the bug has already been reported.
- If not, create a new issue using our [Bug Report Template](.github/ISSUE_TEMPLATE/bug_report.md).
- Include detailed steps to reproduce, sample Markdown snippet, screenshots, OS version, and Python version.

### 2. Suggesting Enhancements
- Open a feature request via our [Feature Request Template](.github/ISSUE_TEMPLATE/feature_request.md).
- Describe the use case, why this feature adds value to Inkpress, and any proposed syntax or UI behavior.

### 3. Submitting Code Changes (Pull Requests)

#### Development Workflow:
1. **Fork the repository** on GitHub.
2. **Clone your fork locally**:
   ```bash
   git clone https://github.com/YOUR_USERNAME/inkpress.git
   cd inkpress
   ```
3. **Create a feature branch**:
   ```bash
   git checkout -b feat/your-feature-name
   # or
   git checkout -b fix/issue-description
   ```
4. **Set up your environment**:
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # Linux/macOS:
   source .venv/bin/activate

   pip install -e ".[dev,full]"
   playwright install chromium
   ```
5. **Implement your changes**:
   - Write clean, readable code following PEP 8.
   - Run tests (`pytest`) and linters (`ruff check .`, `mypy src/`).
   - Test both CLI conversions (`inkpress`, `images_to_pdf.py`) and the Web UI (`inkpress-server`).
   - Test dark theme and light theme PDF outputs.
6. **Commit with clear messages** following [Conventional Commits](https://www.conventionalcommits.org/):
   - `feat: add export to docx backend`
   - `fix: prevent math overflow in dark theme`
   - `docs: update installation instructions for Linux`
7. **Push to your fork and submit a Pull Request**:
   - Fill in the [Pull Request Template](.github/PULL_REQUEST_TEMPLATE.md).
   - Link any related issue (e.g., `Closes #12`).

---

## Contributor License Agreement & Developer Certificate of Origin

Inkpress is licensed under the [Apache License, Version 2.0](LICENSE). 

By contributing to Inkpress, you certify that:
1. Your contribution was created in whole or in part by you, and you have the right to submit it under the Apache-2.0 license; **or**
2. You are providing it based on an appropriate open source license compatible with Apache-2.0; **and**
3. You agree that your contributions are made subject to the terms of the Apache License, Version 2.0.
