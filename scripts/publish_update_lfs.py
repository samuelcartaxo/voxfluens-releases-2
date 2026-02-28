#!/usr/bin/env python3
"""
publish_update_lfs.py  — Guia de publicação de updates

Resumo
------
Script para empacotar uma build (onedir), gerar checksum, garantir Git LFS para binários,
publicar assets e atualizar manifests usados pelo atualizador automático.

Modos de operação
-----------------
- PRODUÇÃO (padrão): envia assets ao GitHub Releases usando a CLI `gh`.
- DESENVOLVIMENTO (DEV): quando `VOXFLUENS_DEV_UPDATE_SERVER` estiver definida
  (ex.: `http://localhost:8765`), o script envia os arquivos para o servidor local
  via HTTP POST em `/upload/...` e grava URLs locais em `manifest.json`.

Principais ações
----------------
1. Localiza `VERSION` a partir de `app_info.VERSION`.
2. Cria `VoxFluens-<VERSION>.zip` em `update/<VERSION>/` e gera `<zip>.sha256`.
3. Garante que LFS rastreie `update/*.zip` e `*.exe` (commita `.gitattributes` se necessário).
4. Em PRODUÇÃO: cria/atualiza release e envia assets ao GitHub (download URLs usados no manifesto).
   Em DEV: faz POST dos arquivos para `VOXFLUENS_DEV_UPDATE_SERVER/upload/update/<VERSION>/<asset>` e usa URLs locais.
5. Atualiza `update/<VERSION>/manifest.json` (campo `url` e `static_url` quando aplicável) e copia para `manifest.json` na raiz.
6. Comita e faz push das mudanças se `VOXFLUENS_AUTO_COMMIT`/`VOXFLUENS_AUTO_PUSH` estiverem ativos.

Variáveis de ambiente úteis
--------------------------
- VOXFLUENS_DEV_UPDATE_SERVER  -> se definida, ativa modo DEV (ex.: http://localhost:8765)
- VOXFLUENS_AUTO_COMMIT        -> 0/false desabilita commit automático (padrão: 1)
- VOXFLUENS_AUTO_PUSH          -> 0/false desabilita push automático (padrão: 1)

Exemplos rápidos
---------------
# Testar localmente (modo DEV):
$env:VOXFLUENS_DEV_UPDATE_SERVER = "http://localhost:8765"
$env:VOXFLUENS_AUTO_COMMIT = 0
$env:VOXFLUENS_AUTO_PUSH = 0
python scripts/publish_update_lfs.py
#!/usr/bin/env python3
# Produção (GitHub Releases):
python scripts/publish_update_lfs.py

Notas e recomendações
---------------------
- Para uploads ao GitHub, instale e autentique a CLI `gh` (`gh auth login`).
"""
import os
import subprocess
import sys
import zipfile
from datetime import datetime, timezone

# Optional dependency for dev-server uploads
try:
    import requests
except Exception:
    requests = None

# ============================================================================
#                           CONFIGURAÇÃO BASE
# ============================================================================

# Caminho base do repositório de releases (clone local)
RELEASES_REPO_PATH = r"C:\+OneDrive\Projetos\Exp\apps\voxfluens-releases"

# GitHub repo info para construir a URL e usar gh
GITHUB_OWNER = "samuelcartaxo"
GITHUB_REPO = "voxfluens-releases"
GITHUB_REPO_FULL = f"{GITHUB_OWNER}/{GITHUB_REPO}"
GITHUB_REF = "main"  # branch ou tag (ainda usado se necessário)

# Informações do manifesto
APP_NAME = "VoxFluens"
CHANNEL = "stable"
RELEASE_NOTES = ""

# Automatizar commit, push e upload
# Defaults can be overridden via environment variables for safe local testing:
# VOXFLUENS_AUTO_COMMIT=0 and VOXFLUENS_AUTO_PUSH=0
# ...existing code...
