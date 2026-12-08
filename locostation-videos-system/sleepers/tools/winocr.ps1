# Windows' own OCR (Windows.Media.Ocr) → JSON lines of words with pixel boxes:  powershell -File winocr.ps1 <image> <out.json>
param([string]$img, [string]$out)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics, ContentType = WindowsRuntime]
$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Await($op, [Type]$t) { $task = $asTask.MakeGenericMethod($t).Invoke($null, @($op)); $task.Wait(-1) | Out-Null; $task.Result }
$file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync((Resolve-Path $img).Path)) ([Windows.Storage.StorageFile])
$stream = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
$dec = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
$bmp = Await ($dec.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
$eng = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
$res = Await ($eng.RecognizeAsync($bmp)) ([Windows.Media.Ocr.OcrResult])
$sb = New-Object System.Text.StringBuilder
[void]$sb.Append('[')
$first = $true
foreach ($ln in $res.Lines) {
  if (-not $first) { [void]$sb.Append(',') }; $first = $false
  [void]$sb.Append('[')
  $fw = $true
  foreach ($w in $ln.Words) {
    $r = $w.BoundingRect
    if (-not $fw) { [void]$sb.Append(',') }; $fw = $false
    $t = $w.Text.Replace('\', '\').Replace('"', '\"')
    [void]$sb.Append(('["{0}",{1},{2},{3},{4}]' -f $t, [int]$r.X, [int]$r.Y, [int]($r.X + $r.Width), [int]($r.Y + $r.Height)))
  }
  [void]$sb.Append(']')
}
[void]$sb.Append(']')
[System.IO.File]::WriteAllText($out, $sb.ToString(), (New-Object System.Text.UTF8Encoding $false))
Write-Output ("{0} lines" -f $res.Lines.Count)
