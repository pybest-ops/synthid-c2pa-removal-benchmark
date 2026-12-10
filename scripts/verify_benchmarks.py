#!/usr/bin/env python3
"""
Standalone provenance inspection & objective media quality verification script.

Capabilities:
  1. Scan any local image, video, or audio file for deterministic C2PA (JUMBF)
     and IPTC/XMP AI provenance byte markers without uploading anything.
  2. Measure objective before/after quality metrics via FFmpeg:
     - Images: PSNR, SSIM, resolution, byte size
     - Video: timebase-aligned PSNR, SSIM, VMAF (if libvmaf is installed)
     - Audio: EBU R128 integrated loudness (LUFS) & loudness range (LRA)
  3. Print SHA-256 digests so results can be independently cross-checked.

Usage:
  python3 scripts/verify_benchmarks.py scan <file>
  python3 scripts/verify_benchmarks.py compare-image <before.jpg> <after.jpg>
  python3 scripts/verify_benchmarks.py compare-video <before.mp4> <after.mp4>
  python3 scripts/verify_benchmarks.py compare-audio <before.wav> <after.wav>
"""

from __future__ import annotations

import hashlib
import re
import subprocess
import sys
from pathlib import Path

C2PA_MARKERS = [b"JUMBF", b"urn:c2pa", b"contentcredentials", b"content_credentials"]
AI_META_MARKERS = [
    b"trainedAlgorithmicMedia",
    b"compositeWithTrainedAlgorithmicMedia",
    b"DigitalSourceType",
    b"Iptc4xmpExt:AODigitalSourceFileType",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def run_cmd(cmd: list[str]) -> str:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    return (proc.stdout or "") + "\n" + (proc.stderr or "")


def scan_file(path: Path) -> None:
    data = path.read_bytes()
    c2pa_hits = [m.decode() for m in C2PA_MARKERS if m in data]
    ai_hits = [m.decode() for m in AI_META_MARKERS if m in data]
    print(f"File:        {path}")
    print(f"Bytes:       {len(data):,}")
    print(f"SHA-256:     {sha256_file(path)}")
    print(f"C2PA hits:   {', '.join(c2pa_hits) if c2pa_hits else 'None (clean)'}")
    print(f"AI XMP/IPTC: {', '.join(ai_hits) if ai_hits else 'None (clean)'}")


def compare_image(before: Path, after: Path) -> None:
    print("=== Image Comparison ===")
    print(f"Before: {before} ({before.stat().st_size:,} bytes) sha256={sha256_file(before)}")
    print(f"After:  {after} ({after.stat().st_size:,} bytes) sha256={sha256_file(after)}")
    psnr_out = run_cmd(["ffmpeg", "-i", str(after), "-i", str(before), "-lavfi", "psnr", "-f", "null", "-"])
    ssim_out = run_cmd(["ffmpeg", "-i", str(after), "-i", str(before), "-lavfi", "ssim", "-f", "null", "-"])
    for line in (psnr_out + "\n" + ssim_out).splitlines():
        if "PSNR" in line and "average:" in line:
            print(line.strip())
        if "SSIM" in line and "All:" in line:
            print(line.strip())
    print("\n--- After-file metadata scan ---")
    scan_file(after)


def compare_video(before: Path, after: Path) -> None:
    print("=== Video Comparison (Aligned Timebases) ===")
    print(f"Before: {before} ({before.stat().st_size:,} bytes) sha256={sha256_file(before)}")
    print(f"After:  {after} ({after.stat().st_size:,} bytes) sha256={sha256_file(after)}")
    align = "[0:v]settb=AVTB,setpts=N/FRAME_RATE/TB[d];[1:v]settb=AVTB,setpts=N/FRAME_RATE/TB[r];"
    for metric in ("psnr", "ssim", "libvmaf"):
        out = run_cmd(["ffmpeg", "-i", str(after), "-i", str(before), "-lavfi", f"{align}[d][r]{metric}", "-f", "null", "-"])
        matched = [
            line.strip()
            for line in out.splitlines()
            if ("PSNR" in line and "average:" in line)
            or ("SSIM" in line and "All:" in line)
            or ("VMAF score:" in line)
        ]
        if matched:
            print(matched[-1])
        elif metric == "libvmaf":
            print("VMAF skipped (FFmpeg build may not include libvmaf)")
    print("\n--- After-file metadata scan ---")
    scan_file(after)


def compare_audio(before: Path, after: Path) -> None:
    print("=== Audio Loudness (EBU R128) Comparison ===")
    for label, path in (("Before", before), ("After", after)):
        out = run_cmd(["ffmpeg", "-i", str(path), "-af", "ebur128=framelog=quiet", "-f", "null", "-"])
        i_match = re.findall(r"I:\s+([-\d.]+\s+LUFS)", out)
        lra_match = re.findall(r"LRA:\s+([-\d.]+\s+LU)", out)
        print(
            f"{label:6s}: {path} ({path.stat().st_size:,} bytes) sha256={sha256_file(path)} "
            f"| Integrated={i_match[-1] if i_match else 'n/a'} | LRA={lra_match[-1] if lra_match else 'n/a'}"
        )


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__.strip())
        return 1
    cmd = sys.argv[1]
    if cmd == "scan":
        scan_file(Path(sys.argv[2]))
    elif cmd == "compare-image" and len(sys.argv) >= 4:
        compare_image(Path(sys.argv[2]), Path(sys.argv[3]))
    elif cmd == "compare-video" and len(sys.argv) >= 4:
        compare_video(Path(sys.argv[2]), Path(sys.argv[3]))
    elif cmd == "compare-audio" and len(sys.argv) >= 4:
        compare_audio(Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        print(__doc__.strip())
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
