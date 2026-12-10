# SynthID & C2PA Watermark Removal Benchmark (Images, Video & Audio)

> **Disclosure:** This repository is maintained by the developer of [RemoveSynthID](https://removesynthid.app) to publish reproducible first-party ablation data, failed baselines, objective FFmpeg quality metrics, and SHA-256 verifiable before/after test files. Pull requests with independent detector checks, additional sample sets, or corrections to competitor specifications are welcome.

Most online discussions blur two very different provenance mechanisms:

1. **C2PA / EXIF / XMP Metadata** — container headers attached beside the media bytes (e.g., `JUMBF`, `urn:c2pa`, `trainedAlgorithmicMedia`). Stripping them is **100% deterministic** and requires zero pixel distortion.
2. **Invisible Pixel / Frame / Audio Watermarks (Google SynthID)** — frequency-domain and spectrogram patterns embedded directly inside decoded pixels, video frames, and audio waveforms. Standard metadata stripping, cropping, JPEG re-saving, and FFmpeg re-encoding leave SynthID intact.

Full live report with 100% zoom crops and audio spectrograms: **[removesynthid.app/benchmarks](https://removesynthid.app/benchmarks)**.

---

## 1. 2026 SynthID & C2PA Tooling Comparison

*Based on publicly documented features and pricing as of December 2026. Pricing and limits change frequently — open a PR if any row is outdated.*

| Tool | Scope | Processing Model | Free Tier | Sign-In Required? | Best Suited For |
| --- | --- | --- | --- | --- | --- |
| **[ExifTool](https://exiftool.org/)** (CLI) | C2PA / EXIF / XMP metadata only | 100% local CLI | Free & open source | No | Lossless batch metadata stripping for photographers & pipelines (does not alter SynthID pixels) |
| **[c2patool](https://opensource.contentauthenticity.org/)** (CAI CLI) | C2PA inspect & sign | 100% local CLI | Free & open source | No | Cryptographic C2PA manifest inspection and signing |
| **[Content Credentials Verify](https://verify.contentauthenticity.org/)** | C2PA verification | Web verifier | Free | No | Official deterministic check that a C2PA manifest exists or has been removed |
| **[Google Gemini / SynthID Detector](https://gemini.google.com/)** | Official SynthID verification | Google cloud | Free | Google account | Ground-truth verification of pixel, video frame, and SynthID Audio watermarks |
| **[RemoveSynthID.app](https://removesynthid.app)** | C2PA + SynthID (Images, Video 1–60s, Audio ≤5 min) | Hybrid: **100% local** scanning & `/c2pa-remover`; **ephemeral encrypted cloud** for full SynthID reconstruction | Unlimited local scan + unlimited local C2PA strip + 1st full image removal free; paid packs from $4.90 / plans from $9/mo ($1 1-day trial) | Only for paid/full SynthID downloads | Creators who want free local C2PA cleanup when metadata is the only issue, plus verified video+audio (up to 60s) & image SynthID removal |
| **RemoveSynthID.io** | C2PA + SynthID (Images & Video ≤30s) | Web service | Free scan + 1st free image; paid plans/packs | Yes for downloads | Short clips (≤30s) and image watermark cleanup |
| **Photoshop / Lightroom Export Settings** | Prevent writing Adobe C2PA | Local desktop app | Included with Adobe CC | Adobe ID | Preventing new false-positive "AI Info" tags on lightly retouched real photos |

---

## 2. First-Party Ablation Results (Dataset v1.0 — Tested Dec 9, 2026)

Every run below was verified against external official detectors rather than an internal metadata scanner:
- **Images**: Verified on [OpenAI Verify](https://openai.com/research/verify/) (reports both C2PA Content Credentials and embedded invisible watermark signals) + C2PA Viewer.
- **Google Veo Video + Audio**: Verified on [Google Gemini's official SynthID verifier](https://gemini.google.com/), which scores video frames and audio tracks separately.

### 2.1 Image Ablation (1024×576 Dense-Text Stress Sample)

| Run | Transform / Pipeline | C2PA / EXIF | Official Detector (OpenAI Verify) | Objective Quality vs Original |
| --- | --- | --- | --- | --- |
| 0 | Local 1:1 canvas strip (`/c2pa-remover`) | Cleared | **Still detected** (pixel watermark intact) | **PSNR 46.84 dB · SSIM 0.9931** |
| 1 | Elastic non-rigid grid warp + 0.8° rotate + 2% crop | Cleared | **Still detected** | Near-original |
| 2 | 0.65× downsample → JPEG Q65 → 1× + USM sharpen | Cleared | **Still detected** | Slightly soft |
| 3 | 1.8° rotate + 4% crop + color shift + film grain | Cleared | **Still detected** | Visible grain |
| 4 | Heavy chroma subsampling + double DCT pass | Cleared | **Still detected** | Mild banding |
| 5 | Aggressive browser-side spatial + noise stack | Cleared | **Still detected** | Noticeable degradation |
| 6 | Cloud `z-image/turbo` i2i (`strength=0.12`) | Cleared | **Still detected** | High text fidelity |
| 7 | 0.5× downsample → `AuraSR` 2× neural upscale | Cleared | **Still detected** | High text fidelity |
| **8 (Prod)** | **`z-image/turbo` i2i (`strength=0.18`, 8 steps) + local dimension restore** | **Cleared** | **Not detected** | **PSNR 27.30 dB · SSIM 0.8637** |

### 2.2 Google Veo Video + Audio Ablation (1280×720 · 24 fps · H.264 + AAC)

| Run | Video Pipeline | Audio Pipeline | Gemini Verifier (Video) | Gemini Verifier (Audio) |
| --- | --- | --- | --- | --- |
| `v1` | Lossless C2PA strip only | Original AAC untouched | Detected (0:00–0:10) | Detected (0:00–0:10) |
| `v1b` | Lossless C2PA strip only | Audio removed (muted) | Detected (0:00–0:10) | N/A |
| `v2` | Standard FFmpeg H.264 re-encode | Standard FFmpeg AAC re-encode | Detected (0:00–0:10) | Detected (0:00–0:10) |
| `v3` | FlashVSR+ (360p → 720p 2×) | Mild pitch + filter + Opus 32k | Detected (0:00–0:04) | Detected (0:00–0:04) |
| `v4` | SeedVR2 (360p → 720p 2×) | Stronger pitch + reverb + Opus 20k | **Not detected** | Still detected (0:00–0:04) |
| `v6` | SeedVR2 (360p → 720p 2×) | Demucs 6-stem separation & remix | **Not detected** | Still detected (0:00–0:04) |
| `v7` | SeedVR2 (360p → 720p 2×) | STFT Griffin-Lim phase resynthesis | **Not detected** | Still detected (0:00–0:04) |
| `v8` | SeedVR2 (360p → 720p 2×) | 80-bin Mel spectrogram resynthesis | **Not detected** | Still detected (0:00–0:04) |
| **`v9` (Prod)** | **SeedVR2 (360p → 720p 2×, H.264)** | **`resemble-enhance` neural diffusion vocoder** | **Not detected** | **Not detected** |

**Objective quality on `v9` vs original 4s 720p Veo clip (timebase-aligned FFmpeg):**
- **Video**: `PSNR 36.60 dB` (Y: `34.96 dB`, U: `47.60 dB`, V: `47.54 dB`), `SSIM 0.9526` (Y: `0.9353`), **`VMAF 70.63`**.
- **Audio (EBU R128)**: `-25.0 LUFS` (`LRA 7.5 LU`, stereo) → `-22.2 LUFS` (`LRA 10.6 LU`, mono WAV).

---

## 3. Documented Limitations & Tradeoffs

We explicitly publish failure modes and tradeoffs alongside passing metrics:

1. **Tiny typography softening on full image passes**: In our 1024×576 stress test, portraits, hair, lighting, and desk icons stay sharp, but dense 8–10 px monitor code text softens under diffusion reconstruction (`strength=0.18`). When a file only carries C2PA metadata (e.g., Photoshop Generative Fill or Adobe Firefly), use a pure 1:1 metadata strip (`46.84 dB PSNR`, zero text distortion) instead.
2. **720p video output cap**: Inputs larger than 360p short-side are normalized before 2× SeedVR2 reconstruction to 720p MP4 (1–60s clips). Native 4K/1080p masters downscale to 720p.
3. **Mono audio & ambient denoising**: Neural diffusion vocoding (`resemble-enhance`) was the only tested method that cleared SynthID Audio, but it outputs mono audio and aggressively denoises steady background ambience (e.g., ocean surf) while preserving speech harmonics.
4. **Visible corner logos are not erased**: Visible Gemini sparkle or Veo corner marks sit in visible artwork pixels and are intentionally left untouched.
5. **No permanent guarantee against closed classifiers**: Clearing metadata and embedded watermarks does not prevent platforms from running independent visual/semantic classifiers or deploying updated future SynthID encoders.

---

## 4. Architecture & Privacy Boundary

RemoveSynthID separates deterministic local operations from signal-level reconstruction:

- **100% Local in Browser (Zero Upload, Free Forever)**:
  - Provenance byte scanning ([`/synthid-detector`](https://removesynthid.app/synthid-detector)) for images, video, and audio.
  - Pure 1:1 C2PA / EXIF / XMP stripping ([`/c2pa-remover`](https://removesynthid.app/c2pa-remover)).
- **Ephemeral Encrypted Cloud (Full SynthID Removal Only)**:
  - **Images**: Sent over encrypted HTTPS and processed strictly in memory; never written to disk, storage buckets, or logs; restored locally to original dimensions and format.
  - **Video & Audio**: Uploaded over encrypted HTTPS to temporary transit storage while frames and audio run in parallel; input files are deleted on job completion/failure and finished downloads auto-delete within 2 hours. Never archived or used for model training.

---

## 5. Reproduce Locally

All six before/after sample files are publicly hosted at `https://removesynthid.app/benchmarks/` with SHA-256 digests:

| File | SHA-256 |
| --- | --- |
| [`sample-image-before.jpg`](https://removesynthid.app/benchmarks/sample-image-before.jpg) | `daf33b8cfe3d106768f92d65881ee2e1b311fe8e2387f8dd3fe30e89cf4fb11d` |
| [`sample-image-after.jpg`](https://removesynthid.app/benchmarks/sample-image-after.jpg) | `90d3ac5f3683fb5d632c4c7a97631aea742c1b659046a16e3e4df6e4c0f881b2` |
| [`sample-video-before.mp4`](https://removesynthid.app/benchmarks/sample-video-before.mp4) | `763c92919d0b12807b1d34452c16a46964fe0ee53520a54ed33d95c4f4c0d60f` |
| [`sample-video-after.mp4`](https://removesynthid.app/benchmarks/sample-video-after.mp4) | `b5c01d21ffa61b1420b047dbe68046884a2f19f611afa053a6b551b79ef7c64e` |
| [`sample-audio-before.wav`](https://removesynthid.app/benchmarks/sample-audio-before.wav) | `7f4254a2e118da642104c3141b80c947bffcc5f78a3ddfeffb7acaa0831f0d6c` |
| [`sample-audio-after.wav`](https://removesynthid.app/benchmarks/sample-audio-after.wav) | `4ab9f9de1a872afe1634300b9470de0a2072ecfeffae4e8f4a4b9bef972a9b9e` |

Download any pair and run the included verification script (requires Python 3 and FFmpeg):

```bash
curl -sLO https://removesynthid.app/benchmarks/sample-image-before.jpg
curl -sLO https://removesynthid.app/benchmarks/sample-image-after.jpg
python3 scripts/verify_benchmarks.py compare-image sample-image-before.jpg sample-image-after.jpg

curl -sLO https://removesynthid.app/benchmarks/sample-video-before.mp4
curl -sLO https://removesynthid.app/benchmarks/sample-video-after.mp4
python3 scripts/verify_benchmarks.py compare-video sample-video-before.mp4 sample-video-after.mp4

curl -sLO https://removesynthid.app/benchmarks/sample-audio-before.wav
curl -sLO https://removesynthid.app/benchmarks/sample-audio-after.wav
python3 scripts/verify_benchmarks.py compare-audio sample-audio-before.wav sample-audio-after.wav
```

You can also upload the downloaded `before` and `after` files directly to [Google Gemini](https://gemini.google.com/), [OpenAI Verify](https://openai.com/research/verify/), or [Content Credentials Verify](https://verify.contentauthenticity.org/) to verify detection independently.

## Responsible Use

This benchmark and associated tooling are intended for managing files you generated or own, resolving false-positive AI labels on edited photography, and studying provenance robustness. Do not use watermark removal to deceive others, infringe rights, or evade legally mandated AI disclosures.
