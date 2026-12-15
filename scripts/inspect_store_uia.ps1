[CmdletBinding()]
param([Parameter(Mandatory)][int]$AppProcessId)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class ReviewWindowDpi {
    [DllImport("user32.dll")] public static extern uint GetDpiForWindow(IntPtr window);
}
'@

$process = Get-Process -Id $AppProcessId
$desktop = [System.Windows.Automation.AutomationElement]::RootElement
$condition = [System.Windows.Automation.PropertyCondition]::new(
    [System.Windows.Automation.AutomationElement]::ProcessIdProperty, $AppProcessId)
$deadline = [DateTime]::UtcNow.AddSeconds(12)
$window = $null
do {
    $window = $desktop.FindFirst([System.Windows.Automation.TreeScope]::Children, $condition)
    if (!$window) { Start-Sleep -Milliseconds 150 }
} until ($window -or $process.HasExited -or [DateTime]::UtcNow -ge $deadline)

if (!$window) {
    @{status='NOT RUN'; reason='Installed process did not expose an inspectable top-level window'} | ConvertTo-Json
    exit 0
}

$elements = $window.FindAll([System.Windows.Automation.TreeScope]::Descendants,
    [System.Windows.Automation.Condition]::TrueCondition)
$edits = @($elements | Where-Object {$_.Current.ControlType -eq [System.Windows.Automation.ControlType]::Edit})
$names = @($edits | Where-Object {![string]::IsNullOrWhiteSpace($_.Current.Name)})
$search = @($elements | Where-Object {
    $_.Current.ControlType -eq [System.Windows.Automation.ControlType]::Button -and
    $_.Current.Name -in @('Search', 'Rechercher', 'بحث')
})
$windowHandle = [IntPtr]$window.Current.NativeWindowHandle
@{
    status='MEASURED'; window_dpi=[ReviewWindowDpi]::GetDpiForWindow($windowHandle)
    descendant_count=$elements.Count; editable_fields=$edits.Count
    named_editable_fields=$names.Count; named_search_buttons=$search.Count
} | ConvertTo-Json
