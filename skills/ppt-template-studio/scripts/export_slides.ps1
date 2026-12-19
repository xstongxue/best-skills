param(
    [Parameter(Mandatory=$true)][string]$SlidePath,
    [Parameter(Mandatory=$true)][string]$OutputDir,
    [int]$Width = 1280,
    [int]$Height = 720
)

$ErrorActionPreference = "Stop"
$resolved = (Resolve-Path -LiteralPath $SlidePath).Path
New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null

$app = $null
$pres = $null
try {
    $app = New-Object -ComObject PowerPoint.Application
    $pres = $app.Presentations.Open($resolved, $true, $false, $false)
    $i = 1
    foreach ($sl in $pres.Slides) {
        $out = Join-Path $OutputDir ("s_{0:D2}.png" -f $i)
        $sl.Export($out, "PNG", $Width, $Height)
        $i++
    }
    Write-Output ("exported {0} slides -> {1}" -f ($i - 1), $OutputDir)
}
finally {
    if ($pres -ne $null) {
        try { $pres.Close() } catch {}
        try { [Runtime.InteropServices.Marshal]::FinalReleaseComObject($pres) | Out-Null } catch {}
    }
    if ($app -ne $null) {
        try { $app.Quit() } catch {}
        try { [Runtime.InteropServices.Marshal]::FinalReleaseComObject($app) | Out-Null } catch {}
    }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
}
