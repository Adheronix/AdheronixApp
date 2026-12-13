# Raspberry Pi 5 CPU measurements — 14 December 2026

Motor battery OFF, no motor interface in the benchmark. Ten private stationary
1280×720 camera frames, three warmups, two inference threads. Models run
sequentially while the existing MediBox service remains active. Reports include
raw timings, shared frame digest and RSS. These are short-run latency checks,
not accuracy, long-duration thermal, navigation or medical validation.

| Model/runtime | Input | Timed iterations | Median | p95 | Peak RSS |
|---|---|---:|---:|---:|---:|
| AprilTag 3 + OpenCV validation, existing ArUco family | 1280×720 | 20 | 52.7 ms | 54.1 ms | 111 MiB |
| YOLO26n, NCNN FP32 | 320×320 letterbox | 20 | 21.9 ms | 27.7 ms | 113 MiB |
| Depth Anything V2 Small, CPU PyTorch | 448×252 | 10 | 1110.4 ms | 1131.5 ms | 628 MiB |
| NoMaD pretrained, CPU PyTorch | 96×96, 4 context + goal, 8 samples, 10 steps | 10 | 417.0 ms | 429.4 ms | 580 MiB |
| FastDepth | unavailable checkpoint | 0 | — | — | — |

The initial 518-short-edge Depth Anything experiment and exploratory runs
overlapped other benchmarking, so they are deliberately excluded. NoMaD uses the
author checkpoint and produces discarded trajectories; it is not an autonomous
controller here. The depth run ended at 79.85°C: cooling and sustained-load
measurements are still needed before making real-time performance claims.
The post-benchmark firmware reading was `throttled=0xe0000`: historical frequency
capping, throttling and soft-temperature-limit bits were set, with no current
low-bit flags. Their onset was not sampled per run, so these results cannot be
described as proven unthrottled performance or attributed solely to these runs.

`apriltag-sequential.json` retains the native-only baseline (41.4 ms median).
`apriltag-validated-sequential.json` measures the final dual-decode validation path
after intermittent candidate IDs were seen in the live room check. The next live
check rejected those candidates; no statistical false-positive rate is claimed.

AprilTag and YOLO26n are practical candidates for the fast perception path in
these measurements. Depth Anything 252 is unsuitable as a blocking safety-loop
dependency. NoMaD stays optional and outside motor control. **No winning depth
model is selected**: FastDepth weights could not be retrieved from the author's
server (HTTP and HTTPS connection timeouts), and no held-out environment depth
ground truth was supplied. Do not infer accuracy from successful inference.

Bed identity must come from the exact assigned marker; a COCO bed detection
does not verify a destination. Monocular depth does not establish collision-free
turns, missing obstacles, floor drops or medication-access safety.
