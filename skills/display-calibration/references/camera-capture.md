# Camera capture

Backends (ship folder-watch first + best of others):
- (c) Native camera app + transfer to watched folder (robust) — implemented.
- (a) Phone-as-webcam on Windows (compressed/auto-adjusted; check locks) — implemented via `WebcamBackend` (OpenCV), recommended app: Camo over USB.
- (b) Local HTTPS page on PC opened on phone (iOS Safari constraint support varies).
- (d) USB-tethered camera (high quality fallback).

Pipeline: lock exposure/ISO/focus/WB; prefer RAW/DNG; document loss if JPEG only.
Measurement: ArUco markers for ROI; average N frames; subtract black/ambient; flat-field;
linearise; camera->XYZ via fitted 3x3 matrix; avoid moire; reject clipped/low-SNR frames;
warn about reflections/ambient light. Guided setup: framing, exposure check, stability test (same patch x10 -> sigma). Refuse if sigma too high.
