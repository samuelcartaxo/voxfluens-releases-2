<#
git_cleanup_safe.ps1

Script seguro para diagnosticar e limpar objetos Git após reescrita de histórico.
Uso: execute este script no diretório raiz do repositório (onde existe .git).

Avisos:
 - Este script NÃO forçará exclusões de objetos bloqueados sem confirmação explícita do usuário.
 - Faça backup (um mirror) antes de rodar: o script sugere criar se não existir.
 - Feche editores, terminais, Explorer e desative antivírus antes de tentar remoções finais.

Parâmetros:
 -ConfirmRemovals  : Se fornecido, executa remoções sugeridas (sem -WhatIf).
 -RunFilterRepo    : Se fornecido, roda o comando `git filter-repo` usando paths_to_remove.txt.
 -ForcePush        : Se fornecido, fará `git push --force --all` e `git push --force --tags` ao final (CUIDADO).

#>
[CmdletBinding()]
param(
    [switch]$ConfirmRemovals,
    [switch]$RunFilterRepo,
    [switch]$ForcePush,
    [switch]$ForceCleanup
)

function Msg { param($m) Write-Host "[git-cleanup] $m" -ForegroundColor Cyan }
function Err { param($m) Write-Host "[ERRO] $m" -ForegroundColor Red }

# 0) Verificações iniciais
Msg "Verificando repositório..."
if (-not (Test-Path .git)) { Err "Este diretório não parece ser um repositório git (.git ausente). Saindo."; exit 1 }

# 1) Criar mirror backup se não existir
$backupDir = Join-Path (Split-Path -Parent (Get-Location)) "$(Split-Path -Leaf (Get-Location))-backup-mirror-$(Get-Date -Format yyyyMMdd-HHmmss).git"
Msg "Criando backup mirror em: $backupDir"
git clone --mirror . $backupDir
if ($LASTEXITCODE -ne 0) { Err "Falha ao criar backup mirror. Verifique mensagens acima."; exit 1 }
Msg "Backup criado com sucesso (somente leitura em $backupDir)."

# 2) Status e integridade
Msg "Status do repositório:"
git status
Msg "Executando git fsck --full" 
git fsck --full

# 3) Expirar reflogs e coleta
Msg "Expirando reflogs e rodando gc agressivo..."
git reflog expire --expire=now --all
if ($LASTEXITCODE -ne 0) { Err "git reflog expire falhou." }

git gc --prune=now --aggressive
if ($LASTEXITCODE -ne 0) { Err "git gc falhou." }

git repack -a -d
if ($LASTEXITCODE -ne 0) { Err "git repack falhou." }

# 4) Mostrar diretórios de .git\objects que ainda existem
Msg "Listando diretórios em .git\objects (excluindo info e pack):"
Get-ChildItem -Path .git\objects -Directory | Where-Object { $_.Name -ne 'info' -and $_.Name -ne 'pack' } | Sort-Object Name | Format-Table Name, @{Name='Count';Expression={(Get-ChildItem $_.FullName -Recurse -Force -ErrorAction SilentlyContinue | Measure-Object).Count}}

# 5) Identificar diretórios vazios
$emptyDirs = Get-ChildItem -Path .git\objects -Directory | Where-Object { (Get-ChildItem $_.FullName -Recurse -Force -ErrorAction SilentlyContinue | Measure-Object).Count -eq 0 }
if ($emptyDirs.Count -gt 0) {
    Msg "Pastas vazias encontradas em .git\objects:"
    $emptyDirs | ForEach-Object { Write-Host " - " $_.FullName }
    if ($ConfirmRemovals) {
        Msg "Removendo pastas vazias..."
        $emptyDirs | Remove-Item -Recurse -Force -ErrorAction Stop
        Msg "Remoção concluída." 
    } else {
        Msg "Se quiser remover as pastas vazias automaticamente, rode com -ConfirmRemovals." 
    }
} else {
    Msg "Nenhuma pasta vazia encontrada." 
}

# 6) Mostrar pastas com conteúdo e sugerir ação para desbloqueio
$nonEmpty = Get-ChildItem -Path .git\objects -Directory | Where-Object { (Get-ChildItem $_.FullName -Recurse -Force -ErrorAction SilentlyContinue | Measure-Object).Count -gt 0 }
if ($nonEmpty.Count -gt 0) {
    Msg "Pastas com objetos dentro (possíveis travamentos):"
    # ...existing code...
