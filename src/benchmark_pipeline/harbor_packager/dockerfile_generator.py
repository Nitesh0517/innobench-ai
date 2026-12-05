"""Module 7: Reproducible Docker Environment Generator for Harbor 0.25.x."""

from __future__ import annotations


def render_dockerfile(base_commit: str, repository_url: str = "https://github.com/pallets/click.git") -> str:
    """Generate a reproducible, credential-free Dockerfile pinned to base_commit."""
    lines: list[str] = [
        "FROM python:3.13-slim-bookworm",
        "",
        "ENV PYTHONDONTWRITEBYTECODE=1 \\",
        "    PYTHONUNBUFFERED=1 \\",
        "    PIP_DISABLE_PIP_VERSION_CHECK=1",
        "",
        "RUN apt-get update && apt-get install -y --no-install-recommends \\",
        "        git \\",
        "        ca-certificates \\",
        "    && rm -rf /var/lib/apt/lists/*",
        "",
        "WORKDIR /app",
        "",
        f"RUN git clone --no-checkout {repository_url} /app \\",
        f"    && git -C /app checkout --detach {base_commit}",
        "",
        "RUN pip install --no-cache-dir flit-core==3.12.0 pytest==9.2.0 \\",
        "    && pip install --no-cache-dir --no-deps --no-build-isolation -e /app",
        "",
        "RUN mkdir -p /logs/verifier /logs/agent",
    ]
    return "\n".join(lines).rstrip() + "\n"
