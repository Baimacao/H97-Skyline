# Read-only baseline snapshot for H97 + Xeon all-core Turbo / undervolt experiments.
# It changes NO firmware, NVRAM, voltage, clock, power or service settings. It only reads
# OS/BIOS/CPU/memory state and recent System event log entries, then prints (and optionally saves) text.
# For per-core effective clock, package power, temperatures and Vcore, read HWiNFO64 / CPU-Z / the
# motherboard monitoring screen while a known load is running; those sensors are not exposed reliably here.
[CmdletBinding()]
param(
    [string]$OutFile = ''
)
$ErrorActionPreference = 'Continue'
$lines = [System.Collections.Generic.List[string]]::new()
function Add-Line { param([string]$Text = '') $lines.Add($Text); Write-Output $Text }
function Format-BytesHex { param($Value)
    if ($null -eq $Value) { return '<none>' }
    return ([BitConverter]::ToString([byte[]]$Value))
}
Add-Line ('=== H97 all-core Turbo / undervolt read-only snapshot ===')
Add-Line ('Time: ' + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz'))
$os = Get-CimInstance Win32_OperatingSystem -ErrorAction SilentlyContinue
$bios = Get-CimInstance Win32_BIOS -ErrorAction SilentlyContinue
$cs = Get-CimInstance Win32_ComputerSystem -ErrorAction SilentlyContinue
$cpu = Get-CimInstance Win32_Processor -ErrorAction SilentlyContinue | Select-Object -First 1
$bb = Get-CimInstance Win32_BaseBoard -ErrorAction SilentlyContinue
Add-Line ('Computer: ' + $cs.Manufacturer + ' / ' + $cs.Model)
Add-Line ('BaseBoard: ' + $bb.Manufacturer + ' / ' + $bb.Product)
Add-Line ('BIOS: ' + $bios.SMBIOSBIOSVersion + ' | release ' + $bios.ReleaseDate)
if ($os) { Add-Line ('OS: ' + $os.Caption + ' ' + $os.Version + ' | last boot ' + $os.LastBootUpTime.ToString('yyyy-MM-dd HH:mm:ss')) }
if ($cpu) {
    Add-Line ('CPU: ' + $cpu.Name + ' | cores=' + $cpu.NumberOfCores + ' threads=' + $cpu.NumberOfLogicalProcessors)
    Add-Line ('WMI MaxClockSpeed=' + $cpu.MaxClockSpeed + ' MHz CurrentClockSpeed=' + $cpu.CurrentClockSpeed + ' MHz Load=' + $cpu.LoadPercentage + '% (WMI snapshot only; not sustained all-core clock)')
}
$regPath = 'HKLM:\HARDWARE\DESCRIPTION\System\CentralProcessor\0'
$cp = Get-ItemProperty -LiteralPath $regPath -ErrorAction SilentlyContinue
if ($cp) {
    Add-Line ('Registry Update Revision: ' + (Format-BytesHex $cp.'Update Revision'))
    Add-Line ('Registry Previous Update Revision: ' + (Format-BytesHex $cp.'Previous Update Revision'))
    Add-Line ('Registry Update Status: ' + (Format-BytesHex $cp.'Update Status'))
    $ur = $cp.'Update Revision'
    if ($ur -is [byte[]] -and $ur.Length -ge 8) {
        Add-Line ('Registry Update Revision hiDWORD: 0x{0:X}' -f [BitConverter]::ToUInt32($ur, 4))
    }
    Add-Line ('Registry ~MHz: ' + $cp.'~MHz')
}
$mem = @(Get-CimInstance Win32_PhysicalMemory -ErrorAction SilentlyContinue)
Add-Line ('Memory DIMM count: ' + $mem.Count)
foreach ($m in $mem) { Add-Line ('  ' + $m.Manufacturer + ' | ' + $m.PartNumber + ' | ' + $m.Capacity + ' B | Speed=' + $m.Speed + ' | Configured=' + $m.ConfiguredClockSpeed + ' MT/s') }
Add-Line ''
Add-Line '=== Recent System events (read-only; absence of events is not proof of stability) ==='
$wheaAll = @(Get-WinEvent -FilterHashtable @{ LogName = 'System'; ProviderName = 'Microsoft-Windows-WHEA-Logger' } -MaxEvents 200 -ErrorAction SilentlyContinue)
Add-Line ('WHEA-Logger events found: ' + $wheaAll.Count)
$wheaAll | Select-Object -First 10 | ForEach-Object { Add-Line ('  ' + $_.TimeCreated.ToString('yyyy-MM-dd HH:mm:ss') + ' id=' + $_.Id + ' level=' + $_.LevelDisplayName + ' ' + (($_.Message -replace '\s+', ' ').Trim())) }
$bugs = @(Get-WinEvent -FilterHashtable @{ LogName = 'System'; Id = 1001, 41, 6008 } -MaxEvents 200 -ErrorAction SilentlyContinue)
Add-Line ('BugCheck(1001)/Kernel-Power-41(41)/unexpected-shutdown(6008) events found: ' + $bugs.Count)
$bugs | Select-Object -First 10 | ForEach-Object { Add-Line ('  ' + $_.TimeCreated.ToString('yyyy-MM-dd HH:mm:ss') + ' id=' + $_.Id + ' ' + (($_.Message -replace '\s+', ' ').Trim())) }
Add-Line ''
Add-Line 'NOTE: To attribute stability to a setting, save one snapshot before changing anything and one after each load test. Check event timestamps against the test window. A missing event does not prove stability; record actual all-core clock, package power, temperature, Vcore and any throttling from the hardware monitor.'
if ($OutFile) {
    try {
        $full = [System.IO.Path]::GetFullPath($OutFile)
        [System.IO.File]::WriteAllLines($full, $lines, [System.Text.UTF8Encoding]::new($false))
        Write-Output ('Saved snapshot: ' + $full)
    } catch {
        Write-Output ('Could not save snapshot: ' + $_.Exception.Message)
    }
}
