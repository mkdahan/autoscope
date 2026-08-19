param(
  [switch]$ApiOnly,
  [switch]$WebOnly
)

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

function Initialize-ConsoleHebrew {
  # Windows Terminal handles UTF-8 + RTL. Classic conhost with code page 65001
  # prints Hebrew reversed; cmd.exe may also treat a Hebrew letter as a command.
  if ($env:WT_SESSION) {
    $utf8 = New-Object System.Text.UTF8Encoding $false
    [Console]::OutputEncoding = $utf8
    [Console]::InputEncoding = $utf8
    $script:OutputEncoding = $utf8
    return
  }
  try {
    cmd /c "chcp 1255 >nul"
    $heb = [System.Text.Encoding]::GetEncoding(1255)
    [Console]::OutputEncoding = $heb
    [Console]::InputEncoding = $heb
    $script:OutputEncoding = $heb
  } catch {
    [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
  }
}

# Prefer Windows Terminal so Hebrew is not mirrored. Skip if already inside it.
if (-not $env:WT_SESSION -and -not $env:AUTOSCOPE_SKIP_WT) {
  $wtCmd = Get-Command wt.exe -ErrorAction SilentlyContinue
  if ($wtCmd) {
    $extra = @()
    if ($ApiOnly) { $extra += "-ApiOnly" }
    if ($WebOnly) { $extra += "-WebOnly" }
    $arg = "-d `"$PSScriptRoot`" -- powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`""
    if ($extra.Count) { $arg += " " + ($extra -join " ") }
    Start-Process -FilePath $wtCmd.Source -ArgumentList $arg
    exit 0
  }
}

try {
  Initialize-ConsoleHebrew
} catch { }

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"
$Requirements = Join-Path $Backend "requirements.txt"
$Runtime = Join-Path $env:LOCALAPPDATA "Autoscope\runtime"
$DeveloperEmail = "mkdahan@gmail.com"
$PythonMinMajor = 3
$PythonMinMinor = 10

function Write-Step([string]$text) {
  Write-Host ""
  Write-Host "==> $text" -ForegroundColor Cyan
}

function Refresh-Path {
  $machine = [Environment]::GetEnvironmentVariable("Path", "Machine")
  $user = [Environment]::GetEnvironmentVariable("Path", "User")
  $extra = @(
    (Join-Path $env:LOCALAPPDATA "Programs\Python\Launcher"),
    (Join-Path $env:LOCALAPPDATA "Autoscope\runtime\node")
  )
  Get-ChildItem -Path (Join-Path $env:LOCALAPPDATA "Programs\Python") -Directory -ErrorAction SilentlyContinue | ForEach-Object {
    $extra += $_.FullName
    $extra += (Join-Path $_.FullName "Scripts")
  }
  $parts = @($machine, $user, $env:Path) + $extra | Where-Object { $_ }
  $env:Path = (($parts -join ";") -split ";" | Where-Object { $_ } | Select-Object -Unique) -join ";"
}

function Test-Port([int]$Port) {
  $client = New-Object System.Net.Sockets.TcpClient
  try {
    $iar = $client.BeginConnect("127.0.0.1", $Port, $null, $null)
    $ok = $iar.AsyncWaitHandle.WaitOne(700, $false)
    if (-not $ok) { return $false }
    $client.EndConnect($iar)
    return $true
  } catch {
    return $false
  } finally {
    $client.Close()
  }
}

function Fail-WithHelp {
  param([string]$Message, [System.Management.Automation.ErrorRecord]$Err)
  $detail = if ($Err) { $Err.ToString() + "`n" + $Err.ScriptStackTrace } else { "" }
  $repair = @"
אתה מהנדס שמתקן את הפעלת אוטוסקופ במחשב Windows.
המשתמש מריץ run-autoscope.bat שאמור להתקין Python 3.10+, Node.js LTS, חבילות pip/npm, ואז לפתוח http://localhost:5173.

שגיאה:
$Message

פירוט:
$detail

מערכת: $([Environment]::OSVersion.VersionString)
ארכיטקטורה: $([Runtime.InteropServices.RuntimeInformation]::OSArchitecture)

תן צעדים קונקרטיים: winget / מתקין Python שקט / Node portable ב-%LOCALAPPDATA%\Autoscope\runtime\node.
אל תמציא נתיבים. מייל המפתח: $DeveloperEmail
"@
  Write-Host ""
  Write-Host "ההפעלה נכשלה: $Message" -ForegroundColor Red
  if ($detail) { Write-Host $detail -ForegroundColor DarkRed }
  Write-Host ""
  Write-Host "אפשר להעתיק את פרומפט התיקון ולשלוח ל-ChatGPT/Claude, או לפנות למפתח:" -ForegroundColor Yellow
  Write-Host "  $DeveloperEmail"
  try { Set-Clipboard -Value $repair } catch { }
  $subject = [Uri]::EscapeDataString("[אוטוסקופ] כשל בהפעלה")
  $body = [Uri]::EscapeDataString($repair.Substring(0, [Math]::Min(1800, $repair.Length)))
  Write-Host "  mailto:$DeveloperEmail?subject=$subject"
  Write-Host ""
  Write-Host "----- פרומפט תיקון ל-LLM -----" -ForegroundColor Yellow
  Write-Host $repair
  Write-Host ""
  Write-Host "פרומפט התיקון הועתק ללוח אם אפשר. לשליחה ידנית: mailto:$DeveloperEmail"
  exit 1
}

function Get-OsPythonSuffix {
  switch ([Runtime.InteropServices.RuntimeInformation]::OSArchitecture) {
    "Arm64" { "-arm64" }
    "X86" { "" }
    default { "-amd64" }
  }
}

function Get-OsNodeZip {
  switch ([Runtime.InteropServices.RuntimeInformation]::OSArchitecture) {
    "Arm64" { "win-arm64" }
    "X86" { "win-x86" }
    default { "win-x64" }
  }
}

function Test-PythonExe([string]$Exe) {
  if (-not $Exe -or -not (Test-Path $Exe)) { return $false }
  try {
    $code = @"
import sys
ok = sys.version_info >= ($PythonMinMajor, $PythonMinMinor)
print('OK' if ok else 'OLD')
print(sys.executable)
sys.exit(0 if ok else 2)
"@
    $out = & $Exe -c $code 2>$null
    return $LASTEXITCODE -eq 0 -and ($out | Select-Object -First 1) -eq "OK"
  } catch {
    return $false
  }
}

function Find-Python {
  Refresh-Path
  $candidates = @()
  foreach ($cmdName in @("py", "python", "python3")) {
    $found = Get-Command $cmdName -ErrorAction SilentlyContinue
    if ($found -and $found.Source -notmatch "WindowsApps") { $candidates += $found.Source }
  }
  $pythonDirs = @()
  $localPy = Join-Path $env:LOCALAPPDATA "Programs\Python"
  if (Test-Path $localPy) { $pythonDirs += Get-ChildItem $localPy -Directory -ErrorAction SilentlyContinue }
  foreach ($pf in @(${env:ProgramFiles}, ${env:ProgramFiles(x86)})) {
    if (-not $pf) { continue }
    $pythonDirs += Get-ChildItem -Path (Join-Path $pf "Python*") -Directory -ErrorAction SilentlyContinue
  }
  foreach ($dir in $pythonDirs) {
    $exe = Join-Path $dir.FullName "python.exe"
    if (Test-Path $exe) { $candidates += $exe }
  }
  foreach ($exe in ($candidates | Select-Object -Unique)) {
    if ($exe -match "WindowsApps") { continue }
    if ($exe.ToLower().EndsWith("py.exe") -or $exe.ToLower().EndsWith("pyw.exe")) {
      try {
        $resolved = & $exe -3 -c "import sys; print(sys.executable)" 2>$null
        if ($LASTEXITCODE -eq 0 -and (Test-PythonExe ($resolved | Select-Object -Last 1))) {
          return ($resolved | Select-Object -Last 1).Trim()
        }
      } catch { }
      continue
    }
    if (Test-PythonExe $exe) { return $exe }
  }
  return $null
}

function Install-WingetPackage([string]$Id) {
  $winget = Get-Command winget -ErrorAction SilentlyContinue
  if (-not $winget) { return $false }
  Write-Host "מנסה להתקין עם winget: $Id"
  $argsCommon = @(
    "install", "-e", "--id", $Id,
    "--accept-package-agreements", "--accept-source-agreements",
    "--disable-interactivity"
  )
  & winget @argsCommon --scope user
  if ($LASTEXITCODE -eq 0) { return $true }
  & winget @argsCommon
  return ($LASTEXITCODE -eq 0)
}

function Ensure-Python {
  $existing = Find-Python
  if ($existing) {
    Write-Host "נמצא Python: $existing"
    return $existing
  }
  Write-Step "Python לא נמצא — מתקין 3.12"
  $ok = $false
  foreach ($id in @("Python.Python.3.12", "Python.Python.3.13", "Python.Python.3.11")) {
    if (Install-WingetPackage $id) { $ok = $true; break }
  }
  if (-not $ok) {
    $ver = "3.12.10"
    $suffix = Get-OsPythonSuffix
    $url = "https://www.python.org/ftp/python/$ver/python-$ver$suffix.exe"
    $setup = Join-Path $env:TEMP "autoscope-python-setup.exe"
    Write-Host "מוריד את מתקין Python מ-python.org..."
    Invoke-WebRequest -Uri $url -OutFile $setup
    $p = Start-Process -FilePath $setup -ArgumentList @(
      "/quiet", "InstallAllUsers=0", "PrependPath=1",
      "Include_pip=1", "Include_launcher=1", "Include_test=0"
    ) -Wait -PassThru
    if ($p.ExitCode -ne 0) {
      throw "מתקין Python הסתיים עם קוד $($p.ExitCode)"
    }
  }
  Refresh-Path
  Start-Sleep -Seconds 2
  $python = Find-Python
  if (-not $python) {
    throw "Python הותקן אבל לא נמצא ב-PATH. סגרו את החלון, פתחו מחדש את run-autoscope.bat."
  }
  Write-Host "Python מוכן: $python"
  return $python
}

function Find-Node {
  Refresh-Path
  $portable = Join-Path $Runtime "node\node.exe"
  if (Test-Path $portable) { return (Split-Path $portable) }
  $cmd = Get-Command node -ErrorAction SilentlyContinue
  if ($cmd -and $cmd.Source -notmatch "WindowsApps") {
    try {
      & $cmd.Source -v | Out-Null
      if ($LASTEXITCODE -eq 0) { return (Split-Path $cmd.Source) }
    } catch { }
  }
  return $null
}

function Ensure-Node {
  $dir = Find-Node
  if ($dir) {
    Write-Host "נמצא Node: $dir"
    $env:Path = "$dir;$env:Path"
    return
  }
  Write-Step "Node.js לא נמצא — מתקין LTS"
  if (Install-WingetPackage "OpenJS.NodeJS.LTS") {
    Refresh-Path
    $dir = Find-Node
    if ($dir) { $env:Path = "$dir;$env:Path"; return }
  }
  Write-Host "מוריד Node.js נייד (בלי הרשאות מנהל)..."
  $idx = Invoke-RestMethod "https://nodejs.org/dist/index.json"
  $rel = $idx | Where-Object { $_.lts } | Select-Object -First 1
  if (-not $rel) { throw "לא ניתן לקרוא את רשימת גרסאות Node.js" }
  $arch = Get-OsNodeZip
  $zipName = "node-$($rel.version)-$arch.zip"
  $url = "https://nodejs.org/dist/$($rel.version)/$zipName"
  $zip = Join-Path $env:TEMP $zipName
  Invoke-WebRequest -Uri $url -OutFile $zip
  $extract = Join-Path $Runtime "node-extract"
  if (Test-Path $extract) { Remove-Item $extract -Recurse -Force }
  New-Item -ItemType Directory -Path $extract -Force | Out-Null
  Expand-Archive -Path $zip -DestinationPath $extract -Force
  $inner = Get-ChildItem $extract -Directory | Select-Object -First 1
  $dest = Join-Path $Runtime "node"
  if (Test-Path $dest) { Remove-Item $dest -Recurse -Force }
  Move-Item $inner.FullName $dest
  Remove-Item $extract -Recurse -Force -ErrorAction SilentlyContinue
  $env:Path = "$dest;$env:Path"
  if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
    throw "Node הותקן ל-$dest אבל node.exe לא רץ"
  }
  Write-Host "Node מוכן: $dest ($(& node -v))"
}

