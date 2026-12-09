New-Item -ItemType Directory -Force -Path "backups" | Out-Null
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$file = "backups\tripsphere-$stamp.dump"

docker compose --profile core exec -T postgres pg_dump -U tripsphere_user -d tripsphere -Fc > $file
$hash = (Get-FileHash -Path $file -Algorithm SHA256).Hash
Set-Content -Path "$file.sha256" -Value $hash -Encoding ascii
Write-Host "Backup created: $file (SHA256: $hash)"