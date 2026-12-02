param([Parameter(Mandatory = $true)][string]$Job)

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing

# ---- 读取一个 JSON 任务文件，执行出图 ----
# 用法: powershell -File image_ops.ps1 -Job job.json
# job.json: { "cmd": "build|contact_sheet|dedup|probe", ... }

function Get-Job { param($p) return (Get-Content -LiteralPath $p -Raw -Encoding UTF8 | ConvertFrom-Json) }

function New-Canvas { param([int]$w, [int]$h, [int]$bg = 245)
  $b = New-Object System.Drawing.Bitmap($w, $h)
  $g = [System.Drawing.Graphics]::FromImage($b)
  $g.Clear([System.Drawing.Color]::FromArgb($bg, $bg, $bg))
  $g.Dispose()
  return $b
}

function Get-CropFill {
  param([string]$Path, [int]$Tw, [int]$Th)
  $img = [System.Drawing.Image]::FromFile($Path)
  $scale = [Math]::Max($Tw / $img.Width, $Th / $img.Height)
  $sw = $Tw / $scale; $sh = $Th / $scale
  $sx = [int](($img.Width - $sw) / 2); $sy = [int](($img.Height - $sh) / 2)
  $bmp = New-Object System.Drawing.Bitmap($Tw, $Th)
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
  $g.DrawImage($img, (New-Object System.Drawing.Rectangle(0, 0, $Tw, $Th)), (New-Object System.Drawing.Rectangle($sx, $sy, [int]$sw, [int]$sh)), [System.Drawing.GraphicsUnit]::Pixel)
  $g.Dispose(); $img.Dispose()
  return $bmp
}

function Save-Jpeg { param($Bmp, [string]$Path, [int]$Q = 93)
  $enc = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq "image/jpeg" }
  $ep = New-Object System.Drawing.Imaging.EncoderParameters(1)
  $ep.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, $Q)
  $Bmp.Save($Path, $enc, $ep)
}

function Get-AHash {
  # 与 check_dedup.py 完全一致：16x16 灰度 + LANCZOS 缩放 + 均值阈值
  param([string]$Path)
  $img = [System.Drawing.Image]::FromFile($Path)
  $bmp = New-Object System.Drawing.Bitmap(16, 16)
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
  $g.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
  $g.DrawImage($img, 0, 0, 16, 16)
  $g.Dispose()
  $vals = New-Object System.Collections.Generic.List[double]
  for ($y = 0; $y -lt 16; $y++) {
    for ($x = 0; $x -lt 16; $x++) {
      $c = $bmp.GetPixel($x, $y)
      # 灰度：PIL 的 L 模式用 ITU-R 601-2 luma
      $vals.Add((0.299 * $c.R + 0.587 * $c.G + 0.114 * $c.B))
    }
  }
  $avg = 0; foreach ($v in $vals) { $avg += $v }; $avg = $avg / 256.0
  $sb = New-Object System.Text.StringBuilder
  foreach ($v in $vals) { [void]$sb.Append($(if ($v -gt $avg) { "1" } else { "0" })) }
  $bmp.Dispose(); $img.Dispose()
  return $sb.ToString()
}

function Get-HashDist { param([string]$A, [string]$B)
  $d = 0
  for ($i = 0; $i -lt $A.Length; $i++) { if ($A[$i] -ne $B[$i]) { $d++ } }
  return $d
}

function Get-Font {
  param([float]$Size)
  foreach ($n in @("Microsoft YaHei", "微软雅黑", "SimHei", "SimSun", "Arial")) {
    try { $f = New-Object System.Drawing.Font($n, $Size, [System.Drawing.FontStyle]::Bold); return $f } catch { }
  }
  return New-Object System.Drawing.Font("Arial", $Size)
}

