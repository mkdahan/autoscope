param(
  [switch]$ApiOnly,
  [switch]$WebOnly
)

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

function Test-HebrewWindows {
  # Display language of the OS — not "user types Hebrew in chat".
  # English Windows cmd.exe has no RTL, so Hebrew comes out mirrored.
  $names = New-Object System.Collections.Generic.List[string]
  foreach ($c in @(
      [System.Globalization.CultureInfo]::InstalledUICulture,
      [System.Globalization.CultureInfo]::CurrentUICulture,
      [System.Globalization.CultureInfo]::CurrentCulture
    )) {
    if ($c) {
      [void]$names.Add($c.Name)
      [void]$names.Add($c.TwoLetterISOLanguageName)
    }
  }
  try {
    $sys = Get-WinSystemLocale -ErrorAction Stop
    if ($sys) {
      [void]$names.Add($sys.Name)
      [void]$names.Add($sys.TwoLetterISOLanguageName)
    }
  } catch { }
  try {
    $nls = Get-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Control\Nls\Language" -ErrorAction Stop
    if ($nls.InstallLanguage -eq "040D" -or $nls.Default -eq "040D") { return $true }
  } catch { }
  return [bool]($names | Where-Object { $_ -like "he*" })
}

function ConvertTo-VisualHebrew([string]$Text) {
  if ([string]::IsNullOrEmpty($Text)) { return $Text }
  $sb = New-Object System.Text.StringBuilder
  $run = New-Object System.Text.StringBuilder
  foreach ($ch in $Text.ToCharArray()) {
    $code = [int]$ch
    if ($code -ge 0x0590 -and $code -le 0x05FF) {
      [void]$run.Insert(0, $ch)
    } else {
      if ($run.Length -gt 0) {
        [void]$sb.Append($run.ToString())
        [void]$run.Clear()
      }
      [void]$sb.Append($ch)
    }
  }
  if ($run.Length -gt 0) { [void]$sb.Append($run.ToString()) }
  return $sb.ToString()
}

function L([string]$He, [string]$En) {
  if (-not $script:UseHebrewUi) { return $En }
  if ($script:VisualHebrew) { return (ConvertTo-VisualHebrew $He) }
  return $He
}

$script:UseHebrewUi = Test-HebrewWindows
# Classic conhost on Hebrew Windows still often mirrors UTF-8; reverse runs there.
$script:VisualHebrew = $script:UseHebrewUi -and -not [bool]$env:WT_SESSION

function Initialize-ConsoleEncoding {
  $utf8 = New-Object System.Text.UTF8Encoding $false
  if ($env:WT_SESSION) {
    [Console]::OutputEncoding = $utf8
    [Console]::InputEncoding = $utf8
    $script:OutputEncoding = $utf8
    return
  }
  if ($script:UseHebrewUi) {
    try {
      cmd /c "chcp 1255 >nul"
      $heb = [System.Text.Encoding]::GetEncoding(1255)
      [Console]::OutputEncoding = $heb
      [Console]::InputEncoding = $heb
      $script:OutputEncoding = $heb
      return
    } catch { }
  }
  [Console]::OutputEncoding = $utf8
  [Console]::InputEncoding = $utf8
  $script:OutputEncoding = $utf8
}

# Relaunch in Windows Terminal only when the OS UI is Hebrew (RTL).
if ($script:UseHebrewUi -and -not $env:WT_SESSION -and -not $env:AUTOSCOPE_SKIP_WT) {
  $wtCmd = Get-Command wt.exe -ErrorAction SilentlyContinue
  if ($wtCmd) {
    $wtArgs = @(
      "-d", $PSScriptRoot,
      "--",
      "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
      "-File", $PSCommandPath
    )
    if ($ApiOnly) { $wtArgs += "-ApiOnly" }
    if ($WebOnly) { $wtArgs += "-WebOnly" }
    Start-Process -FilePath $wtCmd.Source -ArgumentList $wtArgs
    exit 0
  }
}

try {
  Initialize-ConsoleEncoding
} catch { }

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"
$Requirements = Join-Path $Backend "requirements.txt"
$Runtime = Join-Path $env:LOCALAPPDATA "Autoscope\runtime"
$DeveloperEmail = "mkdahan@gmail.com"
$PythonMinMajor = 3
$PythonMinMinor = 10

