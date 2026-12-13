# Dump every sheet of password-protected .xls workbooks to CSV through Excel (read-only, macros disabled).
# Used for the protected workbooks in additional-sources that xlrd cannot open (F86). The password is passed as a
# parameter and is not stored. Run under Windows PowerShell 5.1 (COM optional arguments fail under pwsh 7):
#   powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools/unlock_dump_xls.ps1 -Dir <folder with copies>
#       -Pw <password> -Names 'MRA73-94.XLS'
# Writes <Dir>/csv/<workbook>__<sheet>.csv. Work on copies; the raw folder stays read-only.
param([string]$Dir, [string]$Pw, [string[]]$Names)
$x = New-Object -ComObject Excel.Application
$x.Visible = $false; $x.DisplayAlerts = $false; $x.AutomationSecurity = 3
$m = [System.Reflection.Missing]::Value
$out = Join-Path $Dir "csv"; New-Item -ItemType Directory -Force $out | Out-Null
foreach ($f in (Get-ChildItem $Dir -Filter *.xls | Where-Object { $Names -contains $_.Name })) {
    try {
        # Open(Filename, UpdateLinks, ReadOnly, Format, Password, WriteResPassword, IgnoreReadOnlyRecommended,
        #      Origin, Delimiter, Editable, Notify, Converter, AddToMru, Local, CorruptLoad)
        $wb = $x.Workbooks.Open($f.FullName, 0, $true, $m, $Pw)
        "$($f.Name): opened, $($wb.Worksheets.Count) sheets"
        foreach ($ws in $wb.Worksheets) {
            $v = $ws.UsedRange.Value2
            $p = Join-Path $out ("{0}__{1}.csv" -f $f.BaseName, ($ws.Name -replace '[^\w-]', '_'))
            $w = New-Object System.IO.StreamWriter($p, $false, [System.Text.UTF8Encoding]::new($false))
            if ($v -is [array]) {
                $r0 = $v.GetLowerBound(0); $r1 = $v.GetUpperBound(0); $c0 = $v.GetLowerBound(1); $c1 = $v.GetUpperBound(1)
                for ($r = $r0; $r -le $r1; $r++) {
                    $cells = for ($c = $c0; $c -le $c1; $c++) { '"' + ([string]$v[$r, $c]).Replace('"', '""') + '"' }
                    $w.WriteLine($cells -join ',')
                }
            } elseif ($null -ne $v) { $w.WriteLine('"' + [string]$v + '"') }
            $w.Close()
            "   $($ws.Name): $($ws.UsedRange.Rows.Count) x $($ws.UsedRange.Columns.Count)"
        }
        $wb.Close($false)
    } catch { "$($f.Name): FAILED $($_.Exception.Message)" }
}
$x.Quit()
[void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($x)

