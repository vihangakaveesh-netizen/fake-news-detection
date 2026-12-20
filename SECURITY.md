# Security Policy

## Supported Versions

| Version | Supported |
|---|---|
| `main` branch / current Hugging Face Space build | Yes |
| Older commits, tags and forks | No |

This is a portfolio project maintained by one person. Fixes land on `main` only.

## Secret Management

- Configuration comes from environment variables (`HF_MODEL_REPO`, `MODEL_PATH`, `TOKENIZER_PATH`, `PORT`, `FLASK_DEBUG`). There are no API keys in the code.
- If a private Hugging Face model is used, its token is stored as a **Space secret**, never in the repository or the Dockerfile.
- Model weights (`*.pkl`) are not committed to Git; they are mounted locally or loaded from the Hub.
- `FLASK_DEBUG` must stay `false` in any deployed environment.
- Scan for secrets with Gitleaks before pushing. If a token is exposed, revoke it on Hugging Face first, then remove it from history.

## Security Controls in Place

- **SSRF guard on `/predict/url`:** http/https only, no embedded credentials, every resolved IP must be public, the connection is pinned to the validated IP (DNS-rebinding protection), each of up to 3 redirects is re-validated, 5 s timeout and 1 MB body cap.
- Input limits: 10,000 characters per text, 50 items per batch.
- Security headers (`nosniff`, `X-Frame-Options: SAMEORIGIN`); the container runs as a non-root user.

## Reporting a Vulnerability

Please **do not open a public issue**. Report privately by either:

- GitHub: **Security → Report a vulnerability** on this repository (private vulnerability reporting), or
- Email: [vihangapalliyage@gmail.com](mailto:vihangapalliyage@gmail.com) with the subject `SECURITY: fake-news-detection`.

Include the affected endpoint or file, reproduction steps and the impact you observed. SSRF bypasses are in scope and especially welcome. You can expect an acknowledgement within 3 business days and a status update within 14 days (best effort). Please give a reasonable window to fix the issue before public disclosure, and do not run denial-of-service tests against the live Space.
