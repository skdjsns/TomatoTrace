# PowerShell 7 / Windows. Only manages processes created by this launcher.
[CmdletBinding()]
param([ValidateSet('Start','Stop','Check')][string]$Action='Check',
    [string]$Runtime=(Join-Path $env:LOCALAPPDATA 'TomatoTrace-BIO3514-v130-Demo'),
    [ValidateRange(1024,65535)][int]$DbPort=55438,
    [ValidateRange(1024,65535)][int]$ApiPort=8000,
    [ValidateRange(1024,65535)][int]$WebPort=8080,
    [string]$PythonExe='python.exe', [switch]$NoBrowser)
$ErrorActionPreference='Stop'
$source=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$Runtime=[IO.Path]::GetFullPath($Runtime)
$gateway=Join-Path $Runtime 'web'
$stateFile=Join-Path $Runtime 'demo.json'
$passFile=Join-Path $Runtime 'database.dpapi'
$pgScript=Join-Path $PSScriptRoot 'postgres_dev.ps1'
$log=Join-Path $Runtime 'logs'
$cluster=Join-Path $Runtime 'cluster'
$pgPid=Join-Path $cluster 'postgres/postmaster.pid'
$state=if(Test-Path -LiteralPath $stateFile){Get-Content $stateFile -Raw -Encoding UTF8|ConvertFrom-Json}
if($state -and ($state.source -ne $source -or $state.scope -ne 'tt130')){throw '其他目录正在使用此运行环境，请从原目录停止。'}
function Read-Owner([int]$Number,[string]$Exe,[string]$Stamp,[string]$Needle) {
    if($Number -le 0){return $false}
    $proc=Get-CimInstance Win32_Process -Filter "ProcessId = $Number"
    if(!$proc){return $false}
    if($proc.ExecutablePath -ne $Exe -or $proc.CreationDate.Ticks.ToString() -ne $Stamp -or !$proc.CommandLine.Contains($Needle)){throw '进程标识已变化，拒绝干预。'}
    return $true
}
function Stop-Owned($s) {
    if($s.proxy -and (Read-Owner $s.proxy $s.nginx $s.proxyStart 'conf/tt-demo.conf')) {
        $master=[int](Get-Content (Join-Path $gateway 'logs/nginx.pid'))
        if($master -ne $s.proxy){throw '代理进程标识不匹配。'}
        Push-Location $gateway
        try {& $s.nginx -p ./ -c conf/tt-demo.conf -s quit; if($LASTEXITCODE){throw 'Nginx 退出请求失败'}} finally { Pop-Location }
        Wait-Process -Id $master -Timeout 12 -ErrorAction SilentlyContinue
        if(Get-Process -Id $master -ErrorAction SilentlyContinue){throw '等待代理退出后重试。'}
    }
    if($s.api -and (Read-Owner $s.api $s.python $s.apiStart "--listen=127.0.0.1:$($s.apiPort)")) {
        Stop-Process -Id $s.api -ErrorAction Stop
        Wait-Process -Id $s.api -Timeout 10 -ErrorAction SilentlyContinue
    }
    if($s.database -and (Test-Path -LiteralPath $pgPid)){
        & $pgScript -Action Stop -DataRoot $cluster -PgBin $s.pgBin -Port $s.dbPort
    }
    if(Test-Path -LiteralPath $stateFile){Remove-Item -LiteralPath $stateFile}
}
if($Action -eq 'Stop'){
    if($state){Stop-Owned $state;Write-Host '演示服务已停止，数据库和日志保留。'} else {Write-Host '没有本工具启动的服务。'}
    return
}
if($state -and $Action -eq 'Start'){
    if((Read-Owner $state.api $state.python $state.apiStart "--listen=127.0.0.1:$($state.apiPort)") -and (Read-Owner $state.proxy $state.nginx $state.proxyStart 'conf/tt-demo.conf')){
        $address="http://127.0.0.1:$($state.webPort)"
        if((Invoke-RestMethod "$address/api/v1/health" -TimeoutSec 4).database -eq 'ok'){
            Write-Host "已在运行 $address";if(!$NoBrowser){Start-Process -FilePath $address -WindowStyle Hidden};return
        }
    }
    throw '上次演示异常中断，请先运行 stop.cmd。'
}
function Tool([string]$Name){$tool=Get-Command $Name -CommandType Application -ErrorAction SilentlyContinue|Select-Object -First 1;if(!$tool){throw "缺少 $Name，请先按 README 安装并加入 PATH。"};return $tool.Source}
if($PythonExe -eq 'python.exe'){
    $standard=Join-Path $env:LOCALAPPDATA 'Programs/Python/Python313/python.exe'
    if(Test-Path -LiteralPath $standard){$PythonExe=$standard}
}
$python=Tool $PythonExe;$npm=Tool 'npm.cmd';$node=Tool 'node.exe';$defaultPg=Join-Path $env:ProgramFiles 'PostgreSQL/18/bin'
if(Test-Path (Join-Path $defaultPg 'pg_ctl.exe')){$pgBin=$defaultPg}else{$pgBin=Split-Path -Parent (Tool 'pg_ctl.exe')}
$nginx=(Get-Command nginx.exe -ErrorAction SilentlyContinue | Select-Object -First 1).Source
if(!$nginx){$nginx=(Get-ChildItem -Path (Join-Path $env:LOCALAPPDATA 'Microsoft/WinGet/Packages/nginxinc.nginx*') -Filter 'nginx.exe' -File -Recurse -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 1).FullName}
if(!$nginx){throw '找不到 Nginx，请将 nginx.exe 目录加入 PATH。'}
foreach($n in 'postgres.exe','psql.exe','initdb.exe','createdb.exe','pg_dump.exe','pg_restore.exe'){if(!(Test-Path -LiteralPath (Join-Path $pgBin $n))){throw "缺少 $n"}}
if(@(@($ApiPort,$WebPort,$DbPort)|Sort-Object -Unique).Count -ne 3){throw '三个端口必须不同。'}
$env:PYTHONDONTWRITEBYTECODE='1';$env:PYTHONUTF8='1'

