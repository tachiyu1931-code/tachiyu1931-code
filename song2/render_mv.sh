#!/bin/bash
# MVを4分割して並列レンダリングし、音声と結合する
set -e
cd "$(dirname "$0")"
NF=$(python3 -c "import json; print(int((json.load(open('out/timing.json'))['total']-3)*30))")
N=4; STEP=$(( (NF + N - 1) / N ))
rm -f out/seg_*.mp4 out/segs.txt
for i in $(seq 0 $((N-1))); do
  F0=$((i*STEP)) F1=$(( (i+1)*STEP < NF ? (i+1)*STEP : NF )) SEGOUT=out/seg_$i.mp4 python3 mv.py > out/seg_$i.log 2>&1 &
done
wait
for i in $(seq 0 $((N-1))); do echo "file 'seg_$i.mp4'" >> out/segs.txt; done
ffmpeg -y -loglevel error -f concat -safe 0 -i out/segs.txt -i out/song.mp3 -c:v copy -c:a aac -b:a 256k -shortest out/mv.mp4
rm -f out/seg_*.mp4 out/seg_*.log out/segs.txt
echo "mv done"
