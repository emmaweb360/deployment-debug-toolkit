"""Deployment debug checklist CLI. Stdlib only, no network calls.

Checks a project directory / config for the deployment failures that
break AI-generated and full-stack apps most often on Replit, Vercel,
Firebase and Netlify: missing env vars, hardcoded ports, missing build
output, and permissive/missing CORS configuration.

Usage:
    python3 deploy_doctor.py sample_configs/good
    python3 deploy_doctor.py sample_configs/broken
    python3 deploy_doctor.py path/to/project --json
Exit code 0 = no failures, 1 = failures found.
"""

from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path

REQUIRED_ENV_HINTS = ("DATABASE_URL", "SUPABASE_URL", "FIREBASE_API_KEY",
                      "STRIPE_SECRET_KEY", "OPENAI_API_KEY")


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def check_env_vars(project: Path, environ: dict) -> dict:
    """Env vars referenced in code/.env.example must be present.

    Values are never printed — only variable names.
    """
    referenced: set[str] = set()
    example = project / ".env.example"
    if example.exists():
        for line in _read(example).splitlines():
            match = re.match(r"\s*([A-Z][A-Z0-9_]*)\s*=", line)
            if match:
                referenced.add(match.group(1))
    for source in project.rglob("*"):
        if source.suffix in (".py", ".js", ".ts", ".tsx") and source.is_file():
            text = _read(source)
            referenced |= set(re.findall(
                r"(?:os\.environ\[|os\.getenv\(|process\.env\.)['\"]?"
                r"([A-Z][A-Z0-9_]*)", text))
    env_file = project / ".env"
    present = set(environ)
    if env_file.exists():
        for line in _read(env_file).splitlines():
            match = re.match(r"\s*([A-Z][A-Z0-9_]*)\s*=\s*\S+", line)
            if match:
                present.add(match.group(1))
    missing = sorted(referenced - present)
    return {"check": "env_vars", "pass": not missing,
            "detail": ("all referenced env vars present"
                       if not missing else f"missing: {', '.join(missing)}")}


def check_port_binding(project: Path) -> dict:
    """Servers must bind the platform-provided PORT, not a hardcoded one."""
    hardcoded, uses_env_port = [], False
    for source in project.rglob("*"):
        if source.suffix in (".py", ".js", ".ts") and source.is_file():
            text = _read(source)
            if re.search(r"(PORT|port)\s*=\s*(?:os\.environ|process\.env)", text) \
                    or "process.env.PORT" in text or 'environ.get("PORT"' in text \
                    or "environ.get('PORT'" in text:
                uses_env_port = True
            for match in re.finditer(
                    r"(?:listen|run|bind)\s*\([^)]*?\b(3000|5000|8000|8080)\b",
                    text):
                hardcoded.append(f"{source.name}:{match.group(1)}")
    passed = uses_env_port and not hardcoded
    if passed:
        detail = "binds platform PORT from environment"
    elif hardcoded:
        detail = f"hardcoded port(s) {hardcoded}; use process.env.PORT / os.environ['PORT']"
    else:
        detail = "no PORT-from-environment binding found"
    return {"check": "port_binding", "pass": passed, "detail": detail}


def check_build_output(project: Path) -> dict:
    """A deployable build output or start command must exist."""
    candidates = ["dist", "build", ".next", "public", "index.html",
                  "package.json", "main.py", "app.py", "server.js"]
    found = [c for c in candidates if (project / c).exists()]
    return {"check": "build_output", "pass": bool(found),
            "detail": (f"found: {', '.join(found)}" if found
                       else "no build output or entry point found")}


def check_cors(project: Path) -> dict:
    """Flag wildcard CORS with credentials, and missing CORS on APIs."""
    wildcard_creds, cors_seen, api_seen = False, False, False
    for source in project.rglob("*"):
        if source.suffix in (".py", ".js", ".ts", ".json") and source.is_file():
            text = _read(source)
            if re.search(r"\b(app|router)\.(get|post|put|delete)\b|FastAPI\(|express\(", text):
                api_seen = True
            if re.search(r"cors|Access-Control-Allow-Origin", text, re.I):
                cors_seen = True
            if re.search(r"allow_origins\s*=\s*\[\s*['\"]\*['\"]\s*\]", text) \
                    and re.search(r"allow_credentials\s*=\s*True", text):
                wildcard_creds = True
            if re.search(r"origin\s*:\s*['\"]\*['\"]", text) \
                    and re.search(r"credentials\s*:\s*true", text):
                wildcard_creds = True
    if wildcard_creds:
        return {"check": "cors", "pass": False,
                "detail": "wildcard origin with credentials enabled; "
                          "list explicit origins instead"}
    if api_seen and not cors_seen:
        return {"check": "cors", "pass": False,
                "detail": "API detected but no CORS configuration found; "
                          "browser calls from your frontend origin will fail"}
    return {"check": "cors", "pass": True,
            "detail": "no wildcard-with-credentials CORS; "
                      + ("CORS configured" if cors_seen else "no API detected")}


def run_checks(project: Path, environ: dict | None = None) -> dict:
    environ = dict(os.environ if environ is None else environ)
    checks = [
        check_env_vars(project, environ),
        check_port_binding(project),
        check_build_output(project),
        check_cors(project),
    ]
    return {"project": str(project),
            "pass": all(c["pass"] for c in checks), "checks": checks}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", help="project directory to check")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    report = run_checks(Path(args.project))
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for check in report["checks"]:
            print(f"[{'PASS' if check['pass'] else 'FAIL'}] "
                  f"{check['check']}: {check['detail']}")
        print("Overall:", "PASS" if report["pass"] else "FAIL")
    return 0 if report["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
