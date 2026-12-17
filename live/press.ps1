# Original Silverville printed matter for use as a single Blender texture.
Add-Type -AssemblyName System.Drawing
$ErrorActionPreference = 'Stop'
$image = [System.Drawing.Bitmap]::new(2048,2048)
$g = [System.Drawing.Graphics]::FromImage($image)
$g.SmoothingMode = 'AntiAlias'
$g.TextRenderingHint = 'AntiAliasGridFit'
$g.Clear([System.Drawing.Color]::FromArgb(231,219,191))
$center = [System.Drawing.StringFormat]::new()
$center.Alignment = 'Center'
$center.LineAlignment = 'Center'
$cream = 'f4e6c5'
$gold = 'e2b264'
$ink = '1e2b2e'

function Get-PressBrush([string]$hex) {
    return [System.Drawing.SolidBrush]::new([System.Drawing.ColorTranslator]::FromHtml('#'+$hex))
}
function Set-PressField($color, $x, $y, $w, $h) {
    $brush=Get-PressBrush $color
    $g.FillRectangle($brush,[single]$x,[single]$y,[single]$w,[single]$h)
    $brush.Dispose()
}
function Set-PressDisk($color, $x, $y, $w) {
    $brush=Get-PressBrush $color
    $g.FillEllipse($brush,[single]$x,[single]$y,[single]$w,[single]$w)
    $brush.Dispose()
}
function Set-PressType($words, $x, $y, $size, $color, $family='Georgia') {
    $font = [System.Drawing.Font]::new($family, [single]$size, [System.Drawing.FontStyle]::Regular, [System.Drawing.GraphicsUnit]::Pixel)
    $brush = Get-PressBrush $color
    $g.DrawString([string]$words, $font, $brush, [single]$x, [single]$y, $center)
    $font.Dispose()
    $brush.Dispose()
}

$names = 'The Island','ORCHARDS','City & Hill','The Architect','Vol. III','RIVER SONGS','Maps','The North','Bird Atlas','The Passage','Notes on Light','Silver Creek','Field Guide','Letters','The Valley','Journeys'
$colors = '702d27','304838','bd743d','2a464a','90503d','bcaa81','26483e','3e494d','485876','772326','944132','47333b','1c4040','76452a','50634f','b88235'
for($i=0; $i -lt 16; $i++){
    $state = $g.Save()
    $g.TranslateTransform(128*$i, 0)
    $color=$colors[$i]
    $type=if ($i -in 5,15,2) {$ink} else {$cream}
    Set-PressField $color 0 0 128 768
    Set-PressField $ink 0 0 5 768
    Set-PressField $gold 10 0 1 768
    foreach ($y in 25,32,680,692,740){Set-PressField $type 12 $y 103 3}
    Set-PressType ('0'+($i+1)) 64 713 23 $type
    Set-PressType 'SV' 64 73 29 $type
    if ($i%3 -eq 1) {
        Set-PressField $type 10 155 108 306
        Set-PressType ($names[$i].Replace(' ',"`n")) 64 315 18 $color
        Set-PressType 'II' 64 595 36 $type
    } else {
        $g.TranslateTransform(64,361)
        $g.RotateTransform(90)
        Set-PressType $names[$i] 0 0 (36+($i%4)*5) $type
        Set-PressType 'N O R T H   Q U A Y' 5 41 13 $type 'Arial'
    }
    $g.Restore($state)
}
# Two rows of five landscape lithographs. Coordinates in a local 408 x 520 frame.
$headlines='SILVERVILLE','THE QUAY','NORTH BANK','ORCHARD','SILVER CREEK','THE ARCADE','BLUE HOUR','UPSTREAM','FOUNDRY','RIVER ROOM'
for($i=0; $i -lt 10; $i++){
    $state=$g.Save()
    $g.TranslateTransform(408*($i%5), (768+520*[Math]::Floor($i/5)))
    $water=@('285656','306270','3a435a','3b503e','235467')[$i%5]
    $dusk=@('eac48a','c47649','96a1a6','dfa373','e5bea2')[$i%5]
    $sun=@('cf552d','ffcb76','e89f47','ba4022','e16138')[$i%5]
    Set-PressField $cream 0 0 408 520
    Set-PressField $dusk 23 23 362 343
    Set-PressDisk $sun (65+($i*59)%163) 44 135
    for($k=0; $k -lt 362; $k++){
        $y=181+24*[Math]::Cos(($k+$i*33)*.025)+7*[Math]::Sin($k*.076)
        Set-PressField '92705b' (23+$k) $y 1.5 (241-$y)
    }
    for($j=0; $j -lt 17; $j++){
        $h=31+(($j*31+$i*29)%85)
        $u=32+$j*20
        Set-PressField $water $u (263-$h) 18 $h
        for($k=0; $k -lt ($h-7)/8; $k++){Set-PressField $dusk ($u+4) (252-$k*8) 9 3}
    }
    Set-PressField $water 23 250 362 111
    Set-PressField $ink 23 221 362 9
    for($j=0; $j -lt 356; $j++){
        $h=[Math]::Sin($j/356*[Math]::PI)
        $y=219-121*$h
        Set-PressField $ink (26+$j) $y 2 5
        if($j%14 -eq 0){Set-PressField $ink (26+$j) $y 1.6 (224-$y)}
    }
    for($j=0; $j -lt 26; $j++){
        Set-PressField $dusk (51+(($j*61+$i*47)%222)) (255+(($j*41)%103)) (11+($j%7)*8) 2
    }
    Set-PressType $headlines[$i] 204 414 38 $ink
    Set-PressField $gold 76 451 256 2
    Set-PressType 'S I L V E R V I L L E    /    1 9 8 6' 204 477 16 $ink 'Arial'
    $g.Restore($state)
}
# Coffee tins, bottle labels, and linen paper bands.
for($i=0; $i -lt 8; $i++){
    $state=$g.Save()
    $g.TranslateTransform($i*256,1808)
    $type=if ($i%3 -eq 0) {$cream} else {$ink}
    $paper=if ($i%3 -eq 0) {$colors[$i]} else {$cream}
    Set-PressField $paper 0 0 256 240
    foreach($y in 10,16,220,226){Set-PressField $gold 9 $y 238 3}
    Set-PressType 'S I L V E R' 128 49 21 $type
    Set-PressDisk $colors[($i+4)%16] 86 73 84
    Set-PressType 'R' 128 114 54 $cream
    Set-PressType (@('Reserve','Citrus','Coffee','Orchard')[$i%4]) 128 184 29 $type
    $g.Restore($state)
}
$image.Save((Join-Path (Get-Location) 'assets/pbr/press.png'),[System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose()
$image.Dispose()
$center.Dispose()
