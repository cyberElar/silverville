$ErrorActionPreference='Stop'
$folder=Join-Path (Get-Location).Path 'tmp\live'
$frames=Join-Path $folder 'frames'
$schedule=Get-Content -LiteralPath '.\live\edit.json' -Raw -Encoding UTF8 | ConvertFrom-Json
$n=[int](24*($schedule|Measure-Object -Property seconds -Sum).Sum)
$allFrames=Get-ChildItem -LiteralPath $frames -File -Filter '*.png'|Sort-Object Name
if($allFrames.Count -ne $n){throw "Expected $n frames, got $($allFrames.Count)"}
for($j=0;$j -lt $n;$j++) {if($allFrames[$j].Name -ne ('{0:0000}.png' -f $j) -or $allFrames[$j].Length -lt 16384){throw "Check frame $j"}}
& ffmpeg -nostdin -hide_banner -loglevel error -y -framerate 24 -i 'tmp/live/frames/%04d.png' -i 'tmp/live/ambience.wav' -map 0:v:0 -map 1:a:0 -vf 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p' -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:v libx264 -crf 17 -threads 6 -preset medium -movflags '+faststart' -c:a aac -b:a 224k -ar 48000 -metadata title='Silverville Live' -metadata comment='Original city study. Seven views of an animated river district.' -shortest 'tmp/live/verified.mp4'
if($LASTEXITCODE -ne 0){throw 'Encoding failed'}
& ffmpeg -nostdin -v error -xerror -i 'tmp/live/verified.mp4' -f null -
if($LASTEXITCODE -ne 0){throw 'Decode check failed'}
$stream=ffprobe -v error -show_entries 'stream=codec_name,nb_frames,r_frame_rate,width,height,duration,channels,sample_rate' -of json 'tmp/live/verified.mp4' | ConvertFrom-Json
if($stream.streams[0].nb_frames -ne $n -or $stream.streams[1].channels -ne 2 -or [Math]::Abs([double]$stream.streams[1].duration - ($n/24)) -gt 0.05) {throw 'Output not synchronized'}
Copy-Item -LiteralPath 'tmp\live\verified.mp4' -Destination '.\output\live\Silverville-Live.mp4'
$stream.streams|Format-Table codec_name,nb_frames,width,height,r_frame_rate,duration,channels,sample_rate
Get-FileHash -LiteralPath '.\output\live\Silverville-Live.mp4' -Algorithm SHA256|Format-List

