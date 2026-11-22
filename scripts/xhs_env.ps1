# 启动 Chrome 调试窗口（9222）并检查登录态
# 用法：pwsh -File xhs_env.ps1   （必须用 pwsh 7 跑，UTF-8）
$ErrorActionPreference = 'Continue'

$chrome = 'C:\Program Files\Google\Chrome\Application\chrome.exe'
if (-not (Test-Path -LiteralPath $chrome)) {
    $chrome = "$env:ProgramFiles\Google\Chrome\Application\chrome.exe"
}
if (-not (Test-Path -LiteralPath $chrome)) {
    Write-Output '[NG] 找不到 chrome.exe'
    exit 1
}

$profile = Join-Path $env:LOCALAPPDATA 'Google\Chrome\ayi_debug_profile'
if (-not (Test-Path -LiteralPath $profile)) {
    New-Item -ItemType Directory -Path $profile -Force | Out-Null
}

$already = $false
try {
    $r = Invoke-WebRequest -Uri 'http://127.0.0.1:9222/json/version' -UseBasicParsing -TimeoutSec 3
    $already = $true
    Write-Output ('[OK] 9222 已在运行: ' + ($r.Content | ConvertFrom-Json).Browser)
} catch { }

if (-not $already) {
    Start-Process -FilePath $chrome -ArgumentList @(
        '--remote-debugging-port=9222',
        '--remote-allow-origins=*',
        "--user-data-dir=$profile",
        '--no-first-run',
        '--no-default-browser-check',
        'https://www.xiaohongshu.com'
    ) -WindowStyle Normal
    Start-Sleep -Seconds 7
    try {
        $r = Invoke-WebRequest -Uri 'http://127.0.0.1:9222/json/version' -UseBasicParsing -TimeoutSec 5
        Write-Output ('[OK] 已启动: ' + ($r.Content | ConvertFrom-Json).Browser)
    } catch {
        Write-Output '[NG] 启动失败，检查 Chrome 是否被占用'
        exit 1
    }
}

# 登录态粗检
try {
    $tabs = (Invoke-WebRequest -Uri 'http://127.0.0.1:9222/json/list' -UseBasicParsing -TimeoutSec 5).Content | ConvertFrom-Json
    $xhs = $tabs | Where-Object { $_.url -like '*xiaohongshu.com*' } | Select-Object -First 1
    if ($xhs) { Write-Output ('[OK] 小红书标签页: ' + $xhs.title) }
    else { Write-Output '[!] 没找到小红书标签页，请在调试窗口里打开 https://www.xiaohongshu.com 并登录' }
} catch { }

$os = Get-CimInstance Win32_OperatingSystem
Write-Output ('[i] 可用内存: ' + [math]::Round($os.FreePhysicalMemory / 1MB, 2) + 'GB （建议 >= 1.5GB）')
Write-Output '[i] 采集前记得设 OPENBLAS_NUM_THREADS=1 / OMP_NUM_THREADS=1 / MKL_NUM_THREADS=1'
