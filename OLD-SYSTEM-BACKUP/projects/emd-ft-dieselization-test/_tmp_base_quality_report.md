# QC Report: final_video.mp4

## (c) File sanity

- PASS: video stream present (h264)
- PASS: audio stream present (aac)
- INFO: duration = 258.867s, file size = 524925957 bytes

## (d) Resolution / fps / aspect ratio

- PASS: resolution = 1920x1080 (expected 1920x1080)
- PASS: frame rate = 30.000 fps (expected 30.0)
- PASS: aspect ratio = 1.7778 (~16:9)

## (a) Black-frame detection

- INFO: 9 black segment(s) detected, totaling 13.73s (5.3% of runtime)
-   - black from 40.6333s to 43.6333s (duration 3s)
-   - black from 75.1s to 76.0667s (duration 0.966667s)
-   - black from 76.3667s to 77.1333s (duration 0.766667s)
-   - black from 77.1667s to 77.8s (duration 0.633333s)
-   - black from 130.233s to 133.233s (duration 3s)
-   - black from 161.4s to 164.4s (duration 3s)
-   - black from 175.3s to 176.267s (duration 0.966667s)
-   - black from 176.567s to 177.333s (duration 0.766667s)
-   - black from 177.367s to 178s (duration 0.633333s)
- PASS: black-frame coverage is within tolerance (likely intentional fades)

## (b) Loudness / true peak / clipping

- INFO: integrated loudness = -15.40 LUFS
- PASS: integrated loudness within 1.5 LU of -14 LUFS target
- INFO: true/sample peak = -0.90 dB
- PASS: no clipping detected (peak <= -0.1 dB)
- INFO: loudness range (LRA) = 1.40 LU

## Overall

**PASS**

