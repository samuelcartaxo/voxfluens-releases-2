#!/usr/bin/env python3
"""
publish_setup.py

Script responsável por publicar o instalador compilado (Setup) no repositório de releases
com suporte ao envio do asset para o GitHub Releases e gravação de um manifest que aponta
para o link direto de download do asset.

Funcionalidades:
- localizar o instalador em dist-setup (padrão)
- copiar para a pasta de releases `.../voxfluens-releases/setup`
- commitar e dar push no repositório de releases (git local)
- criar/obter GitHub Release por tag e fazer upload do instalador como asset
- atualizar `installer_latest.json` para apontar para o URL direto do asset no GitHub Releases
- suporte a dry-run e flags CLI

Uso:
  python publish_setup.py --installer <path/to/Setup.exe> --copy --upload --dry-run

O token do GitHub é lido da variável de ambiente GITHUB_TOKEN ou do arquivo .env no mesmo
diretório do projeto (linha GITHUB_TOKEN=...)
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from datetime import datetime

try:
    import requests
except Exception:
    requests = None

SCRIPT_DIR = Path(__file__).parent.resolve()
PROJECT_ROOT = SCRIPT_DIR
DIST_SETUP_DIR = PROJECT_ROOT.parent / "dist-setup"
DEFAULT_RELEASES_REPO = Path(r"C:\+OneDrive\Projetos\Exp\apps\voxfluens-releases")
RELEASES_SETUP_DIR_NAME = "setup"
GITHUB_TOKEN_ENV = "GITHUB_TOKEN"
GITHUB_API_BASE = "https://api.github.com"


def is_lfs_pointer(path: Path) -> bool:
    """Return True if the given file looks like a Git LFS pointer file."""
    try:
        with open(path, "r", encoding="utf-8") as fh:
            head = fh.read(200)
            return head.startswith("version https://git-lfs.github.com/spec/v1") or "oid sha256:" in head
    except Exception:
        return False


def log(msg, level="INFO"):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{now}] {level:7s} {msg}")


def load_github_token(env_name=GITHUB_TOKEN_ENV):
    token = os.environ.get(env_name)
    if token:
        return token
    # try .env
    env_path = SCRIPT_DIR / ".env"
    if env_path.exists():
        with open(env_path, "r", encoding="utf-8") as fh:
            for line in fh:
                if line.strip().startswith(f"{env_name}="):
                    return line.strip().split("=", 1)[1]
    return None


def find_installer(dist_dir=Path(DIST_SETUP_DIR)):
    """Return the latest Setup_VoxFluens_*.exe in dist-setup, or None."""
    if not dist_dir.exists():
        return None
    exes = list(dist_dir.glob("Setup_VoxFluens_*.exe"))
    # ...existing code...
