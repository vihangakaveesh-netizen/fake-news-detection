## Change Request Summary

<!-- One or two sentences: what changes and who is affected. Link the ticket / issue. -->

**Ticket / Issue:** 

## Change Type

- [ ] **CR** (Change Request: planned change to existing behaviour, model or configuration)
- [ ] **Feature** (new capability)
- [ ] **Bugfix** (defect correction)
- [ ] **KTLO** (keep-the-lights-on: dependency bumps, maintenance, docs, CI)

**Risk:** [ ] Low  [ ] Medium  [ ] High

## Root Cause / Motivation

<!-- Bugfix: what failed, why, and how this change prevents it. CR / Feature: the reason. -->

## Impact Assessment

- [ ] API contract (`/predict`, `/predict/url`, `/predict/batch`, `/metrics`)
- [ ] Model tier or weights (`HF_MODEL_REPO`, `bert_model_cpu.pkl`) — `docs/MODEL_CARD.md` updated
- [ ] URL fetching / SSRF guard (`_validate_url`, `_fetch_html`)
- [ ] React SPA (`frontend/`)
- [ ] Hugging Face Space config (YAML frontmatter at the top of `README.md`, `Dockerfile`)

## Automated Validation Checklist

- [ ] **Unit tests:** `python -m unittest discover -s tests -v` passes
- [ ] **Frontend build:** `cd frontend && npm run build` passes
- [ ] **Postman / API validation:** `npx newman run postman/fake-news.postman_collection.json --env-var "baseUrl=http://localhost:7860"` passes, including every SSRF rejection case
- [ ] **Security / secrets:** secret scan clean (Gitleaks); no HF tokens committed; no model weights > 5 MB added to Git
- [ ] **Observability:** `GET /health` returns `200` with the expected `mode`; `GET /metrics` returns benchmarks and p50/p95 telemetry
- [ ] **Container:** `docker compose up --build` starts and the Docker `HEALTHCHECK` reports healthy

## Evidence

<!-- Screenshots, Newman summary, latency numbers, or log excerpts. -->

## Rollback Plan

1. **Hugging Face Space:** `git revert <sha>` and push to the Space remote; the Space rebuilds from the previous code. A factory reboot alone does not roll back code.
2. **Model:** if `HF_MODEL_REPO` changed, restore the previous repo id (or pin a revision) in Space variables.
3. **Verify after rollback:** `/health` reports the expected tier, Newman suite green.

## Post-Deployment Verification

- [ ] Sample presets on the Article Analyzer tab return results on the live Space
- [ ] portfolio-hub status badge shows `UP`