Push-Location $source
try {
    & $python -B -c 'import sys, flask, flask_restful, psycopg, requests, jwt, fastmcp, waitress, PIL, yaml; print(sys.executable,sys.version.split()[0])'
    if($LASTEXITCODE){throw 'Python 依赖不全，请运行 python -m pip install -r backend/requirements.txt'}
    & $node --version; & $npm --version; & $nginx -v; & (Join-Path $pgBin 'postgres.exe') --version
    $busy=@([Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners()|Where-Object {$_.Port -in @($DbPort,$WebPort,$ApiPort)}|ForEach-Object {$_.Port}|Sort-Object -Unique)
    if($Action -eq 'Check' -and $state){Write-Host "已有演示实例： http://127.0.0.1:$($state.webPort)";return}
    if($busy.Count){throw "端口被占用：$busy。请检查占用程序或通过参数指定其他端口。"}
    if(Test-Path -LiteralPath $pgPid){throw '该集群已在运行或存在未处理的状态，请检查 postgres.log。'}
    if(!(Test-Path -LiteralPath 'frontend/node_modules/.bin/vite.cmd')){Write-Host '首次启动将使用 npm ci 安装锁定的前端依赖。'}
    if($Action -eq 'Check'){Write-Host '环境检查通过。';return}
    if(!(Test-Path -LiteralPath 'frontend/node_modules/.bin/vite.cmd')){
        if(Test-Path 'frontend/node_modules'){throw '检测到不完整的 node_modules；为避免覆盖，请在新解压目录中运行。'}
        & $npm --prefix frontend ci --prefer-offline --no-audit --no-fund
        if($LASTEXITCODE){throw '前端依赖安装失败。'}
    }
    & $npm --prefix frontend run build
    if($LASTEXITCODE){throw '前端构建失败。'}
    if((Test-Path -LiteralPath $Runtime) -and !(Test-Path -LiteralPath $passFile)){throw '运行目录非本工具创建，拒绝覆盖，请指定其他空路径。'}
    foreach($dir in @($log,"$gateway/logs","$gateway/conf","$gateway/frontend","$gateway/tmp/nginx/client-body","$gateway/tmp/nginx/proxy","$gateway/tmp/nginx/fastcgi","$gateway/tmp/nginx/uwsgi","$gateway/tmp/nginx/scgi")){[void][IO.Directory]::CreateDirectory($dir)}
    if(!(Test-Path -LiteralPath $passFile)){
        $secret=ConvertTo-SecureString ([guid]::NewGuid().ToString('N')) -AsPlainText -Force
        ConvertFrom-SecureString $secret|Set-Content -LiteralPath $passFile -Encoding ascii
    }
    $secure=ConvertTo-SecureString (Get-Content -LiteralPath $passFile -Raw).Trim()
    $env:PGPASSWORD=[Net.NetworkCredential]::new('tomato_dev',$secure).Password
    $env:JWT_SECRET=[guid]::NewGuid().ToString('N')+[guid]::NewGuid().ToString('N')
    $env:API_BASE_URL="http://127.0.0.1:$ApiPort/api/v1"
    $config=(Get-Content deployment/nginx-local.conf -Raw).Replace('127.0.0.1:8000',"127.0.0.1:$ApiPort").Replace('127.0.0.1:8080',"127.0.0.1:$WebPort")
    Set-Content -LiteralPath "$gateway/conf/tt-demo.conf" -Value $config -Encoding ascii
    Copy-Item -LiteralPath 'frontend/dist' -Destination "$gateway/frontend" -Recurse -Force
    Push-Location $gateway
    try{& $nginx -t -p ./ -c conf/tt-demo.conf;if($LASTEXITCODE){throw 'Nginx 配置错误。'}}finally{Pop-Location}
    $state=[ordered]@{source=$source;scope='tt130';python=$python;nginx=$nginx;pgBin=$pgBin;apiPort=$ApiPort;webPort=$WebPort;dbPort=$DbPort;database=$true;api=0;proxy=0}
    function Save-State {$state|ConvertTo-Json|Set-Content -LiteralPath $stateFile -Encoding utf8}
    function Wait-Web([string]$Url,$Child){
        for($i=0;$i -lt 55;$i++){
            if($Child.HasExited){throw "服务启动失败，请查看 $log 和 $gateway/logs"}
            try{if((Invoke-RestMethod "$Url/api/v1/health" -TimeoutSec 2 -NoProxy).database -eq 'ok'){return}}catch{}
            Start-Sleep -Milliseconds 600
        }
        throw "健康检查超时：$Url"
    }
    try{
        Save-State
        & $pgScript -Action Start -DataRoot $cluster -Port $DbPort -PgBin $pgBin
        $seeded=Join-Path $cluster 'seeded-v130'
        if(!(Test-Path -LiteralPath $seeded)){
            & $python -B scripts/init_db.py
            if($LASTEXITCODE){throw '初始化失败。'}
            Set-Content -LiteralPath $seeded -Value 'v1.3.0'
        }
        $api=Start-Process -FilePath $python -ArgumentList @('-B','-m','waitress',"--listen=127.0.0.1:$ApiPort",'--threads=8','backend.wsgi:app') -WorkingDirectory $source -WindowStyle Hidden -RedirectStandardError "$log/waitress-error.log" -RedirectStandardOutput "$log/waitress.log" -PassThru
        $state.api=$api.Id;$state.apiStart=(Get-CimInstance Win32_Process -Filter "ProcessId=$($api.Id)").CreationDate.Ticks.ToString();Save-State
        Wait-Web "http://127.0.0.1:$ApiPort" $api
        $proxy=Start-Process -FilePath $nginx -ArgumentList @('-p','./','-c','conf/tt-demo.conf') -WorkingDirectory $gateway -WindowStyle Hidden -PassThru
        $state.proxy=$proxy.Id;$state.proxyStart=(Get-CimInstance Win32_Process -Filter "ProcessId=$($proxy.Id)").CreationDate.Ticks.ToString();Save-State
        $address="http://127.0.0.1:$WebPort";Wait-Web $address $proxy
        Write-Host "本机部署成功 $address"
    } catch {Stop-Owned $state;throw}
    if(!$NoBrowser){Start-Process -FilePath $address -WindowStyle Hidden}
} finally {Pop-Location}
