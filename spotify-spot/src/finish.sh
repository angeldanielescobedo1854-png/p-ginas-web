# acabado 4K en 4 tramos paralelos + música -> máster
cd /tmp/claude-0/s/286039422077/scratchpad/w; . v/bin/activate; mkdir -p out/seg; rm -f out/seg/*
i=0; for r in "0 200" "200 370" "370 545" "545 720"; do set -- $r; python src/post.py out/seg/$i.mkv 3840 $1 $2 > out/seg/$i.log 2>&1 & i=$((i+1)); done; wait
for i in 0 1 2 3; do echo "file '$PWD/out/seg/$i.mkv'"; done > out/seg/l.txt
ffmpeg -y -loglevel error -i out/music.wav -af "volume=-2.2dB,aresample=192000,alimiter=limit=0.84:attack=2:release=60:level=false,aresample=48000" -c:a pcm_s24le out/music_m.wav
ffmpeg -y -loglevel error -f concat -safe 0 -i out/seg/l.txt -i out/music_m.wav -map 0:v -map 1:a -c:v libx264 -preset medium -crf 17 -maxrate 60M -bufsize 90M -profile:v high -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -vf "scale=out_color_matrix=bt709:out_range=tv" -c:a aac -b:a 320k -t 30 -movflags +faststart out/spotify_spot_4K.mp4
grep -hE "Error|Traceback" out/seg/*.log; ls -la out/*.mp4; ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration -of compact out/spotify_spot_4K.mp4
