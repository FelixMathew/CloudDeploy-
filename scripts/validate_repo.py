"""Validate repository YAML files and check for accidental secrets or state files."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent

FORBIDDEN_FILENAMES = (
    ".env",
    "terraform.tfstate",
    "terraform.tfstate.backup",
    "terraform.tfvars",
)

SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("AWS Access Key ID", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Private Key Header", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("GitHub Token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36,}\b")),
)

TEXT_EXTENSIONS = {
    ".py",
    ".tf",
    ".tfvars",
    ".yml",
    ".yaml",
    ".md",
    ".toml",
    ".txt",
    ".sh",
    ".example",
}

SKIP_DIRS = {".git", ".venv", ".terraform", ".pytest_cache", ".mypy_cache", ".ruff_cache"}


def validate_yaml_files() -> list[str]:
    """Parse all workflow and compose YAML files to verify syntax."""
    errors: list[str] = []
    yaml_files = [
        *REPO_ROOT.glob(".github/**/*.yml"),
        *REPO_ROOT.glob(".github/**/*.yaml"),
        REPO_ROOT / "docker-compose.yml",
    ]
    for path in yaml_files:
        if not path.exists():
            continue
        try:
            with path.open("r", encoding="utf-8") as handle:
                parsed = yaml.safe_load(handle)
            if not isinstance(parsed, dict):
                errors.append(f"{path.relative_to(REPO_ROOT)}: expected YAML mapping root")
        except yaml.YAMLError as exc:
            errors.append(f"{path.relative_to(REPO_ROOT)}: invalid YAML ({exc})")
    return errors


def check_forbidden_files_and_secrets() -> list[str]:
    """Ensure no sensitive files or hardcoded credential patterns exist in tracked areas."""
    findings: list[str] = []
    for path in REPO_ROOT.rglob("*"):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if not path.is_file():
            continue

        rel = path.relative_to(REPO_ROOT)
        if path.name in FORBIDDEN_FILENAMES:
            findings.append(f"Forbidden sensitive/state file present: {rel}")
            continue

        if path.suffix in TEXT_EXTENSIONS or path.name in {"Dockerfile", "Makefile"}:
            content = path.read_text(encoding="utf-8", errors="ignore")
            for label, pattern in SECRET_PATTERNS:
                if pattern.search(content):
                    findings.append(f"Potential {label} detected in {rel}")
    return findings


def main() -> int:
    """Run all repository hygiene checks and exit non-zero on issues."""
    errors = validate_yaml_files() + check_forbidden_files_and_secrets()
    if errors:
        for item in errors:
            print(f"ERROR: {item}", file=sys.stderr)
        return 1

    print("Repository YAML syntax and secret hygiene checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
