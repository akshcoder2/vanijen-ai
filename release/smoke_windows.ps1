$ErrorActionPreference = 'Stop'
$setup = (Resolve-Path 'dist/installer/Vanijen-AI-Setup-x64.exe').Path
$target = Join-Path $env:RUNNER_TEMP 'Vanijen-Install-Smoke'
$log = Join-Path $env:RUNNER_TEMP 'Vanijen-Install-Smoke.log'
if (Test-Path $target) { throw 'Smoke target must not already exist.' }
$p = $null
try {
    $installer = Start-Process $setup -ArgumentList '/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART',"/DIR=`"$target`"","/LOG=`"$log`"" -Wait -PassThru
    if ($installer.ExitCode -ne 0) { throw "Installer exit: $($installer.ExitCode)" }
    $p = Start-Process (Join-Path $target 'Vanijen AI.exe') -WorkingDirectory $target -PassThru
    Start-Sleep -Seconds 12
    $p.Refresh()
    if ($p.HasExited) { throw "Installed app closed early: $($p.ExitCode)" }
    if ($p.MainWindowHandle -eq 0) { throw 'Installed app did not show a main window.' }
} finally {
    if ($null -ne $p -and !$p.HasExited) { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue; $p.WaitForExit() }
    $uninstaller = Join-Path $target 'unins000.exe'
    if (Test-Path $uninstaller) {
        $uninstall = Start-Process $uninstaller -ArgumentList '/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART' -Wait -PassThru
        if ($uninstall.ExitCode -ne 0 -or (Test-Path (Join-Path $target 'Vanijen AI.exe'))) { throw 'Uninstall smoke failed.' }
    }
}
