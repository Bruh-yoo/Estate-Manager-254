#Requires -Version 5.1
<#
.SYNOPSIS
  Read-only system audit for the Estate Manager 254 repository and local Docker stack.

.DESCRIPTION
  Works in the VS Code integrated terminal (Windows PowerShell 5.1).
  - Never edits repo files, never stages/commits, never runs migrations or seed scripts.
  - Never prints .env values: only variable NAMES and set/empty/weak flags.
  - Redacts password/token/JWT/secret-looking text from everything it logs.
  - Writes its report OUTSIDE the repo: Documents\estate-audit_<timestamp>\
  - Does not run: docker compose config, down -v, volume/system prune.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File .\estate-audit.ps1
.EXAMPLE
  .\estate-audit.ps1 -Phase secrets
.EXAMPLE
  .\estate-audit.ps1 -ActiveTests -RunTests -RunGitleaks -InstallTools
#>
[CmdletBinding()]
param(
    [string]$Repo = (Get-Location).Path,
    [ValidateSet('all', 'baseline', 'secrets', 'code', 'config', 'deps', 'quality', 'runtime')]
    [string[]]$Phase = @('all'),
    [switch]$ActiveTests, [switch]$RunTests, [switch]$RunGitleaks, [switch]$InstallTools,
    [switch]$FrontendBuild,
    [string]$ApiBase = 'http://localhost:8000',
    [string]$WebBase = 'http://localhost:4028',
    [string]$TestDbUrl = 'postgresql+asyncpg://test_user:test_password@localhost:15433/test_estate_db',
    [int]$TimeoutSec = 240
)

$ErrorActionPreference = 'Continue'
$Repo = (Resolve-Path -LiteralPath $Repo).Path
$Backend = Join-Path $Repo 'backend'
$Frontend = Join-Path $Repo 'frontend'
$Stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$OutDir = Join-Path ([Environment]::GetFolderPath('MyDocuments')) ("estate-audit_" + $Stamp)
New-Item -ItemType Directory -Path $OutDir -Force | Out-Null
$LogFile = Join-Path $OutDir 'audit.log'
$Utf8 = New-Object System.Text.UTF8Encoding($false)
$Findings = New-Object System.Collections.ArrayList

# ----------------------------------------------------------------------------- helpers
function Redact([string]$t) {
    if ([string]::IsNullOrEmpty($t)) { return $t }
    $t = [regex]::Replace($t, 'eyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]*', '[REDACTED_JWT]')
    $t = [regex]::Replace($t, '(?i)(://[^:/\s@]+:)[^@\s]+(@)', '$1[REDACTED]$2')
    $t = [regex]::Replace($t, '(?i)(bearer\s+)[A-Za-z0-9._\-]+', '$1[REDACTED]')
    $t = [regex]::Replace($t, '(?i)((?:password|passwd|secret|token|api[_-]?key|private[_-]?key|authorization)\w*["'']?\s*[:=]\s*["'']?)[^\s"'',;}]+', '$1[REDACTED]')
    return $t
}

function Log([string]$t = '') {
    $r = Redact $t
    Write-Host $r
    [IO.File]::AppendAllText($LogFile, $r + "`r`n", $Utf8)
}

function Head([string]$t) {
    Log ''
    Log ('=' * 78)
    Log $t
    Log ('=' * 78)
}


function Want([string]$n) { return (($Phase -contains 'all') -or ($Phase -contains $n)) }

function Run([scriptblock]$sb) {
    $global:LASTEXITCODE = 0
    $o = & $sb 2>&1 | ForEach-Object { "$_" }
    return [pscustomobject]@{ Out = (($o -join "`n").TrimEnd()); Code = $LASTEXITCODE }
}
function Sh([scriptblock]$sb) { return (Run $sb).Out }
function Git { $o = & git --no-pager @args 2>&1 | ForEach-Object { "$_" }; return (($o -join "`n").TrimEnd()) }