function Ensure-Git {
  Refresh-Path
  if (Get-Command git -ErrorAction SilentlyContinue) {
    Write-Host "נמצא Git: $((Get-Command git).Source)"
    return
  }
  Write-Step "Git לא נמצא — מתקין (נדרש לעדכון מ-GitHub)"
  if (Install-WingetPackage "Git.Git") {
    Refresh-Path
    $env:Path = "C:\Program Files\Git\cmd;$env:Path"
    if (Get-Command git -ErrorAction SilentlyContinue) { return }
  }
  throw "Git נדרש לעדכון. התקינו מ-https://git-scm.com/download/win ואז הריצו שוב."
}

function Ensure-Backend([string]$PythonExe) {
  Write-Step "מתקין חבילות Python"
  $venv = Join-Path $Backend ".venv"
  $venvPy = Join-Path $venv "Scripts\python.exe"
  if (-not (Test-Path $venvPy)) {
    & $PythonExe -m venv $venv
  }
  if (-not (Test-Path $venvPy)) { throw "יצירת סביבה וירטואלית נכשלה" }
  & $venvPy -m pip install --upgrade pip
  & $venvPy -m pip install -r $Requirements
  return $venvPy
}

function Ensure-Frontend {
  Write-Step "מתקין חבילות ממשק (npm)"
  if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    throw "npm לא נמצא אחרי התקנת Node"
  }
  Push-Location $Frontend
  try {
    & npm install
    if ($LASTEXITCODE -ne 0) { throw "npm install נכשל (קוד $LASTEXITCODE)" }
  } finally {
    Pop-Location
  }
}

