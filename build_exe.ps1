param(
  [string]$venvDir = ".venv",
  [string]$script = "batch_remove_windows.py",
  [string]$exeName = "batch_remove_windows"
)

# 创建虚拟环境并安装依赖
python -m venv $venvDir
& .\$venvDir\Scripts\Activate.ps1
pip install --upgrade pip
pip install rembg pillow tqdm pyinstaller

# 打包为单文件 exe
& .\$venvDir\Scripts\Activate.ps1
pyinstaller --onefile --console --name $exeName $script

Write-Host "完成，exe 在 ./dist/$exeName.exe"