function Write-Step([string]$He, [string]$En) {
  Write-Host ""
  Write-Host "==> $(L $He $En)" -ForegroundColor Cyan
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

function Test-ApiHealthy {
  try {
    $r = Invoke-WebRequest -Uri "http://127.0.0.1:8787/api/health" -UseBasicParsing -TimeoutSec 2
    return ($r.StatusCode -eq 200 -and $r.Content -match '"status"\s*:\s*"ok"')
  } catch {
    return $false
  }
}

function Wait-Until([scriptblock]$Probe, [int]$Tries = 50, [int]$DelayMs = 400) {
  foreach ($i in 1..$Tries) {
    if (& $Probe) { return $true }
    Start-Sleep -Milliseconds $DelayMs
  }
  return $false
}

function Fail-WithHelp {
  param([string]$Message, [System.Management.Automation.ErrorRecord]$Err)
  $detail = if ($Err) { $Err.ToString() + "`n" + $Err.ScriptStackTrace } else { "" }
  $os = [Environment]::OSVersion.VersionString
  $arch = [Runtime.InteropServices.RuntimeInformation]::OSArchitecture
  if ($script:UseHebrewUi) {
    $repair = @"
אתה מהנדס שמתקן את הפעלת אוטוסקופ במחשב Windows.
המשתמש מריץ run-autoscope.bat שאמור להתקין Python 3.10+, Node.js LTS, חבילות pip/npm, ואז לפתוח http://localhost:5173.

שגיאה:
$Message

פירוט:
$detail

מערכת: $os
ארכיטקטורה: $arch

תן צעדים קונקרטיים: winget / מתקין Python שקט / Node portable ב-%LOCALAPPDATA%\Autoscope\runtime\node.
אל תמציא נתיבים. מייל המפתח: $DeveloperEmail
"@
  } else {
    $repair = @"
You are fixing Autoscope startup on Windows.
The user runs run-autoscope.bat which should install Python 3.10+, Node.js LTS, pip/npm packages, then open http://localhost:5173.

Error:
$Message

Details:
$detail

OS: $os
Arch: $arch

Give concrete steps: winget / quiet Python installer / portable Node under %LOCALAPPDATA%\Autoscope\runtime\node.
Do not invent paths. Developer email: $DeveloperEmail
"@
  }
  Write-Host ""
  Write-Host "$(L 'ההפעלה נכשלה:' 'Startup failed:') $Message" -ForegroundColor Red
  if ($detail) { Write-Host $detail -ForegroundColor DarkRed }
  Write-Host ""
  Write-Host (L "אפשר להעתיק את פרומפט התיקון ולשלוח ל-ChatGPT/Claude, או לפנות למפתח:" "Copy the repair prompt to ChatGPT/Claude, or email the developer:") -ForegroundColor Yellow
  Write-Host "  $DeveloperEmail"
  try { Set-Clipboard -Value $repair } catch { }
  $subject = [Uri]::EscapeDataString((L "[אוטוסקופ] כשל בהפעלה" "[Autoscope] startup failed"))
  Write-Host "  mailto:$DeveloperEmail?subject=$subject"
  Write-Host ""
  Write-Host (L "----- פרומפט תיקון ל-LLM -----" "----- LLM repair prompt -----") -ForegroundColor Yellow
  Write-Host $repair
  Write-Host ""
  Write-Host (L "פרומפט התיקון הועתק ללוח אם אפשר. לשליחה ידנית: mailto:$DeveloperEmail" "Repair prompt copied to clipboard if possible. Manual: mailto:$DeveloperEmail")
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
  Write-Host "$(L 'מנסה להתקין עם winget:' 'Trying winget install:') $Id"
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
    Write-Host "$(L 'נמצא Python:' 'Found Python:') $existing"
    return $existing
  }
  Write-Step "Python לא נמצא — מתקין 3.12" "Python not found — installing 3.12"
  $ok = $false
  foreach ($id in @("Python.Python.3.12", "Python.Python.3.13", "Python.Python.3.11")) {
    if (Install-WingetPackage $id) { $ok = $true; break }
  }
  if (-not $ok) {
    $ver = "3.12.10"
    $suffix = Get-OsPythonSuffix
    $url = "https://www.python.org/ftp/python/$ver/python-$ver$suffix.exe"
    $setup = Join-Path $env:TEMP "autoscope-python-setup.exe"
    Write-Host (L "מוריד את מתקין Python מ-python.org..." "Downloading the Python installer from python.org...")
    Invoke-WebRequest -Uri $url -OutFile $setup
    $p = Start-Process -FilePath $setup -ArgumentList @(
      "/quiet", "InstallAllUsers=0", "PrependPath=1",
      "Include_pip=1", "Include_launcher=1", "Include_test=0"
    ) -Wait -PassThru
    if ($p.ExitCode -ne 0) {
      throw (L "מתקין Python הסתיים עם קוד $($p.ExitCode)" "Python installer exited with code $($p.ExitCode)")
    }
  }
  Refresh-Path
  Start-Sleep -Seconds 2
  $python = Find-Python
  if (-not $python) {
    throw (L "Python הותקן אבל לא נמצא ב-PATH. סגרו את החלון, פתחו מחדש את run-autoscope.bat." "Python installed but not on PATH. Close this window and run run-autoscope.bat again.")
  }
  Write-Host "$(L 'Python מוכן:' 'Python ready:') $python"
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
    Write-Host "$(L 'נמצא Node:' 'Found Node:') $dir"
    $env:Path = "$dir;$env:Path"
    return
  }
  Write-Step "Node.js לא נמצא — מתקין LTS" "Node.js not found — installing LTS"
  if (Install-WingetPackage "OpenJS.NodeJS.LTS") {
    Refresh-Path
    $dir = Find-Node
    if ($dir) { $env:Path = "$dir;$env:Path"; return }
  }
  Write-Host (L "מוריד Node.js נייד (בלי הרשאות מנהל)..." "Downloading portable Node.js (no admin required)...")
  $idx = Invoke-RestMethod "https://nodejs.org/dist/index.json"
  $rel = $idx | Where-Object { $_.lts } | Select-Object -First 1
  if (-not $rel) { throw (L "לא ניתן לקרוא את רשימת גרסאות Node.js" "Could not read the Node.js version list") }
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
    throw (L "Node הותקן ל-$dest אבל node.exe לא רץ" "Node was installed to $dest but node.exe did not run")
  }
  Write-Host "$(L 'Node מוכן:' 'Node ready:') $dest ($(& node -v))"
}

