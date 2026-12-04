# QC Report: final_video.mp4

## (c) File sanity

- PASS: video stream present (h264)
- PASS: audio stream present (aac)
- INFO: duration = 92.033s, file size = 258671619 bytes
- PASS: duration matches expected 92.030s (diff 0.003s)

## (d) Resolution / fps / aspect ratio

- PASS: resolution = 1920x1080 (expected 1920x1080)
- PASS: frame rate = 30.000 fps (expected 30.0)
- PASS: aspect ratio = 1.7778 (~16:9)

## (a) Black-frame detection

- PASS: no sustained black frames detected

## (b) Loudness / true peak / clipping

- INFO: integrated loudness = -14.00 LUFS
- PASS: integrated loudness within 1.5 LU of -14 LUFS target
- INFO: true/sample peak = -2.20 dB
- PASS: no clipping detected (peak <= -0.1 dB)
- INFO: loudness range (LRA) = 4.20 LU

## Overall

**PASS**

