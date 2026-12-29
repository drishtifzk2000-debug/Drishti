#!/bin/bash
# Joins the 4 rendered YouTube parts into one full vlog (no per-part hooks after part 1, no end screens/cards).
# Usage: join-full.sh <p1_silent.mp4> <p2> <p3> <p4> <p1_sfx.wav> <p2> <p3> <p4> <out.mp4>
# Part 1: 0-57.533 s (end screen dropped) | Part 2: 5.6-40.3 (hook + end screen dropped)
# Part 3: 5.5-47.7 (hook dropped)          | Part 4: 5.8-40.5 (hook dropped). One continuous lo-fi bed (sound.py).
set -e; T=$(mktemp -d)
ffmpeg -nostdin -loglevel error -y -i "$1" -i "$2" -i "$3" -i "$4" -i "$5" -i "$6" -i "$7" -i "$8" -filter_complex "\
[0:v]trim=start_frame=0:end_frame=1726,setpts=PTS-STARTPTS[v0];[1:v]trim=start_frame=168:end_frame=1209,setpts=PTS-STARTPTS[v1];\
[2:v]trim=start_frame=165:end_frame=1431,setpts=PTS-STARTPTS[v2];[3:v]trim=start_frame=174:end_frame=1215,setpts=PTS-STARTPTS[v3];\
[4:a]atrim=0:57.5333,asetpts=PTS-STARTPTS[a0];[5:a]atrim=5.6:40.3,asetpts=PTS-STARTPTS[a1];[6:a]atrim=5.5:47.7,asetpts=PTS-STARTPTS[a2];[7:a]atrim=5.8:40.5,asetpts=PTS-STARTPTS[a3];\
[v0][a0][v1][a1][v2][a2][v3][a3]concat=n=4:v=1:a=1[v][a]" -map "[v]" -map "[a]" -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a pcm_s16le $T/j.mkv
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 $T/j.mkv)
python3 "$(dirname "$0")/sound.py" $T $D >/dev/null
ffmpeg -nostdin -loglevel error -y -i $T/j.mkv -i $T/lofi.wav -filter_complex "[0:a]volume=0.8[s];[1:a]volume=0.45[m];[s][m]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-16:TP=-1.5,alimiter=limit=0.95[a]" -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -movflags +faststart "$9"
