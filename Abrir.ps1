param([switch]$Components, [string]$SetupPlan)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
Add-Type -AssemblyName System.Windows.Forms
function Invoke-Native([string]$Failure, [scriptblock]$Command) {
    # Windows PowerShell only records an external program in the transcript when its output passes through the host.
    $global:LASTEXITCODE=0
    $previous=$ErrorActionPreference
    $ErrorActionPreference='Continue'
    try { & $Command 2>&1 | ForEach-Object { Write-Host "$_" } }
    finally { $ErrorActionPreference=$previous }
    if($LASTEXITCODE -ne 0){throw $Failure}
}
$setupLock=$null
try {
    if($SetupPlan){
        $logs=Join-Path $PSScriptRoot 'dados/logs'
        New-Item -ItemType Directory -Force -Path $logs | Out-Null
        Start-Transcript -Path (Join-Path $logs 'setup.log') -Append | Out-Null
        # Python and uv write UTF-8; without this the transcript decodes them with the console code page.
        try{[Console]::OutputEncoding=[Text.Encoding]::UTF8}catch{}
    }
    $env:PYTHONUTF8='1'
    $env:PYTHONDONTWRITEBYTECODE='1'
    $venv=Join-Path $PSScriptRoot 'componentes/interface'
    $python=Join-Path $venv 'Scripts/pythonw.exe'
    $ready=Join-Path $venv '.interface-pronta'
    if(!(Test-Path -LiteralPath $ready) -or !(Test-Path -LiteralPath $python)){$python=$null}
    $configPath=Join-Path $PSScriptRoot 'dados/componentes.json'
    if(!$python -and (Test-Path -LiteralPath $configPath -PathType Leaf)){
        $saved=(Get-Content -LiteralPath $configPath -Raw -Encoding UTF8 | ConvertFrom-Json).python_interface
        if($saved -and $saved -match '^[A-Za-z]:[\\/]' -and [IO.Path]::GetFileName($saved) -eq 'pythonw.exe' -and (Test-Path -LiteralPath $saved -PathType Leaf)){
            $python=$saved
        }
    }
    if(!$python){
        # Two launches during the first setup would write to the same Python environment.
        $setupLock=New-Object System.Threading.Mutex($false,'Local\HydraTrainStudio-Setup')
        try {$acquired=$setupLock.WaitOne(0)} catch [System.Threading.AbandonedMutexException] {$acquired=$true}
        if(!$acquired){
            $setupLock=$null
            if($SetupPlan){throw 'Another HydraTrainStudio setup is already running.'}
            [Windows.Forms.MessageBox]::Show("A preparacao do Python ja esta em andamento. O HydraTrainStudio abrira quando ela terminar.","HydraTrainStudio")|Out-Null
            exit 0
        }
        if(!$SetupPlan){
        $reply=[Windows.Forms.MessageBox]::Show("Instalar o Python 3.12 e as bibliotecas da interface nesta pasta? Download estimado de 100 a 250 MB. Os modelos sao selecionados separadamente.","HydraTrainer",[Windows.Forms.MessageBoxButtons]::YesNo)
        if($reply -ne 'Yes'){$setupLock.ReleaseMutex();exit 0}
        }
        $cache=Join-Path $PSScriptRoot 'dados\downloads'
        $tools=Join-Path $PSScriptRoot 'componentes\uv'
        New-Item -ItemType Directory -Force -Path $cache,$tools | Out-Null
        $uv=(Get-Command uv.exe -ErrorAction SilentlyContinue).Source
        if(!$uv){
            $uv=Join-Path $tools 'uv.exe'
            if(!(Test-Path $uv)){
                $assets=Get-Content (Join-Path $PSScriptRoot 'app\arquivos.json') -Raw -Encoding utf8 | ConvertFrom-Json
                $asset=$assets | Where-Object name -eq 'uv-x86_64-pc-windows-msvc.zip'
                $archive=Join-Path $cache $asset.name
                Invoke-Native 'Could not download uv.' { & (Join-Path ([Environment]::SystemDirectory) curl.exe) -fLsS --proto "=https" --proto-redir "=https" --retry 4 -o $archive $asset.url }
                if((Get-FileHash $archive -Algorithm SHA256).Hash -ne $asset.sha){throw "Could not verify the uv download."}
                Expand-Archive -LiteralPath $archive -DestinationPath $tools -Force
                $uv=(Get-ChildItem $tools -Recurse -Filter uv.exe -File | Select-Object -First 1).FullName
            }
        }
        $env:UV_CACHE_DIR=Join-Path $PSScriptRoot 'dados\cache\uv'
        $env:UV_PYTHON_INSTALL_DIR=Join-Path $PSScriptRoot 'componentes\python'
        $venv=Join-Path $PSScriptRoot 'componentes\interface'
        # A retry after an interrupted setup reuses the environment, so each step checks only its own exit code.
        if(!(Test-Path (Join-Path $venv "Scripts/python.exe"))){
            Invoke-Native 'Could not prepare Python 3.12.' { & $uv venv $venv --python 3.12 --managed-python }
        }
        $console=Join-Path $venv 'Scripts\python.exe'
        Invoke-Native 'Could not install the interface dependencies.' { & $uv pip install --python $console 'av==17.1.0' 'numpy==2.5.4' 'pillow==13.0.0' 'requests==2.34.2' 'psutil>=7,<8' 'nvidia-ml-py==13.595.45' 'pyyaml>=6,<7' }
        New-Item -ItemType File -Force $ready | Out-Null
        $python=Join-Path $venv 'Scripts\pythonw.exe'
        $setupLock.ReleaseMutex()
        $setupLock=$null
    }
    if($SetupPlan){
        $console=Join-Path (Split-Path -Parent $python) 'python.exe'
        Invoke-Native 'Could not prepare the selected components.' { & $console -B -u (Join-Path $PSScriptRoot 'app/setup_components.py') $SetupPlan }
        Stop-Transcript | Out-Null
        exit 0
    }
    $script=if($Components){'app\componentes.py'}else{'app\inicio.py'}
    $log=Join-Path $PSScriptRoot 'dados\logs\inicializacao.log'
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $log) | Out-Null
    Start-Process -FilePath $python -ArgumentList @('-X','utf8',('-'+'B'),('"'+(Join-Path $PSScriptRoot $script)+'"')) -WorkingDirectory $PSScriptRoot -WindowStyle Normal
} catch {
    if($setupLock){try{$setupLock.ReleaseMutex()}catch{}}
    if($SetupPlan){Write-Host $_.Exception.Message;try{Stop-Transcript | Out-Null}catch{};exit 1}
    [Windows.Forms.MessageBox]::Show($_.Exception.Message,'HydraTrainer')|Out-Null
    exit 1
}


