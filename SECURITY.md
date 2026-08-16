# Security Policy

## Supported Versions

We actively support and provide security patches for the latest version of Inkpress on the `main` branch.

| Version | Supported          |
| ------- | ------------------ |
| >= 2.0  | :white_check_mark: |
| < 2.0   | :x:                |

---

## Reporting a Vulnerability

We take the security of Inkpress seriously. If you discover a security vulnerability, please follow responsible disclosure practices:

1. **Do not create a public GitHub issue** for undisclosed security vulnerabilities.
2. Open a private security advisory on GitHub or contact the maintainers directly.
3. Include as much detail as possible:
   - Type of vulnerability (e.g., SSRF, Local File Inclusion, DoS, XSS in preview).
   - Step-by-step instructions to reproduce the issue.
   - Proof of Concept (PoC) payload or markdown file.
   - Potential impact and recommended mitigation.

---

## Security Architecture in Inkpress

1. **Sandboxed Headless Chromium Rendering**:
   - Playwright route interception blocks `file://` schemes, loopback addresses (`127.0.0.1`, `localhost`), cloud metadata services (`169.254.169.254`), and private RFC 1918 subnets.
2. **Path Traversal Protection**:
   - Filenames in download endpoints and temporary export files are sanitized to remove dangerous path traversal sequences (`../`, `..\\`).
3. **Resource Exhaustion & Bomb Mitigation**:
   - Server-side file uploads are capped, DPI settings in PDF-to-image extraction are clamped (72–600 DPI), and memory caches use automatic TTL expiration.
