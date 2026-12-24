param(
    [Parameter(Mandatory = $false)]
    [string]$VersionLabel = "v3",

    [Parameter(Mandatory = $false)]
    [string]$AppName = "agritrace-api",

    [Parameter(Mandatory = $false)]
    [string]$EnvName = "agritrace-api-env",

    [Parameter(Mandatory = $false)]
    [string]$Bucket = "agritrace-docs-24110341-24110231-us-east-1",

    [Parameter(Mandatory = $false)]
    [string]$Region = "us-east-1",

    [switch]$PackageOnly
)

$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
$AppDir = Join-Path $RepoRoot "app"
$ZipPath = Join-Path $RepoRoot "agritrace-app.zip"
$S3Key = "deployments/agritrace-app-$VersionLabel.zip"

if (-not (Test-Path $AppDir)) {
    throw "Khong tim thay thu muc app tai: $AppDir"
}

Write-Host "[1/4] Dong goi thu muc app/ chuan Linux (/) -> $ZipPath ..." -ForegroundColor Cyan

$PythonCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $PythonCmd) {
    throw "Khong tim thay 'python' trong PATH. Hay cai Python hoac kich hoat .venv truoc."
}

$PyScript = @'
import os, sys, zipfile

app_dir = sys.argv[1]
zip_path = sys.argv[2]
base_files = ["main.py", "db.py", "aws_helpers.py", "Procfile", "requirements.txt"]

with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
    for fname in base_files:
        full_path = os.path.join(app_dir, fname)
        if not os.path.isfile(full_path):
            raise FileNotFoundError(f"Thieu file bat buoc: {full_path}")
        zf.write(full_path, fname)

    routers_dir = os.path.join(app_dir, "routers")
    if os.path.isdir(routers_dir):
        for root, _, files in os.walk(routers_dir):
            if "__pycache__" in root:
                continue
            for fn in files:
                if fn.endswith(".pyc"):
                    continue
                full_path = os.path.join(root, fn)
                rel_path = os.path.relpath(full_path, app_dir).replace(os.sep, "/")
                zf.write(full_path, rel_path)

print("Packaged:", zip_path)
'@

$TempPy = Join-Path ([System.IO.Path]::GetTempPath()) "package_eb_app.py"
$PyScript | Out-File -Encoding utf8 $TempPy
try {
    & python $TempPy $AppDir $ZipPath
    if ($LASTEXITCODE -ne 0) {
        throw "Dong goi zip that bai."
    }
} finally {
    Remove-Item $TempPy -ErrorAction SilentlyContinue
}

if ($PackageOnly) {
    Write-Host ""
    Write-Host "Da dong goi xong (PackageOnly): $ZipPath" -ForegroundColor Green
    Write-Host "Upload file nay len AWS CloudShell (Actions -> Upload file) roi chay:" -ForegroundColor Yellow
    Write-Host "  aws s3 cp ~/agritrace-app.zip s3://$Bucket/$S3Key"
    Write-Host "  aws elasticbeanstalk create-application-version --application-name $AppName --version-label $VersionLabel --source-bundle S3Bucket=$Bucket,S3Key=$S3Key --region $Region"
    Write-Host "  aws elasticbeanstalk update-environment --environment-name $EnvName --version-label $VersionLabel --region $Region"
    exit 0
}

$AwsCmd = Get-Command aws -ErrorAction SilentlyContinue
if (-not $AwsCmd) {
    Write-Warning "May ban chua cai AWS CLI. Dung che do -PackageOnly de dong goi roi upload len AWS CloudShell:"
    Write-Host "  .\scripts\deploy_eb.ps1 -VersionLabel $VersionLabel -PackageOnly" -ForegroundColor Yellow
    exit 1
}

Write-Host "[2/4] Kiem tra AWS credentials ..." -ForegroundColor Cyan
& aws sts get-caller-identity --region $Region --no-cli-pager
if ($LASTEXITCODE -ne 0) {
    throw "Chua co AWS credentials hop le. Hay nap khoa tam Learner Lab hoac chay voi -PackageOnly."
}

Write-Host "[3/4] Upload bundle len s3://$Bucket/$S3Key ..." -ForegroundColor Cyan
& aws s3 cp $ZipPath "s3://$Bucket/$S3Key" --region $Region
if ($LASTEXITCODE -ne 0) { throw "Upload S3 that bai." }

Write-Host "[4/4] Tao version $VersionLabel va cap nhat $EnvName ..." -ForegroundColor Cyan
& aws elasticbeanstalk create-application-version `
    --application-name $AppName `
    --version-label $VersionLabel `
    --source-bundle "S3Bucket=$Bucket,S3Key=$S3Key" `
    --region $Region `
    --no-cli-pager
if ($LASTEXITCODE -ne 0) { throw "Tao Application Version that bai." }

& aws elasticbeanstalk update-environment `
    --environment-name $EnvName `
    --version-label $VersionLabel `
    --region $Region `
    --no-cli-pager
if ($LASTEXITCODE -ne 0) { throw "Update Environment that bai." }

Remove-Item $ZipPath -ErrorAction SilentlyContinue

Write-Host ""
Write-Host "Da gui yeu cau deploy $VersionLabel len $EnvName! Doi 2-3 phut roi kiem tra:" -ForegroundColor Green
Write-Host "  aws elasticbeanstalk describe-environments --environment-names $EnvName --region $Region --no-cli-pager --query `"Environments[0].{Version:VersionLabel,Status:Status,Health:Health,URL:CNAME}`""
