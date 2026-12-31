# Loads the secrets of the test environment into Secret Manager. A person runs it,
# once, from the repository root:  .\infra\set-secrets.ps1 -Project <project id>
#
# The values go from .env (or from the keyboard) to Google. Nothing is printed.
# The two secrets of the app are new random values: they differ from the local ones.
param([Parameter(Mandatory)][string]$Project)

$ErrorActionPreference = "Stop"

function Get-DotEnv([string]$Name) {
    # The last definition wins, as when the file is loaded.
    $line = Get-Content -Path ".env" -Encoding UTF8 |
        Where-Object { $_ -match "^\s*$Name\s*=" } | Select-Object -Last 1
    $value = if ($line) { ($line -split "=", 2)[1].Trim().Trim('"').Trim("'") } else { "" }
    if (-not $value) { throw "$Name is missing in .env" }
    return $value
}

function New-RandomSecret {
    $bytes = New-Object byte[] 32
    [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    return -join ($bytes | ForEach-Object { $_.ToString("x2") })
}

function Set-Secret([string]$Name, [string]$Value) {
    # Through a file, because a pipe would add a line break to the secret.
    $file = New-TemporaryFile
    try {
        [IO.File]::WriteAllText($file.FullName, $Value, (New-Object Text.UTF8Encoding($false)))
        gcloud secrets versions add $Name --project $Project --data-file $file.FullName --quiet
        if ($LASTEXITCODE -ne 0) { throw "Could not save $Name" }
    }
    finally { Remove-Item $file.FullName -Force }
}

$typed = Read-Host "Password for the test site (12 characters or more)" -AsSecureString
$password = (New-Object Net.NetworkCredential("", $typed)).Password
if ($password.Length -lt 12) { throw "Too short" }

$database = Get-DotEnv "DATABASE_URL_NEON"
$google = Get-DotEnv "GOOGLE_CLIENT_SECRET"
$resend = Get-DotEnv "RESEND_API_KEY"
$taloId = Get-DotEnv "TALO_CLIENT_ID"
$taloSecret = Get-DotEnv "TALO_CLIENT_SECRET"

Set-Secret "DATABASE_URL" $database
Set-Secret "GOOGLE_CLIENT_SECRET" $google
Set-Secret "RESEND_API_KEY" $resend
Set-Secret "TALO_CLIENT_ID" $taloId
Set-Secret "TALO_CLIENT_SECRET" $taloSecret
Set-Secret "SITE_ACCESS_PASSWORD" $password
Set-Secret "INTERNAL_API_TOKEN" (New-RandomSecret)
Set-Secret "SESSION_SECRET" (New-RandomSecret)