function Invoke-Timed([string]$File, [string[]]$ArgList, [string]$WorkDir, [int]$Sec) {
    $so = Join-Path $OutDir ('o_' + [guid]::NewGuid().ToString('N') + '.txt')
    $se = Join-Path $OutDir ('e_' + [guid]::NewGuid().ToString('N') + '.txt')
    $timedOut = $false
    $code = -1
    try {
        $p = Start-Process -FilePath $File -ArgumentList $ArgList -WorkingDirectory $WorkDir -PassThru -WindowStyle Hidden `
            -RedirectStandardOutput $so -RedirectStandardError $se
        if (-not $p.WaitForExit($Sec * 1000)) {
            $timedOut = $true
            & taskkill /PID $p.Id /T /F 2>&1 | Out-Null
        } else { $code = $p.ExitCode }
    } catch { $se2 = $_.Exception.Message; [IO.File]::WriteAllText($se, $se2) }
    $out = ''; $err = ''
    if (Test-Path $so) { $out = Get-Content $so -Raw -ErrorAction SilentlyContinue; Remove-Item $so -Force -ErrorAction SilentlyContinue }
    if (Test-Path $se) { $err = Get-Content $se -Raw -ErrorAction SilentlyContinue; Remove-Item $se -Force -ErrorAction SilentlyContinue }
    if ($null -eq $out) { $out = '' }
    if ($null -eq $err) { $err = '' }
    return [pscustomobject]@{ TimedOut = $timedOut; Code = $code; Out = $out; Err = $err }
}

function Tail([string]$t, [int]$n = 12) {
    if ([string]::IsNullOrEmpty($t)) { return '' }
    $l = @($t -split "`r?`n" | Where-Object { $_.Trim() -ne '' })
    if ($l.Count -le $n) { return ($l -join "`n") }
    return (($l | Select-Object -Last $n) -join "`n")
}

function Rel([string]$p) {
    if ($p.StartsWith($Repo)) { return $p.Substring($Repo.Length).TrimStart('\') }
    return $p
}
function Add-Finding([string]$Sev, [string]$Id, [string]$Title, [string]$Detail = '') {
    [void]$Findings.Add([pscustomobject]@{ Sev = $Sev; Id = $Id; Title = $Title; Detail = (Redact $Detail) })
    Log ("[{0}] {1}: {2}" -f $Sev, $Id, $Title)
    if ($Detail) {

function Scan {
    param(
        [string]$Id, [string]$Sev, [string]$Title, [string]$Root, [string[]]$Include, [string]$Pattern,
        [switch]$NoText, [switch]$Review, [int]$Max = 12, [string]$ExcludeRegex = ''
    )
    if (-not (Test-Path $Root)) { Log "  (skip ${Id}: $Root not found)"; return }
    $files = Get-ChildItem -Path $Root -Recurse -File -Include $Include -ErrorAction SilentlyContinue |
        Where-Object { $_.FullName -notmatch $SkipDirs }
    if ($ExcludeRegex) { $files = $files | Where-Object { $_.FullName -notmatch $ExcludeRegex } }
    $hits = @($files | Select-String -Pattern $Pattern -ErrorAction SilentlyContinue)
    if ($hits.Count -eq 0) { Log ("  ok   {0}: none ({1})" -f $Id, $Title); return }
    $lines = @()
    foreach ($h in ($hits | Select-Object -First $Max)) {
        if ($NoText) { $lines += ("{0}:{1}" -f (Rel $h.Path), $h.LineNumber) }
        else {
            $txt = $h.Line.Trim()
            if ($txt.Length -gt 130) { $txt = $txt.Substring(0, 130) + '...' }
            $lines += ("{0}:{1}: {2}" -f (Rel $h.Path), $h.LineNumber, $txt)
        }

function HeaderVal($h, [string]$name) {
    if ($null -eq $h) { return $null }
    foreach ($k in $h.Keys) { if ("$k" -ieq $name) { return "$($h[$k])" } }
    return $null
}

function Http([string]$Url, [string]$Method = 'GET', [hashtable]$Headers = @{}, [string]$Body = '') {
    try {
        $p = @{ Uri = $Url; Method = $Method; UseBasicParsing = $true; TimeoutSec = 10; Headers = $Headers }
        if ($Body) { $p.Body = $Body; $p.ContentType = 'application/json' }
        $r = Invoke-WebRequest @p
        return [pscustomobject]@{ Code = [int]$r.StatusCode; Headers = $r.Headers; Body = $r.Content }
    } catch {
        $resp = $_.Exception.Response
        if ($resp) {
            $b = ''
            try { $sr = New-Object IO.StreamReader($resp.GetResponseStream()); $b = $sr.ReadToEnd() } catch { }
            return [pscustomobject]@{ Code = [int]$resp.StatusCode; Headers = $resp.Headers; Body = $b }
        }
        return [pscustomobject]@{ Code = 0; Headers = $null; Body = $_.Exception.Message }

# python picker (prefers the repo virtualenv)
$Py = $null
foreach ($c in @('.venv-fullbuild\Scripts\python.exe', '.venv\Scripts\python.exe', 'backend\.venv311\Scripts\python.exe')) {
    $cp = Join-Path $Repo $c
    if (Test-Path $cp) { $Py = $cp; break }
}
if (-not $Py) { $Py = 'python' }
$ToolPy = $null

Log ("Estate Manager 254 system audit  -  started " + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))
Log ("Repo   : " + $Repo)
Log ("Report : " + $OutDir)
Log ("Python : " + $Py)
Log ("Mode   : read-only (active probes: " + [bool]$ActiveTests + ", tests: " + [bool]$RunTests + ")")
Set-Location $Repo

# optional throwaway tools venv (outside the repo)
if ($InstallTools) {
    $tv = Join-Path $env:TEMP 'estate-audit-tools'
    if (-not (Test-Path (Join-Path $tv 'Scripts\python.exe'))) {
        Log "Creating tools venv at $tv (pip-audit, bandit) ..."
        & python -m venv $tv 2>&1 | Out-Null
        & (Join-Path $tv 'Scripts\python.exe') -m pip install --quiet pip-audit bandit 2>&1 | Out-Null
    }
    if (Test-Path (Join-Path $tv 'Scripts\python.exe')) { $ToolPy = Join-Path $tv 'Scripts\python.exe' }
}
if (-not $ToolPy) { $ToolPy = $Py }

# ============================================================================= PHASE 0
if (Want 'baseline') {
    Head 'PHASE 0: BASELINE'
    Log ("Branch : " + (Git branch --show-current))
    Log ("HEAD   : " + (Git log -1 --format='%h %ad %s' --date=short))
    $st = @((Git status --short) -split "`n" | Where-Object { $_.Trim() -ne '' })
    Log ("Working tree entries: " + $st.Count)
    foreach ($l in ($st | Select-Object -First 40)) { Log ("   " + $l) }
    if ($st.Count -gt 40) { Log ("   ... and " + ($st.Count - 40) + " more") }
    $weird = @($st | Where-Object { $_ -match '"' })
    if ($weird.Count -gt 0) { Add-Finding 'LOW' 'HYG-STRAY' 'Files with unusual/quoted names in git status (stray file from a bad shell command?)' ($weird -join "`n") }
    $cred = @($st | Where-Object { $_ -match '(fix_env|rewrite_env|fix_db_url|check_secrets|check_pw|diag_login|test_login|rebuild.*\.(bat|ps1))' })
    if ($cred.Count -gt 0) { Add-Finding 'MEDIUM' 'HYG-CREDSCRIPT' 'Credential-touching helper scripts present in the working tree (keep out of commits)' ($cred -join "`n") }
    $unstagedBig = @($st | Where-Object { $_ -match 'package-lock\.json' })
    if ($unstagedBig.Count -gt 0) { Add-Finding 'INFO' 'HYG-LOCKDIFF' 'package-lock.json has uncommitted changes (review before committing)' '' }
    Log ("Branches: " + ((Git branch --format='%(refname:short)') -replace "`n", ', '))

    Log ''
    Log 'Tool versions:'
    Log ("  python : " + (Sh { & $Py --version }))
    Log ("  node   : " + (Sh { node --version }))
    Log ("  npm    : " + (Sh { npm.cmd --version }))
    Log ("  git    : " + (Sh { git --version }))
    $dv = Sh { docker info --format "{{.ServerVersion}}" }
    $dockerOk = ($dv -match '^\d+\.\d+')
    Log ("  docker : " + $(if ($dockerOk) { $dv } else { 'NOT RUNNING / not reachable' }))
    if ($dockerOk) { Log ("  compose: " + (Sh { docker compose version })) }
    $free = [math]::Round((Get-PSDrive C).Free / 1GB, 1)
    Log ("  disk C: free {0} GB" -f $free)
    if ($free -lt 20) { Add-Finding 'MEDIUM' 'OPS-DISK' ("Low free disk space on C: ({0} GB); image rebuilds need ~20 GB" -f $free) '' }

    # Python version vs Docker image
    $hostPy = [regex]::Match((Sh { & $Py --version }), '(\d+)\.(\d+)')
    $df = Join-Path $Backend 'Dockerfile'
    if ((Test-Path $df) -and $hostPy.Success) {
        $imgPy = [regex]::Match((Get-Content $df -Raw), '(?im)^\s*FROM\s+\S*python:(\d+)\.(\d+)')
        if ($imgPy.Success -and (($imgPy.Groups[1].Value + '.' + $imgPy.Groups[2].Value) -ne ($hostPy.Groups[1].Value + '.' + $hostPy.Groups[2].Value))) {
            Add-Finding 'LOW' 'ENV-PYVER' ("Host Python {0}.{1} differs from backend image Python {2}.{3} (host test results may differ from CI)" -f $hostPy.Groups[1].Value, $hostPy.Groups[2].Value, $imgPy.Groups[1].Value, $imgPy.Groups[2].Value) ''
        }
    }

    Log ''
    Log 'Listening ports (DB/Redis bound to all interfaces is flagged):'
    $dbPorts = @(5432, 5433, 15433, 6379)
    foreach ($p in @(3000, 4028, 5432, 5433, 15433, 6379, 8000, 8080, 8081, 9000, 9001, 18081, 18082)) {
        $c = @(Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue)
        foreach ($x in ($c | Select-Object -Property LocalAddress, OwningProcess -Unique)) {
            $pr = Get-Process -Id $x.OwningProcess -ErrorAction SilentlyContinue
            Log ("  {0,-6} {1,-16} pid {2,-6} {3}" -f $p, $x.LocalAddress, $x.OwningProcess, $pr.ProcessName)
            if (($dbPorts -contains $p) -and ($x.LocalAddress -eq '0.0.0.0' -or $x.LocalAddress -eq '::')) {
                Add-Finding 'MEDIUM' ("NET-EXPOSE-$p") ("Port $p (database/cache) is listening on all interfaces ({0})" -f $x.LocalAddress) 'Bind to 127.0.0.1 only in docker-compose (check override files merge ports lists).'
            }
        }
    }

    if ($dockerOk) {
        Log ''
        Log 'docker compose ps -a:'
        Log (Sh { docker compose ps -a })
        Log ''
        Log 'Named volumes (must still exist after any recreate):'
        Log (((Sh { docker volume ls --format "{{.Name}}" }) -split "`n" | Where-Object { $_ -match 'estate' }) -join "`n")
        Log ''
        Log (Sh { docker system df })
        $created = @((Sh { docker ps -a --filter status=created --format "{{.Names}}" }) -split "`n" | Where-Object { $_ -match 'estate' })
        $exited = @((Sh { docker ps -a --filter status=exited --format "{{.Names}} {{.Status}}" }) -split "`n" | Where-Object { $_ -match 'estate' })
        if ($created.Count -gt 0) { Add-Finding 'HIGH' 'OPS-CREATED' 'Containers stuck in Created state (never started)' ($created -join "`n") }
        if ($exited.Count -gt 0) { Add-Finding 'MEDIUM' 'OPS-EXITED' 'Containers that have exited' ($exited -join "`n") }
    }

    # migrations: files head vs live DB
    Log ''
    Log 'Alembic:'
    $heads = Sh { Push-Location $Backend; & $Py -m alembic heads; Pop-Location }
    $headId = [regex]::Match($heads, '(\d{3}_[A-Za-z0-9_]+)').Groups[1].Value
    Log ("  heads (from files): " + $headId)
    if ($dockerOk -and ((Sh { docker ps --format "{{.Names}}" }) -match 'estate-backend')) {
        $cur = Sh { docker compose exec -T backend alembic current }
        $curId = [regex]::Match($cur, '(\d{3}_[A-Za-z0-9_]+)').Groups[1].Value
        Log ("  current (live DB) : " + $curId)
        if ($headId -and $curId -and ($headId -ne $curId)) {
            Add-Finding 'HIGH' 'DB-DRIFT' ("Database is at $curId but code head is $headId (schema drift causes 500s)") 'Back up first, then: docker compose exec backend alembic upgrade head'
        } elseif ($curId) { Log '  ok: database is at head' }
    } else { Log '  (backend container not running; live revision not checked)' }
}
    }
}


# ============================================================================= PHASE 1
if (Want 'secrets') {
    Head 'PHASE 1: SECRETS AND CONFIGURATION HYGIENE (names only, no values)'
    $allEnv = @{}
    $envRel = @('.env', 'backend\.env', 'frontend\.env.local', 'mobile\.env')
    foreach ($r in $envRel) {
        $f = Join-Path $Repo $r
        if (-not (Test-Path $f)) { continue }
        $bytes = [IO.File]::ReadAllBytes($f)
        if ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF) {
            Add-Finding 'MEDIUM' 'SEC-ENV-BOM' "$r has a UTF-8 BOM (the first variable may be ignored)" ''
        }
        $map = @{}
        foreach ($l in [IO.File]::ReadAllLines($f)) {
            if ($l -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$') { $map[$Matches[1]] = $Matches[2].Trim().Trim('"').Trim("'") }
        }
        foreach ($k in $map.Keys) { if (-not $allEnv.ContainsKey($k)) { $allEnv[$k] = $map[$k] } }
        Log ("{0}: {1} variables" -f $r, $map.Count)
        $empty = @($map.Keys | Where-Object { $map[$_] -eq '' } | Sort-Object)
        if ($empty.Count -gt 0) { Log ("   empty: " + ($empty -join ', ')) }
        $weak = @()
        foreach ($k in $map.Keys) {
            if ($k -match '(SECRET|PASSWORD|TOKEN|API_KEY)' -and $k -notmatch '(_SOURCE|_FILE|_PATH|_URL|_ALGORITHM|EXPIRE|_NAME)$') {
                $v = $map[$k]
                if ($v -eq '') { continue }
                $min = 12
                if ($k -match '(SECRET_KEY|JWT_SECRET)') { $min = 32 }
                if ($v.Length -lt $min -or $v -match '(?i)^(changeme|change_me|password|secret|test|minioadmin|admin|postgres|estate_admin|123456|silverbirch|your[-_])') { $weak += $k }
            }
        }
        if ($weak.Count -gt 0) { Add-Finding 'HIGH' 'SEC-WEAK' "$r has weak/default-looking secret values (names only shown)" (($weak | Sort-Object) -join ', ') }
        $ex = Join-Path (Split-Path $f -Parent) ((Split-Path $f -Leaf) + '.example')
        if (Test-Path $ex) {
            $exNames = @(); foreach ($l in [IO.File]::ReadAllLines($ex)) { if ($l -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=') { $exNames += $Matches[1] } }
    Log ''
    Log 'Sensitive files tracked in git / present in history:'
    $tracked = @((Git ls-files) -split "`n" | Where-Object { $_ -ne '' })
    $badTracked = @($tracked | Where-Object {
            (($_ -match '(^|/)\.env(\.|$)') -and ($_ -notmatch '\.(example|sample|template)$')) -or
            ($_ -match '\.(pem|key|p12|pfx|jks|kdbx|sqlite3?|dump|bak)$') -or ($_ -match '(^|/)id_(rsa|ed25519)')
        })
    if ($badTracked.Count -gt 0) { Add-Finding 'CRITICAL' 'SEC-TRACKED' 'Secret-type files are tracked by git' ($badTracked -join "`n") } else { Log '  ok   no .env/key/dump files tracked' }
    $hist = @((Git log --all --name-only --pretty=format:) -split "`n" | Where-Object { $_ -ne '' } | Sort-Object -Unique |
            Where-Object { (($_ -match '(^|/)\.env(\.|$)') -and ($_ -notmatch '\.(example|sample|template)$')) -or ($_ -match '\.(pem|key|p12|pfx)$') })
    if ($hist.Count -gt 0) { Add-Finding 'HIGH' 'SEC-HISTORY' 'Secret-type files appear somewhere in git history (rotate those secrets)' (($hist | Select-Object -First 15) -join "`n") } else { Log '  ok   no secret-type filenames in history' }
    $pii = @($tracked | Where-Object { $_ -match '\.(xlsx|xls|csv|ods)$' })
    if ($pii.Count -gt 0) { Add-Finding 'MEDIUM' 'SEC-PII-FILES' ("{0} spreadsheet/CSV files are tracked (member data / PII?)" -f $pii.Count) (($pii | Select-Object -First 15) -join "`n") }
    $big = @()
    foreach ($t in $tracked) { $fp = Join-Path $Repo $t; if ((Test-Path $fp -PathType Leaf) -and ((Get-Item $fp).Length -gt 5MB)) { $big += $t } }
    if ($big.Count -gt 0) { Add-Finding 'LOW' 'HYG-BIGFILES' 'Tracked files larger than 5 MB' ($big -join "`n") }
    $junk = @($tracked | Where-Object { $_ -match '(\.log$|(^|/)\.coverage$|celerybeat-schedule|bandit.*\.json$|pip_audit.*\.json$|audit.*\.(log|txt)$)' })
    if ($junk.Count -gt 0) { Add-Finding 'LOW' 'HYG-JUNK' 'Generated logs/reports are tracked' (($junk | Select-Object -First 15) -join "`n") }

    Log ''
    Log '.dockerignore coverage:'
    $diFiles = @('.dockerignore', 'backend\.dockerignore', 'frontend\.dockerignore') | ForEach-Object { Join-Path $Repo $_ } | Where-Object { Test-Path $_ }
    if ($diFiles.Count -eq 0) { Add-Finding 'MEDIUM' 'SEC-DOCKERIGNORE' 'No .dockerignore found' '' }
    foreach ($d in $diFiles) {
        $t = Get-Content $d -Raw
        $need = @{ '.env' = '\.env'; 'node_modules' = 'node_modules'; '.git' = '(^|\n)\s*\.git\s*(\r?\n|$)'; 'keys/pem' = '(\.pem|\.key|secrets)'; 'venv' = '\.venv' }
        $miss = @($need.Keys | Where-Object { $t -notmatch $need[$_] })
        if ($miss.Count -gt 0) { Add-Finding 'MEDIUM' 'SEC-DOCKERIGNORE' ((Rel $d) + ' does not exclude: ' + ($miss -join ', ')) 'Secrets/env files can end up inside image build layers.' }
        else { Log ("  ok   " + (Rel $d)) }
    }

    Log ''
    Log 'JWT key files:'
    $pk = $allEnv['JWT_PRIVATE_KEY_SOURCE']; $pu = $allEnv['JWT_PUBLIC_KEY_SOURCE']
    if ($pk -and $pu) {
        $pk = $pk -replace '/', '\'; $pu = $pu -replace '/', '\'
        Log ("  private key file exists: " + (Test-Path $pk) + " ; public key file exists: " + (Test-Path $pu))
        if ((Test-Path $pk) -and (Test-Path $pu)) {
            $pyk = Join-Path $OutDir 'keycheck.py'
            $code = @'
import sys
try:
    from cryptography.hazmat.primitives import serialization
except Exception:
    print("cryptography not installed in this Python; skipped"); sys.exit(0)
try:
    k = serialization.load_pem_private_key(open(sys.argv[1], 'rb').read(), password=None)
    p = serialization.load_pem_public_key(open(sys.argv[2], 'rb').read())
    a = k.public_key().public_numbers(); b = p.public_numbers()
    print(("match" if (a.n == b.n and a.e == b.e) else "MISMATCH") + ", key size " + str(k.key_size) + " bits")
except Exception as e:
    print("cannot load keys: " + type(e).__name__)
'@
            [IO.File]::WriteAllText($pyk, $code, $Utf8)
            $kr = Sh { & $Py $pyk $pk $pu }
            Log ("  key pair check: " + $kr)
            if ($kr -match 'MISMATCH') { Add-Finding 'HIGH' 'SEC-JWT-KEYS' 'JWT private and public key files do not match' '' }
            if ($kr -match 'key size (\d+)' -and [int]$Matches[1] -lt 2048) { Add-Finding 'HIGH' 'SEC-JWT-KEYS' 'JWT RSA key is smaller than 2048 bits' '' }
        }
        if ($pk -like "$Repo*") { Add-Finding 'HIGH' 'SEC-JWT-INREPO' 'JWT private key path is inside the repository folder' '' }
    } else { Log '  JWT_PRIVATE_KEY_SOURCE / JWT_PUBLIC_KEY_SOURCE not set in env files (file-based discovery may be used)' }

    if ($RunGitleaks) {
        Log ''
        Log 'gitleaks (Docker, full history, redacted; repo mounted read-only):'
        $glOut = Join-Path $OutDir 'gitleaks.json'
        $null = Run { docker run --rm -e GIT_CONFIG_COUNT=1 -e GIT_CONFIG_KEY_0=safe.directory -e GIT_CONFIG_VALUE_0=/repo -v "${Repo}:/repo:ro" -v "${OutDir}:/out" zricethezav/gitleaks:latest detect --source /repo --redact --no-banner --exit-code 0 --report-format json --report-path /out/gitleaks.json }
        if (Test-Path $glOut) {
            $gj = $null
            try { $gj = Get-Content $glOut -Raw | ConvertFrom-Json } catch { }
            $gl = @($gj)
            if ($gl.Count -gt 0 -and $gl[0]) {
                $grp = $gl | Group-Object RuleID | Sort-Object Count -Descending | Select-Object -First 12
                Add-Finding 'HIGH' 'SEC-GITLEAKS' ("gitleaks found {0} potential secret(s) (values redacted)" -f $gl.Count) (($grp | ForEach-Object { "{0} x{1}" -f $_.Name, $_.Count }) -join "`n")
                Log "  full redacted list: $glOut (contains file names and commits, not secret values)"
            } else { Log '  ok   gitleaks: no findings' }
        } else { Log '  gitleaks did not produce a report (Docker image pull failed or Docker not running)' }
    } else { Log ''; Log '  (gitleaks skipped; add -RunGitleaks to scan full git history)' }
}
            $missing = @($exNames | Where-Object { -not $map.ContainsKey($_) })
            if ($missing.Count -gt 0) { Log ("   in .example but not set here: " + ($missing -join ', ')) }
        }
    }

    Log ''
    Log 'Ignored by git (must be ignored if present):'
    foreach ($p in @('.env', 'backend/.env', 'frontend/.env.local', 'mobile/.env')) {
        if (Test-Path (Join-Path $Repo $p)) {
            & git check-ignore -q -- $p 2>$null
            if ($LASTEXITCODE -eq 0) { Log "  ok   $p is gitignored" }
            else { Add-Finding 'HIGH' 'SEC-NOTIGNORED' "$p exists but is NOT gitignored" '' }
        }
    }
function Psql([string]$Container, [string]$Sql) {
    $r = Run { $Sql | docker exec -i $Container sh -c 'psql -U $POSTGRES_USER -d $POSTGRES_DB -At -v ON_ERROR_STOP=1' }
    return $r
}
    }
    if ($hits.Count -gt $Max) { $lines += ("... and {0} more" -f ($hits.Count - $Max)) }
    $s = $Sev
    if ($Review) { $s = 'INFO' }
    Add-Finding $s $Id ("{0} ({1} hit(s))" -f $Title, $hits.Count) ($lines -join "`n")
}
        foreach ($l in ($Detail -split "`n")) { Log ("      " + $l) }
    }
}
$SkipDirs = '\\(node_modules|\.venv[^\\]*|venv|\.next|__pycache__|\.mypy_cache|\.pytest_cache|\.git|coverage|dist)\\'

# ============================================================================= PHASE 2
if (Want 'code') {
    Head 'PHASE 2: STATIC CODE SCAN (recursive, excludes venv/node_modules/.next)'
    $app = Join-Path $Backend 'app'
    $src = Join-Path $Frontend 'src'
    Log '-- Backend --'
    Scan 'SEC-PY-SQLF' 'HIGH' 'f-string passed to execute()/text() (SQL injection risk)' $app @('*.py') '(execute|text)\(\s*f["'']'
    Scan 'SEC-PY-TLS' 'HIGH' 'TLS verification disabled (verify=False)' $app @('*.py') 'verify\s*=\s*False'
    Scan 'SEC-PY-CORS' 'HIGH' 'Wildcard CORS origin' $app @('*.py') 'allow_origins\s*=\s*\[\s*["'']\*["'']'
    Scan 'SEC-PY-DANGER' 'HIGH' 'Dangerous calls (pickle/eval/exec/os.system/yaml.load/shell=True)' $app @('*.py') '\b(pickle\.loads?\(|yaml\.load\(|os\.system\(|eval\(|exec\()|shell\s*=\s*True'
    Scan 'SEC-PY-JWTVERIFY' 'HIGH' 'JWT signature/claims verification disabled' $app @('*.py') 'verify_(signature|exp|aud)["'']?\s*[:=]\s*False'
    Scan 'SEC-PY-JWTALG' 'MEDIUM' 'JWT algorithms list includes HS*/none (algorithm confusion risk)' $app @('*.py') 'algorithms\s*=\s*\[[^\]]*(HS(256|384|512)|none)'
    Scan 'SEC-PY-EXC' 'MEDIUM' 'Raw exception text may reach responses/logs (str(e))' $app @('*.py') 'str\((e|exc|err|ex)\)'
    Scan 'SEC-PY-HASH' 'LOW' 'Weak hash (md5/sha1)' $app @('*.py') 'hashlib\.(md5|sha1)\('
    Scan 'SEC-PY-RANDOM' 'LOW' 'random module used (check it is not used for tokens/codes)' $app @('*.py') '^\s*(import random|from random import)' -Review
    Scan 'SEC-PY-DEBUG' 'MEDIUM' 'debug=True in code' $app @('*.py') 'debug\s*=\s*True'
    Scan 'SEC-PY-DEFPW' 'HIGH' 'Hard-coded SilverBirch default password literal (file:line only)' $Backend @('*.py', '*.md', '*.ps1', '*.json', '*.yml') 'Silver[Bb]irch[0-9]{4}' -NoText -ExcludeRegex '\\(tests|alembic)\\'
    Scan 'SEC-PY-LITCRED' 'MEDIUM' 'Possible hard-coded credentials (review; file:line only)' $app @('*.py') '(?i)(password|secret|api_key|token)\w*\s*[:=]\s*["''][^"''\s]{6,}["'']' -NoText -Review -ExcludeRegex '\\(tests|schemas)\\'
    Scan 'REV-PY-RAWSQL' 'INFO' 'text() raw SQL usages to review for string building' $app @('*.py') '\btext\(' -Review -Max 10
    Scan 'REV-PY-LIMIT' 'INFO' 'Rate-limit decorators found (verify they cover login, MFA, refresh, reset)' $app @('*.py') 'limiter\.limit|@limit\(' -Review -Max 15
    Scan 'REV-PY-MCP' 'INFO' 'must_change_password references (confirm SERVER-side enforcement)' $app @('*.py') 'must_change_password' -Review -NoText -Max 12
    Scan 'REV-PY-TENANT' 'INFO' 'Tenant-context setters (SET LOCAL / set_config / app.current_estate)' $app @('*.py') 'set_config\(|SET\s+LOCAL|current_estate' -Review -Max 12

    $apiPy = Join-Path $app 'api\v1\api.py'
    if (Test-Path $apiPy) {
        $txt = Get-Content $apiPy -Raw
        $pre = @([regex]::Matches($txt, 'prefix\s*=\s*["'']([^"'']+)["'']') | ForEach-Object { $_.Groups[1].Value })
        $dups = @($pre | Group-Object | Where-Object { $_.Count -gt 1 })
        Log ("  api.py router prefixes found: " + $pre.Count)
        if ($dups.Count -gt 0) { Add-Finding 'MEDIUM' 'ARCH-DUPPREFIX' 'Duplicate router prefixes in api.py (route collision)' (($dups | ForEach-Object { "{0} x{1}" -f $_.Name, $_.Count }) -join "`n") }
        else { Log '  ok   no duplicate router prefixes' }
    }

    Log ''
    Log '-- Frontend --'
    Scan 'SEC-JS-EVAL' 'HIGH' 'eval()/new Function()' $src @('*.ts', '*.tsx', '*.js', '*.jsx') '\beval\(|new Function\('
    Scan 'SEC-JS-HTML' 'MEDIUM' 'dangerouslySetInnerHTML / innerHTML (XSS risk)' $src @('*.ts', '*.tsx', '*.js', '*.jsx') 'dangerouslySetInnerHTML|\.innerHTML\s*='
    Scan 'SEC-JS-PUBLIC' 'HIGH' 'NEXT_PUBLIC_ variable that looks like a secret' $src @('*.ts', '*.tsx', '*.js', '*.jsx') 'NEXT_PUBLIC_\w*(SECRET|PASSWORD|PRIVATE|TOKEN|API_KEY)'
    Scan 'SEC-JS-LOG' 'MEDIUM' 'console logging of token/password/secret' $src @('*.ts', '*.tsx') 'console\.(log|debug|info)\(.*(token|password|secret)'
    Scan 'SEC-JS-STORAGE' 'MEDIUM' 'Browser storage usage (tokens must not live here)' $src @('*.ts', '*.tsx') 'localStorage|sessionStorage|indexedDB'
    Scan 'SEC-JS-REDIRECT' 'MEDIUM' 'Possible open redirect (location assigned from query/redirect param)' $src @('*.ts', '*.tsx') 'location(\.href)?\s*=\s*[^;]*(searchParams|redirect|returnUrl|next)'
    Scan 'SEC-JS-HTTP' 'LOW' 'Hard-coded non-local http:// URL' $src @('*.ts', '*.tsx') '["'']http://(?!localhost|127\.0\.0\.1|0\.0\.0\.0)'
    Scan 'REV-JS-TOKENS' 'INFO' 'Files handling access/refresh/mfa tokens (review storage and persistence)' $src @('*.ts', '*.tsx') '(access|refresh|mfa)_?[Tt]oken' -Review -NoText -Max 25
    Scan 'REV-JS-PERSIST' 'INFO' 'Zustand persist/partialize (check mfaToken and tokens are excluded)' $src @('*.ts', '*.tsx') 'persist\(|partialize' -Review -Max 10
    $nc = Get-ChildItem -Path $Frontend -File -Include 'next.config.*' -ErrorAction SilentlyContinue
    foreach ($n in $nc) {
        $t = Get-Content $n.FullName -Raw
        if ($t -match 'ignoreBuildErrors\s*:\s*true|ignoreDuringBuilds\s*:\s*true') { Add-Finding 'HIGH' 'SEC-NEXT-IGNORE' 'next.config ignores TypeScript/ESLint errors during build' (Rel $n.FullName) }
    Log ''
    Log '-- File encoding (invalid UTF-8 breaks Turbopack builds) --'
    $strict = New-Object System.Text.UTF8Encoding($false, $true)
    $badEnc = @(); $boms = @()
    $allSrc = @()
    foreach ($root in @($app, $src, (Join-Path $Backend 'tests'))) {
        if (Test-Path $root) { $allSrc += Get-ChildItem -Path $root -Recurse -File -Include '*.py', '*.ts', '*.tsx', '*.js', '*.jsx', '*.css', '*.json', '*.mjs' -ErrorAction SilentlyContinue | Where-Object { $_.FullName -notmatch $SkipDirs } }
    }
    foreach ($f in $allSrc) {
        $b = [IO.File]::ReadAllBytes($f.FullName)
        if ($b.Length -ge 3 -and $b[0] -eq 0xEF -and $b[1] -eq 0xBB -and $b[2] -eq 0xBF) { $boms += (Rel $f.FullName) }
        try { [void]$strict.GetString($b) } catch { $badEnc += (Rel $f.FullName) }
    }
    Log ("  scanned {0} source files" -f $allSrc.Count)
    if ($badEnc.Count -gt 0) { Add-Finding 'HIGH' 'ENC-INVALID' 'Source files contain invalid UTF-8 bytes (e.g. Windows-1252 dashes)' (($badEnc | Select-Object -First 20) -join "`n") } else { Log '  ok   all source files are valid UTF-8' }
    if ($boms.Count -gt 0) { Add-Finding 'LOW' 'ENC-BOM' 'Source files start with a UTF-8 BOM' (($boms | Select-Object -First 20) -join "`n") }
}
        if ($t -match 'productionBrowserSourceMaps\s*:\s*true') { Add-Finding 'MEDIUM' 'SEC-NEXT-MAPS' 'Production browser source maps enabled' (Rel $n.FullName) }
    }

# ============================================================================= PHASE 3
if (Want 'config') {
    Head 'PHASE 3: CONTAINER, COMPOSE, DOCKERFILE AND CI/CD CONFIG (static)'
    $composeFiles = @(Get-ChildItem -Path $Repo -File -Filter 'docker-compose*.yml' -ErrorAction SilentlyContinue)
    Log ("compose files: " + (($composeFiles | ForEach-Object { $_.Name }) -join ', '))
    foreach ($cf in $composeFiles) {
        $t = Get-Content $cf.FullName -Raw
        $lat = @([regex]::Matches($t, '(?im)^\s*image:\s*(\S+)') | ForEach-Object { $_.Groups[1].Value } | Where-Object { $_ -match ':latest$' -or $_ -notmatch '[:@]' })
        if ($lat.Count -gt 0) { Add-Finding 'MEDIUM' 'CFG-LATEST' ("$($cf.Name): floating image tags") ($lat -join "`n") }
        if ($t -match '(?im)^\s*privileged:\s*true') { Add-Finding 'HIGH' 'CFG-PRIV' "$($cf.Name): privileged container" '' }
        if ($t -match '(?im)network_mode:\s*host') { Add-Finding 'MEDIUM' 'CFG-HOSTNET' "$($cf.Name): host networking" '' }
        $allIf = @([regex]::Matches($t, '(?m)^\s*-\s*["'']?(?!127\.0\.0\.1)(\d{2,5}):(\d{2,5})["'']?\s*$') | ForEach-Object { $_.Value.Trim() })
        $allIf2 = @([regex]::Matches($t, '(?m)^\s*-\s*["'']?0\.0\.0\.0:\d+:\d+') | ForEach-Object { $_.Value.Trim() })
        if (($allIf.Count + $allIf2.Count) -gt 0) { Add-Finding 'MEDIUM' 'CFG-PORTS' "$($cf.Name): ports published without a 127.0.0.1 bind" ((($allIf + $allIf2) | Select-Object -First 12) -join "`n") }
        $def = @(Select-String -Path $cf.FullName -Pattern '\$\{[A-Z0-9_]*(PASSWORD|SECRET|KEY|TOKEN)[A-Z0-9_]*:-' -ErrorAction SilentlyContinue)
        if ($def.Count -gt 0) { Add-Finding 'HIGH' 'CFG-DEFSECRET' "$($cf.Name): secret variables have default fallback values (file:line only)" (($def | ForEach-Object { "{0}:{1}" -f $_.Filename, $_.LineNumber }) -join "`n") }
    }