function Ensure-Git {
  Refresh-Path
  if (Get-Command git -ErrorAction SilentlyContinue) {
    Write-Host "$(L 'נמצא Git:' 'Found Git:') $((Get-Command git).Source)"
    return
  }
  Write-Step "Git לא נמצא — מתקין (נדרש לעדכון מ-GitHub)" "Git not found — installing (needed for GitHub updates)"
  if (Install-WingetPackage "Git.Git") {
    Refresh-Path
    $env:Path = "C:\Program Files\Git\cmd;$env:Path"
    if (Get-Command git -ErrorAction SilentlyContinue) { return }
  }
  throw (L "Git נדרש לעדכון. התקינו מ-https://git-scm.com/download/win ואז הריצו שוב." "Git is required for updates. Install from https://git-scm.com/download/win and run again.")
}

function Ensure-Backend([string]$PythonExe) {
  Write-Step "מתקין חבילות Python" "Installing Python packages"
  $venv = Join-Path $Backend ".venv"
  $venvPy = Join-Path $venv "Scripts\python.exe"
  if (-not (Test-Path $venvPy)) {
    & $PythonExe -m venv $venv
  }
  if (-not (Test-Path $venvPy)) { throw (L "יצירת סביבה וירטואלית נכשלה" "Failed to create the Python virtual environment") }
  & $venvPy -m pip install --upgrade pip
  & $venvPy -m pip install -r $Requirements
  return $venvPy
}

function Ensure-Frontend {
  Write-Step "מתקין חבילות ממשק (npm)" "Installing UI packages (npm)"
  if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    throw (L "npm לא נמצא אחרי התקנת Node" "npm was not found after installing Node")
  }
  Push-Location $Frontend
  try {
    & npm install
    if ($LASTEXITCODE -ne 0) { throw (L "npm install נכשל (קוד $LASTEXITCODE)" "npm install failed (code $LASTEXITCODE)") }
  } finally {
    Pop-Location
  }
}

