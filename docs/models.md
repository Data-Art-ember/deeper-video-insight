# Models and licences

DVI ships code, not weights. This page lists what you must fetch and what you must check before deployment.

## Cohere Transcribe 2.0

| | |
|---|---|
| Role | Speech to text with word timestamps |
| Size | About 4 GiB |
| Licence | Apache-2.0 |
| Source | [CohereLabs/cohere-transcribe-2.0](https://huggingface.co/CohereLabs/cohere-transcribe-2.0) |
| Pinned revision | `48365bd792a8542f8a833ee468c261106a9dc80d` |
| Runtime | CPU float32, Transformers |

`download_models.py` fetches this revision and verifies the SHA-256 of `model.safetensors`. If the checksum fails, stop. Do not bypass it.

The model card and the licence on Hugging Face are authoritative. This repository does not grant rights to the weights.

## BS-RoFormer, optional

| | |
|---|---|
| Role | Separate voice from music when speech is hard to recognise |
| Size | About 610 MiB |
| Default | Off (`--separation never`) |
| Source | [model repository](https://github.com/TRvlvr/model_repo/releases) |

In a controlled test on a 78-second clip, separation added 441 seconds and changed four words out of 344. Keep it as a fallback, not a default.

## Removed models

Pyannote, OmniShotCut, LFM3-VL and Granite Docling were tested and removed. Reasons:

- Pyannote merged three speakers into two and did not improve the transcript.
- OmniShotCut produced thousands of near-duplicate frames before speech review.
- LFM3-VL and Granite Docling misread Vietnamese names and ran slower than the review flow.

These components are excluded from the default installation.

## FFmpeg

Most builds are LGPL or GPL depending on the flags. If you redistribute a binary, check its licence. DVI calls `ffmpeg` and `ffprobe` as external programs.

## Python packages

`requirements.lock.txt` pins the tested set. `portable/setup.sh` uses the macOS arm64 lock on that platform and the generic file elsewhere.

## Commercial use

The MIT licence covers this repository's code. It does not cover model weights, source videos, fonts or private data. Check each one separately.
