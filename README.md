# Deployment Debug Toolkit

**By [Emmanuel Ariyo Oluwagbemiga](https://www.linkedin.com/in/emmanuel-ariyo-oluwagbemiga/) — AI Agent Evaluation & Agentic Workflow Engineer**

> **Practice / demonstration toolkit** based on deployment-fixing work across Replit, Vercel, Firebase and Netlify. Sample configs are fictional; no client projects, credentials or results are included or claimed.

AI-generated and full-stack apps usually break in production for a short list of boring reasons. This toolkit is a checklist plus a small CLI that catches the most common ones **before** you deploy — or in the first five minutes after a deploy fails.

## The checklist

1. **Env vars present** — every variable referenced in code / `.env.example` exists in the platform's environment settings. Missing `DATABASE_URL` / API keys are the #1 "works locally, crashes deployed" cause. Never commit a real `.env`.
2. **Port binding** — bind the platform-provided `PORT` (`process.env.PORT` / `os.environ["PORT"]`) on `0.0.0.0`, never a hardcoded `3000/8000`. Hardcoded ports pass locally and fail health checks deployed.
3. **Build output / entry point** — `dist`/`build`/`.next`/`index.html` or a start file (`main.py`, `server.js`, `package.json`) actually exists where the platform expects it; check the platform's build command and output directory match your framework.
4. **CORS** — APIs called from a browser need explicit allowed origins. Wildcard `*` **with credentials** is both insecure and rejected by browsers; missing CORS entirely fails frontend calls with opaque console errors.
5. **Auth redirect URLs** — add the deployed domain to Supabase/Firebase/Google auth allowlists; localhost-only redirects break login only in production. *(Manual check — not in CLI.)*
6. **Payment webhooks** — Stripe webhook endpoint must point at the deployed URL with the production signing secret, not the test one. *(Manual check.)*
7. **Logs first** — read the platform's runtime logs before changing code; the first stack trace usually names the missing var or port directly. *(Manual check.)*

## CLI

No dependencies — Python 3 standard library only. Secret values are never printed, only variable names.

```bash
# Broken sample: missing env vars, hardcoded port, wildcard CORS
python3 deploy_doctor.py sample_configs/broken

# Good sample (supply env vars as the platform would)
DATABASE_URL=example OPENAI_API_KEY=example python3 deploy_doctor.py sample_configs/good

python3 deploy_doctor.py path/to/your/project --json
python3 -m unittest test_deploy_doctor -v
```

Exit code `0` = all checks pass, `1` = failures found, so it can gate a deploy script or CI step.

## Repository contents

| File | What it is |
|---|---|
| [`deploy_doctor.py`](deploy_doctor.py) | CLI: env vars, port binding, build output, CORS checks |
| [`sample_configs/good/`](sample_configs/good/) | Fictional FastAPI app done right: env PORT, explicit CORS origins |
| [`sample_configs/broken/`](sample_configs/broken/) | Same app with the classic three failures, for demonstration |
| [`test_deploy_doctor.py`](test_deploy_doctor.py) | Tests, including "secret values are never printed" |

## Limitations

- Static checks only: no network calls, no platform API verification, no runtime log analysis.
- Pattern-based detection (Python/JS/TS); unusual frameworks may need new patterns.
- Auth-redirect and webhook items are manual checklist steps, not automated yet.

## License

MIT — see [LICENSE](LICENSE).