# ---------- 感知哈希距离矩阵 ----------
function Invoke-Dedup {
  param($Job)
  $files = Get-ChildItem -LiteralPath $Job.dir -Filter *.jpg | Sort-Object Name
  $hashes = @{}
  foreach ($f in $files) { $hashes[$f.Name] = Get-AHash $f.FullName }
  $min = if ($Job.min) { [int]$Job.min } else { 40 }
  $dups = @()
  for ($i = 0; $i -lt $files.Count; $i++) {
    for ($j = $i + 1; $j -lt $files.Count; $j++) {
      $d = Get-HashDist $hashes[$files[$i].Name] $hashes[$files[$j].Name]
      if ($d -lt $min) { $dups += ("  {0} <-> {1}  距离 {2}" -f $files[$i].Name, $files[$j].Name, $d) }
    }
  }
  if ($dups.Count -eq 0) { Write-Output ("[OK] {0} 张图，两两距离全部 >= {1}，没有近似重复。" -f $files.Count, $min) }
  else { Write-Output ("[!] 发现 {0} 对近似重复（阈值 {1}）：" -f $dups.Count, $min); $dups | ForEach-Object { Write-Output $_ } }
}

# ---------- 总览图 ----------
function Invoke-ContactSheet {
  param($Job)
  $files = Get-ChildItem -LiteralPath $Job.dir -Filter *.jpg | Sort-Object Name
  $cols = if ($Job.cols) { [int]$Job.cols } else { 5 }
  $cell = 250; $pad = 6; $label = 22
  $rows = [Math]::Ceiling($files.Count / $cols)
  $cw = $cols * ($cell + $pad); $chh = $rows * ($cell + $pad + $label)
  $can = New-Canvas $cw $chh
  $g = [System.Drawing.Graphics]::FromImage($can)
  $font = Get-Font 13
  $br = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(200, 0, 0))
  for ($i = 0; $i -lt $files.Count; $i++) {
    $cx = ($i % $cols) * ($cell + $pad); $cy = [Math]::Floor($i / $cols) * ($cell + $pad + $label)
    $im = Get-CropFill $files[$i].FullName $cell $cell
    $g.DrawImage($im, $cx, $cy)
    $im.Dispose()
    $g.DrawString($files[$i].Name, $font, $br, $cx + 3, $cy + $cell + 3)
  }
  $g.Dispose()
  Save-Jpeg $can $Job.out 88
  Write-Output ("[OK] {0} 张 -> {1}" -f $files.Count, $Job.out)
}

