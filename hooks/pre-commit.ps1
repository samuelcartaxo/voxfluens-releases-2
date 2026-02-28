# PowerShell pre-commit hook to block files > 100MB
# Save this as hooks/pre-commit.ps1 and ensure git config core.hooksPath hooks
$limit = 100MB
# Get staged files
$staged = git diff --cached --name-only --diff-filter=ACM
# binary suffixes to enforce LFS tracking
$binarySuffixes = @('.exe','.msi','.zip','.7z','.dmg','.iso','.apk','.bin','.dll')
$specialSuffixes = @('.tar.gz','.tar.xz')
foreach ($f in $staged) {
    if (Test-Path $f) {
        $size = (Get-Item $f).Length
        if ($size -gt $limit) {
            Write-Host "Commit aborted: '$f' tem tamanho > 100MB ($([math]::Round($size/1MB,2)) MB). Use Git LFS." -ForegroundColor Red
            exit 1
        }

        # Enforce that common binary extensions are tracked by LFS
        $isBinary = $false
        foreach ($s in $specialSuffixes) {
            if ($f.ToLower().EndsWith($s)) { $isBinary = $true; break }
        }
        if (-not $isBinary) {
            $ext = [System.IO.Path]::GetExtension($f).ToLower()
            if ($binarySuffixes -contains $ext) { $isBinary = $true }
        }

        if ($isBinary) {
            # Check whether filter attribute is set to lfs for this path
            $attr = git check-attr filter -- $f 2>$null
            # Format: '<path>: filter: <value>' or '<path>: filter: unspecified'
            if ($attr -match 'filter:\s+(\S+)$') {
                $filterVal = $Matches[1]
                if ($filterVal -ne 'lfs') {
                    Write-Host "Commit aborted: '$f' parece ser um binário, mas não está sendo rastreado por LFS (filter=$filterVal)." -ForegroundColor Red
                    Write-Host "Adicione o padrão correspondente em .gitattributes ou rode: git lfs track '<pattern>'" -ForegroundColor Yellow
                    exit 1
                }
            } else {
                Write-Host "Commit aborted: não foi possível verificar os atributos de '$f'. Verifique .gitattributes." -ForegroundColor Red
                exit 1
            }
        }
    }
}
exit 0
