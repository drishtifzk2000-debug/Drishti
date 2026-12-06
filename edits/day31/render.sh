#!/bin/bash
set -e
V="$1"; OUT="$2"; ASS="$3"
# zoom factor over time: hook push-out, Aaloo punch-in, slow push on "wait karo"
Z="if(lt(t,4.2),1+0.08*(1-t/4.2),if(between(t,8.8,11.5),1+0.14*min(1,(t-8.8)/0.25)*min(1,(11.5-t)/0.3),if(between(t,17.5,20.4),1+0.07*(t-17.5)/2.9,if(between(t,20.4,20.8),1.07*(1-(t-20.4)/0.4)+(t-20.4)/0.4,1))))"
ffmpeg -y -hide_banner -v warning -stats -i "$V" -filter_complex "\
[0:v]fps=30,scale=w='trunc(1080*($Z)/2)*2':h='trunc(1920*($Z)/2)*2':eval=frame:flags=lanczos,\
crop=1080:1920:x='(iw-1080)*0.45':y='(ih-1920)*0.5',setsar=1,\
eq=contrast=1.07:brightness=0.015:saturation=1.15:gamma=1.02,\
colorbalance=rs=0.03:gs=0.0:bs=-0.03:rm=0.03:bm=-0.02,\
unsharp=5:5:0.6:5:5:0.0,vignette=angle=PI/5,\
ass='$ASS',fade=t=in:st=0:d=0.25,fade=t=out:st=28.45:d=0.45,format=yuv420p[v];\
[0:a]highpass=f=85,afftdn=nf=-25,acompressor=threshold=-20dB:ratio=3:attack=5:release=80:makeup=2,\
loudnorm=I=-14:TP=-1.5:LRA=9,afade=t=in:d=0.1,afade=t=out:st=28.45:d=0.45,aresample=48000[a]" \
-map "[v]" -map "[a]" -c:v libx264 -preset slow -crf 18 -profile:v high -c:a aac -b:a 192k -movflags +faststart -t 28.9 "$OUT"
