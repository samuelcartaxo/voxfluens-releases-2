#!/usr/bin/env python3
"""
dev_update_server.py

Servidor HTTP Local para Simulação de Atualizações (Desenvolvimento)

Este script permite testar o fluxo completo de atualização do VoxFluens em
ambiente de desenvolvimento, servindo o repositório local de releases via HTTP
e reescrevendo as URLs nos manifests para apontar para localhost.

Principais comportamentos:
- Serve arquivos do repositório local (`manifest.json`, `update/<version>/*`, `setup/*`, `installer_latest.json`).
- Reescreve URLs em `manifest.json` (root ou em `update/<version>/manifest.json`) para apontar para o servidor local.
- Reescreve `installer_latest.json` de modo que `url` e `static_url` apontem para o endpoint local `/releases/latest/download/<asset>`.
- Suporta requests do tipo `/releases/<tag>/download/<asset>` e `/releases/latest/download/<asset>` mapeando para arquivos locais (por exemplo `setup/<filename>` ou `update/<version>/<asset>`).
- Adiciona cabeçalhos CORS para facilitar testes no navegador.

Uso:
  1) Validar repositório: python scripts/dev_update_server.py --repo-path /caminho/para/voxfluens-releases
  2) Iniciar servidor: python scripts/dev_update_server.py --repo-path /caminho/para/voxfluens-releases
  3) Configurar variável no app: $env:VOXFLUENS_DEV_UPDATE_SERVER="http://localhost:8765"
  4) Executar o app: python voxfluens.py (ou apontar o cliente/atualizador para o servidor local)

Observações sobre o comportamento das URLs:
- GitHub usa URLs como "virtual directories" para tags (ex.: /stable/manifest.json). O servidor mapeia estas requisições para o manifest correspondente no repositório local e reescreve as URLs internas.
- Para o site público, a URL estática de download é:
  https://github.com/<owner>/<repo>/releases/latest/download/Setup_VoxFluens_latest.exe
  Localmente essa URL é simulada por: http://localhost:<port>/releases/latest/download/Setup_VoxFluens_latest.exe
- Se o repositório contém apenas ponteiros Git LFS (pequenos arquivos de texto), o servidor servirá o ponteiro. Para testes que necessitam do binário real, coloque o binário em `setup/` ou em `update/<version>/`.

Dicas de uso:
- Use `--repo-path` para apontar para um clone local do repositório de releases.
- Teste `installer_latest.json` em: http://localhost:<port>/installer_latest.json
- Teste manifest de versão: http://localhost:<port>/update/<version>/manifest.json
- Teste o link de download fixo do site: http://localhost:<port>/releases/latest/download/Setup_VoxFluens_latest.exe

"""

import argparse
import json
import logging
import os
import sys
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse

# Configuração de logging (console + arquivo opcional)
log_level = os.environ.get('VOX_UPDATE_LOG_LEVEL', 'INFO').upper()
numeric_level = getattr(logging, log_level, logging.INFO)
log_format = '[%(asctime)s] [%(levelname)s] %(message)s'
logging.basicConfig(level=numeric_level, format=log_format, datefmt='%Y-%m-%d %H:%M:%S')
LOGGER = logging.getLogger("dev_update_server")

# File logging + console logging
log_dir = os.path.join(os.path.dirname(__file__), '..', 'logs')
try:
    os.makedirs(log_dir, exist_ok=True)
    file_handler = logging.FileHandler(os.path.join(log_dir, 'dev_update_server.log'))
    file_handler.setLevel(numeric_level)
    file_handler.setFormatter(logging.Formatter(log_format))
    LOGGER.addHandler(file_handler)

    # Also log to stdout so the activity is visible in the terminal
    console_handler = logging.StreamHandler(stream=sys.stdout)
    console_handler.setLevel(numeric_level)
    console_handler.setFormatter(logging.Formatter(log_format))
    LOGGER.addHandler(console_handler)

    # Prevent messages from being propagated to the root handler (avoids duplicates)
    LOGGER.propagate = False

    LOGGER.info("Logging to file: %s", os.path.join(log_dir, 'dev_update_server.log'))
    LOGGER.info("Also logging to stdout")
except OSError as e:
    LOGGER.warning("Could not set up file/console logging: %s", e)


class UpdateServerHandler(SimpleHTTPRequestHandler):
    """Handler customizado para servidor de atualizações de desenvolvimento."""
    # ...existing code...
