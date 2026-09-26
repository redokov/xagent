param([string]$src, [string]$dst, [int]$scale = 3)
Add-Type -AssemblyName System.Drawing
$srcImg = [System.Drawing.Image]::FromFile($src)
$bmp = New-Object System.Drawing.Bitmap ($srcImg.Width * $scale), ($srcImg.Height * $scale)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$g.DrawImage($srcImg, 0, 0, $bmp.Width, $bmp.Height)
$bmp.Save($dst, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $srcImg.Dispose(); $bmp.Dispose()
Write-Host "saved $dst"
