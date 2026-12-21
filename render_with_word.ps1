param([string]$Docx, [string]$Pdf)
$ErrorActionPreference = "Stop"
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
  $d = $word.Documents.Open($Docx, $false, $false)
  $d.TablesOfContents | ForEach-Object { $_.Update() }
  $d.Fields.Update() | Out-Null
  $d.Repaginate()
  $d.SaveAs2($Docx, 16)              # keep as .docx, now with the table of contents filled in
  $d.ExportAsFixedFormat($Pdf, 17)   # PDF
  "pages=" + $d.ComputeStatistics(2)
  $d.Close($false)
} finally { $word.Quit() }
