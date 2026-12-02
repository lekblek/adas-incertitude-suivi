# Exporte des DOCX en PDF via Microsoft Word (COM) : polices incorporées, signets/liens, champs mis à jour.
# Usage : powershell -File docx_to_pdf.ps1 <entrée.docx> [<entrée2.docx> ...]
$ErrorActionPreference = "Stop"
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
  foreach ($in in $args) {
    $path = (Resolve-Path $in).Path
    $pdf = [System.IO.Path]::ChangeExtension($path, ".pdf")
    $doc = $word.Documents.Open($path, $false, $true)
    $doc.Fields.Update() | Out-Null
    $doc.Repaginate()
    # 17 = wdExportFormatPDF ; 0 = qualité impression ; bookmarks = titres ; polices incorporées
    $doc.ExportAsFixedFormat($pdf, 17, $false, 0, 0, 1, 1, 0, $true, 1, 1, $true, $true, $false)
    "{0} -> {1} ({2} pages)" -f $path, $pdf, $doc.ComputeStatistics(2)
    $doc.Close($false)
  }
} finally { $word.Quit() }
