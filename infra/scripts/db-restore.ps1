param([Parameter(Mandatory=$true)][string]$DumpFile)

$expected = (Get-Content "$DumpFile.sha256").Trim()
$actual = (Get-FileHash -Path $DumpFile -Algorithm SHA256).Hash

if ($expected -ne $actual) {
    throw "Checksum mismatch! Restore aborted."
}

Get-Content -Path $DumpFile -Raw -Encoding Byte | docker compose --profile core exec -T postgres pg_restore -U tripsphere_user -d tripsphere --clean --if-exists
Write-Host "Database restored cleanly from $DumpFile"