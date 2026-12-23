cd /tmp/claude-0/s/286039422077/scratchpad/w; . v/bin/activate
python src/render.py final out/fin 1920 1 2 s1a s1b > out/r1.txt 2>&1 & python src/render.py final out/fin 1920 1 2 s6 > out/r2.txt 2>&1 & wait
ls out/fin/????.exr | wc -l; mkdir -p out/s2; X="-c:v libx264 -preset veryfast -crf 6 -pix_fmt yuv444p"
ffmpeg -y -loglevel error -i out/seg/0.mkv -vf "trim=start_frame=96,setpts=PTS-STARTPTS" $X out/s2/2.mkv & ffmpeg -y -loglevel error -i out/seg/4.mkv -vf "trim=end_frame=34,setpts=PTS-STARTPTS" $X out/s2/6.mkv & wait
cp out/seg/1.mkv out/s2/3.mkv; cp out/seg/2.mkv out/s2/4.mkv; cp out/seg/3.mkv out/s2/5.mkv
for r in "0 0 48" "1 48 96" "7 624 672" "8 672 720"; do set -- $r; python src/post.py out/s2/$1.mkv 3840 $2 $3 > out/s2/$1.log 2>&1 & done; wait
for i in 0 1 2 3 4 5 6 7 8; do echo "file '$PWD/out/s2/$i.mkv'"; done > out/s2/l.txt
C="-profile:v high -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 320k -t 30 -movflags +faststart"; I="-f concat -safe 0 -i out/s2/l.txt -i out/music_m.wav -map 0:v -map 1:a"
ffmpeg -y -loglevel error $I -c:v libx264 -preset medium -crf 19 -maxrate 40M -bufsize 60M -vf "scale=out_color_matrix=bt709:out_range=tv" $C out/spotify_spot_4K.mp4
ffmpeg -y -loglevel error $I -c:v libx264 -preset medium -crf 20 -maxrate 12M -bufsize 20M -vf "scale=1920:1080:flags=lanczos:out_color_matrix=bt709:out_range=tv" $C out/spotify_spot_1080p.mp4
grep -hE "Traceback|Error:" out/r?.txt out/s2/*.log; ls -la out/*.mp4