# ---------- 出图：封面 + 单图 + 拼图 ----------
function Invoke-Build {
  param($Job)
  $ImgW = 1080; if ($Job.width) { $ImgW = [int]$Job.width }
  $ImgH = 1440; if ($Job.height) { $ImgH = [int]$Job.height }
  $srcs = @($Job.src_files)
  $idx = @{}
  for ($i = 0; $i -lt $srcs.Count; $i++) { $idx[$i + 1] = $srcs[$i] }
  $outDir = $Job.out_dir
  if (-not (Test-Path -LiteralPath $outDir)) { New-Item -ItemType Directory -Path $outDir -Force | Out-Null }
  $used = New-Object System.Collections.Generic.List[int]
  if ($Job.cover) { $used.Add([int]$Job.cover) }
  foreach ($s in @($Job.singles)) { $used.Add([int]$s) }
  foreach ($c in @($Job.collages)) { foreach ($n in @($c[1])) { $used.Add([int]$n) } }
  if ($used.Count -ne ($used | Select-Object -Unique).Count) { throw "源图被重复使用: $(($used | Sort-Object) -join ', ')" }

  # 封面
  $cov = Get-CropFill $idx[[int]$Job.cover] $ImgW $ImgH
  $g = [System.Drawing.Graphics]::FromImage($cov)
  $gh = [int]($ImgH * 0.52)
  $rectY = $ImgH - $gh
  $rect = New-Object System.Drawing.Rectangle(0, $rectY, $ImgW, $gh)
  $grad = New-Object System.Drawing.Drawing2D.LinearGradientBrush($rect, [System.Drawing.Color]::FromArgb(0, 0, 0, 0), [System.Drawing.Color]::FromArgb(235, 0, 0, 0), 90)
  $g.FillRectangle($grad, $rect)
  $lines = @($Job.cover_lines)
  $size = if ($lines.Count -ge 3) { 78 } else { 88 }
  $font = Get-Font $size
  $br = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::White)
  $y = $ImgH - [int]($lines.Count * ($size + 24)) - 60
  $y = [int]$y
  foreach ($ln in $lines) { $g.DrawString($ln, $font, $br, 48, $y); $y += ($size + 24) }
  if ($Job.cover_sub) {
    $sf = Get-Font 34
    $sb2 = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(235, 235, 235))
    $g.DrawString($Job.cover_sub, $sf, $sb2, 48, $ImgH - 52)
  }
  $g.Dispose()
  Save-Jpeg $cov (Join-Path $outDir "商铺点评笔记_封面.jpg")

  # 单图
  $n = 1
  foreach ($s in @($Job.singles)) {
    $im = Get-CropFill $idx[[int]$s] $ImgW $ImgH
    Save-Jpeg $im (Join-Path $outDir ("单图_{0}.jpg" -f $n))
    $im.Dispose(); $n++
  }

  # 拼图
  $m = 1
  foreach ($c in @($Job.collages)) {
    $nums = @($c[1]); $layout = [string]$c[0]
    $can = New-Canvas $ImgW $ImgH 255
    $g = [System.Drawing.Graphics]::FromImage($can)
    if ($layout -eq "tb2") {
      $im = Get-CropFill $idx[[int]$nums[0]] $ImgW ([int]($ImgH / 2)); $g.DrawImage($im, 0, 0); $im.Dispose()
      $halfH = [int]($ImgH / 2)
      $restH = $ImgH - $halfH
      $im = Get-CropFill $idx[[int]$nums[1]] $ImgW $restH; $g.DrawImage($im, 0, $halfH); $im.Dispose()
    } elseif ($layout -eq "t1b2") {
      $th = [int]($ImgH / 2); $bh = $ImgH - $th
      $im = Get-CropFill $idx[[int]$nums[0]] $ImgW $th; $g.DrawImage($im, 0, 0); $im.Dispose()
      $halfW = [int]($ImgW / 2)
      $im = Get-CropFill $idx[[int]$nums[1]] $halfW $bh; $g.DrawImage($im, 0, $th); $im.Dispose()
      $restW = $ImgW - $halfW
      $im = Get-CropFill $idx[[int]$nums[2]] $restW $bh; $g.DrawImage($im, $halfW, $th); $im.Dispose()
    } elseif ($layout -eq "t2b1") {
      $th = [int]($ImgH / 2); $bh = $ImgH - $th
      $halfW2 = [int]($ImgW / 2)
      $im = Get-CropFill $idx[[int]$nums[0]] $halfW2 $th; $g.DrawImage($im, 0, 0); $im.Dispose()
      $restW2 = $ImgW - $halfW2
      $im = Get-CropFill $idx[[int]$nums[1]] $restW2 $th; $g.DrawImage($im, $halfW2, 0); $im.Dispose()
      $im = Get-CropFill $idx[[int]$nums[2]] $ImgW $bh; $g.DrawImage($im, 0, $th); $im.Dispose()
    } else {
      $im = Get-CropFill $idx[[int]$nums[0]] $ImgW $ImgH; $g.DrawImage($im, 0, 0); $im.Dispose()
    }
    $g.Dispose()
    Save-Jpeg $can (Join-Path $outDir ("mix_{0}.jpg" -f $m))
    $can.Dispose(); $m++
  }
  Write-Output ("[OK] 源图 {0} 张 -> 成品 {1} 图" -f $srcs.Count, (1 + @($Job.singles).Count + @($Job.collages).Count))
}

# ---------- 能力探针 ----------
function Invoke-Probe {
  $tmp = [System.IO.Path]::GetTempFileName() + ".jpg"
  try {
    $b = New-Canvas 1080 1440 240
    $g = [System.Drawing.Graphics]::FromImage($b)
    $pen = New-Object System.Drawing.Pen([System.Drawing.Color]::Black, 4)
    $g.DrawRectangle($pen, 60, 60, 960, 1320)
    $pen.Dispose()
    $g.Dispose()
    Save-Jpeg $b $tmp 90
    Write-Output ("[OK] .NET System.Drawing 出图通过: " + $tmp)
  } catch {
    Write-Output ("[NG] .NET 出图失败: " + $_.Exception.Message)
  } finally {
    if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Force }
  }
}

# ---------- 入口 ----------
$j = Get-Job $Job
switch ($j.cmd) {
  "build" { Invoke-Build $j }
  "contact_sheet" { Invoke-ContactSheet $j }
  "dedup" { Invoke-Dedup $j }
  "probe" { Invoke-Probe }
  default { throw "未知命令: $($j.cmd)" }
}