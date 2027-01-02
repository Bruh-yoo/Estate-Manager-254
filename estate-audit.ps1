#Requires -Version 5.1
<#
.SYNOPSIS
  Read-only repository inventory for Estate Manager 254.

.DESCRIPTION
  Reports Git metadata, workflow secret names and coverage flags, Compose
  loopback port mappings, and variable names from the checked-in example file.
  It does not read local .env files, expose secret values, install tools, run
  tests, start containers, contact services, or modify repository files.
#>
[CmdletBinding()]
param(
    [string]$Repo = (Get-Location).Path
)

$ErrorActionPreference = 'Stop'
$Repo = (Resolve-Path -LiteralPath $Repo).Path

if (-not (Test-Path -LiteralPath (Join-Path $Repo '.git'))) {
    throw "Not a Git repository: $Repo"
}

Push-Location $Repo
try {
    Write-Output 'Estate Manager 254 — read-only repository inventory'
    Write-Output 'No local environment values or secret contents are read.'
    Write-Output ''

    Write-Output '=== Git ==='
    Write-Output ("Branch: {0}" -f (& git branch --show-current))
    Write-Output ("HEAD: {0}" -f (& git log -1 --format='%H %ci %s'))
    Write-Output 'Status:'
    & git status --short --branch
    Write-Output 'Branches:'
    & git branch -a -vv
    Write-Output 'Untracked paths:'
    $untracked = @(& git ls-files --others --exclude-standard)
    if ($untracked.Count -eq 0) {
        Write-Output '(none)'
    } else {
        $untracked | ForEach-Object { Write-Output $_ }
    }

    Write-Output ''
    Write-Output '=== Workflow metadata ==='
    $workflowDir = Join-Path $Repo '.github\workflows'
    if (Test-Path -LiteralPath $workflowDir) {
        foreach ($workflow in Get-ChildItem -LiteralPath $workflowDir -File -Filter '*.yml') {
            $content = Get-Content -LiteralPath $workflow.FullName -Raw
            $secretNames = @(
                [regex]::Matches($content, '\$\{\{\s*secrets\.([A-Za-z0-9_]+)') |
                    ForEach-Object { $_.Groups[1].Value } |
                    Sort-Object -Unique
            )
            $coverage = @(
                [regex]::Matches($content, '--cov-fail-under=(\d+)') |
                    ForEach-Object { $_.Groups[1].Value } |
                    Sort-Object -Unique
            )
            Write-Output ("{0}: secrets referenced by name: {1}" -f $workflow.Name, ($secretNames -join ', '))
            Write-Output ("{0}: coverage thresholds: {1}" -f $workflow.Name, ($coverage -join ', '))
        }
    } else {
        Write-Output 'No .github/workflows directory found.'
    }

    Write-Output ''
    Write-Output '=== Compose loopback ports ==='
    $composeFiles = @(Get-ChildItem -LiteralPath $Repo -File -Filter 'docker-compose*.yml')
    foreach ($composeFile in $composeFiles) {
        $portLines = @(
            Select-String -LiteralPath $composeFile.FullName `
                -Pattern '^\s*-\s*["'']?127\.0\.0\.1:\d+:\d+'
        )
        Write-Output ("{0}: {1} loopback mapping(s)" -f $composeFile.Name, $portLines.Count)
        foreach ($portLine in $portLines) {
            Write-Output ("  line {0}: {1}" -f $portLine.LineNumber, $portLine.Line.Trim())
        }
    }

    Write-Output ''
    Write-Output '=== Example variable names ==='
    $examplePath = Join-Path $Repo '.env.example'
    if (Test-Path -LiteralPath $examplePath) {
        $variableNames = @(
            Get-Content -LiteralPath $examplePath |
                ForEach-Object {
                    if ($_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=') {
                        $Matches[1]
                    }
                } |
                Sort-Object -Unique
        )
        $variableNames | ForEach-Object { Write-Output $_ }
    } else {
        Write-Output 'No root .env.example file found.'
    }
} finally {
    Pop-Location
}
