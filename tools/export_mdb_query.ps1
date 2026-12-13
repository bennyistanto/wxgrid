# Run one SQL query against an Access .mdb and write the result to UTF-8 CSV, read-only,
# via the 64-bit Access ODBC driver (see export_mdb.ps1 for whole tables).
#
# Usage:
#   pwsh tools/export_mdb_query.ps1 -Mdb F:\...\CMSSData.mdb -Out F:\temp\station\other_vars\cmss.csv `
#        -Sql "SELECT station_32, DATE_LST, air_temp FROM [CMSSData]"
param(
    [Parameter(Mandatory)] [string] $Mdb,
    [Parameter(Mandatory)] [string] $Out,
    [Parameter(Mandatory)] [string] $Sql
)
New-Item -ItemType Directory -Force (Split-Path $Out) | Out-Null
$c = New-Object System.Data.Odbc.OdbcConnection("Driver={Microsoft Access Driver (*.mdb, *.accdb)};Dbq=$Mdb;ReadOnly=1;")
$c.Open()
try {
    $cmd = $c.CreateCommand()
    $cmd.CommandText = $Sql
    $r = $cmd.ExecuteReader()
    $w = New-Object System.IO.StreamWriter($Out, $false, [System.Text.UTF8Encoding]::new($false))
    $w.WriteLine(((0..($r.FieldCount - 1) | ForEach-Object { $r.GetName($_) }) -join ','))
    $vals = New-Object object[] $r.FieldCount
    $k = 0
    while ($r.Read()) {
        [void]$r.GetValues($vals)
        $w.WriteLine((($vals | ForEach-Object { '"' + ([string]$_).Replace('"', '""') + '"' }) -join ','))
        $k++
    }
    $w.Close(); $r.Close()
    "$Out -> $k rows"
}
finally { $c.Close() }