function Start-ApiServer([string]$VenvPython) {
  if (Test-ApiHealthy) {
    Write-Host (L "שרת ה-API כבר בריא על פורט 8787" "API already healthy on port 8787")
    return
  }
  if (Test-Port 8787) {
    Write-Host (L "פורט 8787 תפוס אבל /api/health לא עונה — ממתין רגע..." "Port 8787 is taken but /api/health is down — waiting...") -ForegroundColor Yellow
    if (Wait-Until { Test-ApiHealthy } -Tries 8 -DelayMs 500) { return }
    throw (L "משהו תופס את פורט 8787 בלי להיות אוטוסקופ. סגרו את חלון Autoscope API הישן (או את מי שתופס 8787) והריצו שוב." "Something is using port 8787 that is not Autoscope. Close the old Autoscope API window (or whatever holds 8787) and run again.")
  }

  Write-Step "מפעיל API" "Starting API"
  $logDir = Join-Path $env:LOCALAPPDATA "Autoscope\logs"
  New-Item -ItemType Directory -Path $logDir -Force | Out-Null
  $log = Join-Path $logDir "api.log"
  $wrapper = Join-Path $logDir "start-api.cmd"
  $wrapperText = @"
@echo off
title Autoscope API
cd /d "$Backend"
set "WATCHFILES_FORCE_POLLING=1"
set "PYTHONUNBUFFERED=1"
:retry
echo [%date% %time%] starting uvicorn>> "$log"
"$VenvPython" -m uvicorn app.main:app --host 127.0.0.1 --port 8787 --reload --reload-dir app >> "$log" 2>&1
echo [%date% %time%] uvicorn exited %ERRORLEVEL% — restarting in 2s>> "$log"
timeout /t 2 /nobreak >nul
goto retry
"@
  Set-Content -Path $wrapper -Value $wrapperText -Encoding ASCII
  Start-Process -FilePath "cmd.exe" -ArgumentList "/k", "`"$wrapper`"" | Out-Null

  Write-Host (L "מחכה ש-http://127.0.0.1:8787/api/health יענה..." "Waiting for http://127.0.0.1:8787/api/health ...")
  if (Wait-Until { Test-ApiHealthy } -Tries 60 -DelayMs 500) {
    Write-Host (L "API עלה." "API is up.") -ForegroundColor Green
    return
  }
  $tail = ""
  if (Test-Path $log) {
    $tail = ((Get-Content $log -Tail 40) -join "`n")
  }
  throw (L "ה-API לא עלה על פורט 8787.`n$tail" "API did not become healthy on port 8787.`n$tail")
}

function Start-Servers([string]$VenvPython) {
  if (-not $WebOnly) {
    if (-not $VenvPython) { throw (L "חסר Python של הסביבה הווירטואלית." "Virtualenv Python is missing.") }
    Start-ApiServer $VenvPython
  }
  if (-not $ApiOnly) {
    if (Test-Port 5173) {
      Write-Host (L "הממשק כבר רץ על פורט 5173" "UI already running on port 5173")
    } else {
      Write-Step "מפעיל ממשק" "Starting UI"
      $uiCmd = "title Autoscope UI && cd /d `"$Frontend`" && npm run dev"
      Start-Process -FilePath "cmd.exe" -ArgumentList "/k", $uiCmd | Out-Null
    }
  }
}

function Wait-And-Open {
  if (-not $WebOnly) {
    Write-Step "מוודא שה-API חי" "Confirming the API is healthy"
    if (-not (Wait-Until { Test-ApiHealthy } -Tries 20 -DelayMs 400)) {
      throw (L "הממשק לא ייפתח בלי API ב-8787. הריצו שוב את run-autoscope.bat ואל תסגרו את חלון Autoscope API." "Will not open the UI without API on 8787. Run run-autoscope.bat again and leave the Autoscope API window open.")
    }
  }
  if ($ApiOnly) { return }
  Write-Step "מחכה שהממשק יהיה מוכן" "Waiting for the UI to be ready"
  if (-not (Wait-Until { Test-Port 5173 } -Tries 50 -DelayMs 400)) {
    Write-Host (L "הממשק עדיין עולה. פתחו ידנית http://localhost:5173" "UI is still starting. Open http://localhost:5173 manually") -ForegroundColor Yellow
  }
  Start-Process "http://localhost:5173"
}

try {
  Set-Location $Root
  Write-Host "========================================"
  Write-Host ("  " + (L "אוטוסקופ — התקנה והפעלה" "Autoscope — setup and launch"))
  Write-Host "========================================"
  if (-not (Test-Path $Requirements)) { throw (L "לא נמצא backend\requirements.txt. הריצו מתיקיית הפרויקט." "Missing backend\requirements.txt. Run from the project folder.") }
  if (-not (Test-Path (Join-Path $Frontend "package.json"))) { throw (L "לא נמצא frontend\package.json." "Missing frontend\package.json.") }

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
  Write-Host "$(L 'האפליקציה נפתחה בדפדפן:' 'App opened in the browser:') http://localhost:5173" -ForegroundColor Green
  Write-Host "API: http://127.0.0.1:8787/api/health"
  Write-Host (L "אל תסגרו את חלון Autoscope API — בלי 8787 החיפוש ייכשל." "Do not close the Autoscope API window — search fails without 8787.")
  Write-Host (L "כדי לעצור — סגרו את החלונות Autoscope API ו-Autoscope UI." "To stop — close the Autoscope API and Autoscope UI windows.")
  Write-Host "$(L 'אם משהו נשבר:' 'If something breaks:') $DeveloperEmail"
  if ($env:AUTOSCOPE_PAUSE -eq "1") {
    Write-Host ""
    Read-Host (L "לחצו Enter כדי לסגור חלון זה (השרתים ימשיכו לרוץ)" "Press Enter to close this window (servers keep running)")
  }
} catch {
  Fail-WithHelp -Message $_.Exception.Message -Err $_
}
