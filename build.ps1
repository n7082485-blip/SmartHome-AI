$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot

Write-Host "[1/4] 正在选择 Python 环境..." -ForegroundColor Cyan
$projectPython = Join-Path $PSScriptRoot "v1\Scripts\python.exe"
if (Test-Path -LiteralPath $projectPython) {
    $python = $projectPython
} else {
    $python = "python"
}

& $python --version
if ($LASTEXITCODE -ne 0) {
    throw "找不到可用的 Python。请先安装 Python 3.10，并勾选 Add Python to PATH。"
}

Write-Host "[2/4] 正在一次性安装/补齐全部依赖..." -ForegroundColor Cyan
& $python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "pip 更新失败。" }

& $python -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw "项目依赖安装失败。" }

Write-Host "[3/4] 正在验证 PySide6、OpenCV、MediaPipe、NumPy 和 Pillow..." -ForegroundColor Cyan
& $python -c "import PySide6, cv2, mediapipe, numpy, PIL; print('全部依赖验证成功')"
if ($LASTEXITCODE -ne 0) {
    throw "依赖验证失败，请保留本窗口中的具体报错。"
}

$runningApp = Get-Process -Name "SmartHomeAI" -ErrorAction SilentlyContinue
if ($runningApp) {
    throw "SmartHomeAI.exe 仍在运行。请在任务管理器结束它，然后重新执行本脚本。"
}

Write-Host "[4/4] 正在生成 Windows 应用..." -ForegroundColor Cyan
& $python -m PyInstaller `
    --noconfirm `
    --clean `
    --windowed `
    --name "SmartHomeAI" `
    --add-data "assets;assets" `
    --collect-all PySide6 `
    --collect-all cv2 `
    --collect-all mediapipe `
    --hidden-import cv2 `
    --hidden-import PIL `
    main.py

if ($LASTEXITCODE -ne 0) {
    throw "应用打包失败，请保留本窗口中的具体报错。"
}

$exePath = Join-Path $PSScriptRoot "dist\SmartHomeAI\SmartHomeAI.exe"
if (-not (Test-Path -LiteralPath $exePath)) {
    throw "打包命令结束，但没有找到 SmartHomeAI.exe。"
}

Write-Host "" 
Write-Host "打包成功！" -ForegroundColor Green
Write-Host "程序位置：$exePath" -ForegroundColor Green
Write-Host "请复制整个 dist\SmartHomeAI 文件夹，不要只复制 exe。" -ForegroundColor Yellow