function Start-Servers([string]$VenvPython) {
  if (-not $WebOnly) {
    if (Test-Port 8787) {
      Write-Host "שרת ה-API כבר רץ על פורט 8787"
    } else {
      Write-Step "מפעיל API"
      $apiCmd = "title Autoscope API && cd /d `"$Backend`" && `"$VenvPython`" -m uvicorn app.main:app --host 127.0.0.1 --port 8787 --reload"
      Start-Process -FilePath "cmd.exe" -ArgumentList "/k", $apiCmd | Out-Null
    }
  }
  if (-not $ApiOnly) {
    if (Test-Port 5173) {
      Write-Host "הממשק כבר רץ על פורט 5173"
    } else {
      Write-Step "מפעיל ממשק"
      $uiCmd = "title Autoscope UI && cd /d `"$Frontend`" && npm run dev"
      Start-Process -FilePath "cmd.exe" -ArgumentList "/k", $uiCmd | Out-Null
    }
  }
}

function Wait-And-Open {
  if ($ApiOnly) { return }
  Write-Step "מחכה שהממשק יהיה מוכן"
  $ok = $false
  foreach ($i in 1..40) {
    if (Test-Port 5173) { $ok = $true; break }
    Start-Sleep -Milliseconds 500
  }
  if (-not $ok) {
    Write-Host "הממשק עדיין עולה. פתחו ידנית http://localhost:5173" -ForegroundColor Yellow
  }
  Start-Process "http://localhost:5173"
}

try {
  Set-Location $Root
  Write-Host "========================================"
  Write-Host "  אוטוסקופ — התקנה והפעלה"
  Write-Host "========================================"
  if (-not (Test-Path $Requirements)) { throw "לא נמצא backend\requirements.txt. הריצו מתיקיית הפרויקט." }
  if (-not (Test-Path (Join-Path $Frontend "package.json"))) { throw "לא נמצא frontend\package.json." }

  Refresh-Path
  $python = $null
  $venvPy = $null
  if (-not $WebOnly) {
    $python = Ensure-Python
    $venvPy = Ensure-Backend $python
  }
  if (-not $ApiOnly) {
    Ensure-Node
    Ensure-Frontend
  }
  Ensure-Git
  Start-Servers $venvPy
  Wait-And-Open
  Write-Host ""
  Write-Host "האפליקציה נפתחה בדפדפן: http://localhost:5173" -ForegroundColor Green
  Write-Host "API: http://127.0.0.1:8787/api/health"
  Write-Host "כדי לעצור — סגרו את החלונות Autoscope API ו-Autoscope UI."
  Write-Host "אם משהו נשבר: $DeveloperEmail"
  if ($env:AUTOSCOPE_PAUSE -eq "1") {
    Write-Host ""
    Read-Host "לחצו Enter כדי לסגור חלון זה (השרתים ימשיכו לרוץ)"
  }
} catch {
  Fail-WithHelp -Message $_.Exception.Message -Err $_
}
