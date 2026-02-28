# Script: create_releases_and_update_manifests.ps1
# Uso: rodar na raiz do repo, com gh autenticado.
param()

function Msg { param($m) Write-Host "[release] $m" -ForegroundColor Cyan }
function Err { param($m) Write-Host "[ERROR] $m" -ForegroundColor Red }

$repo = "samuelcartaxo/voxfluens-releases"
$updateDirs = Get-ChildItem -Path update -Directory | Sort-Object Name

if ($updateDirs.Count -eq 0) { Err "Nenhuma pasta update/* encontrada."; exit 1 }

foreach ($d in $updateDirs) {
    $ver = $d.Name
    Msg "Processando $ver"
    $zip = Get-ChildItem -Path $d.FullName -Filter *.zip -File -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $zip) { Err "Nenhum .zip encontrado em $($d.FullName). Pulando."; continue }
    $exe = Get-ChildItem -Path $d.FullName -Filter *.exe -File -ErrorAction SilentlyContinue | Select-Object -First 1

    # Create or ensure release exists
    $releaseExists = $false
    $rview = gh release view "v$ver" --repo $repo 2>&1
    if ($LASTEXITCODE -eq 0) { $releaseExists = $true; Msg "Release v$ver já existe." }
    else { Msg "Criando release v$ver"; gh release create "v$ver" --repo $repo "$($zip.FullName)" --title "v$ver" --notes "Automated release for v$ver" }

    # Upload assets (clobber existing)
    Msg "Subindo asset: $($zip.Name)"
    gh release upload "v$ver" --repo $repo --clobber "$($zip.FullName)"
    if ($exe) { Msg "Subindo asset: $($exe.Name)"; gh release upload "v$ver" --repo $repo --clobber "$($exe.FullName)" }

    # Build asset URL (zip)
    $assetZipUrl = "https://github.com/$repo/releases/download/v$ver/$($zip.Name)"

    # Compute sha256
    $sha = (Get-FileHash -Algorithm SHA256 "$($zip.FullName)").Hash

    # Update manifest in update/<ver>/manifest.json
    $manifestPath = Join-Path $d.FullName 'manifest.json'
    if (-not (Test-Path $manifestPath)) { Err "manifest.json não encontrado em $($d.FullName). Pulando atualização do manifest." }
    else {
        $json = Get-Content $manifestPath | ConvertFrom-Json
        $json.url = $assetZipUrl
        $json.sha256 = $sha
        $json.published_at = (Get-Date).ToString("yyyy-MM-ddTHH:mm:ssK")
        $json | ConvertTo-Json -Depth 10 | Set-Content $manifestPath
        git add $manifestPath
        Msg "Atualizado $manifestPath -> url e sha256" 
    }

    # If root manifest version matches, update root manifest.json too
    $rootManifest = 'manifest.json'
    if (Test-Path $rootManifest) {
        $r = Get-Content $rootManifest | ConvertFrom-Json
        if ($r.version -eq $ver) {
            $r.url = $assetZipUrl
            $r.sha256 = $sha
            $r.published_at = (Get-Date).ToString("yyyy-MM-ddTHH:mm:ssK")
            $r | ConvertTo-Json -Depth 10 | Set-Content $rootManifest
            git add $rootManifest
            Msg "Atualizado manifest.json raiz para v$ver" 
        }
    }

}

# Commit changes if any
if ((git status --porcelain) -ne '') {
    git commit -m "chore(release): point manifests to release assets and update sha256"
    Msg "Commits criados com as atualizações de manifest. Pronto para push." 
} else { Msg "Nenhuma mudança nos manifests para commitar." }

# Testar downloads e verificar sha256
Msg "Validando downloads e sha256 dos releases atualizados (um por pasta update/*)"
foreach ($d in $updateDirs) {
    $ver = $d.Name
    $zipName = (Get-ChildItem -Path $d.FullName -Filter *.zip -File -ErrorAction SilentlyContinue | Select-Object -First 1).Name
    if (-not $zipName) { continue }
    $assetUrl = "https://github.com/$repo/releases/download/v$ver/$zipName"
    Msg "Baixando $assetUrl"
    $tmp = [System.IO.Path]::GetTempFileName() + '.zip'
