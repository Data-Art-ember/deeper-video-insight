# Roadmap

The current release is the local, evidence-first pipeline. The next work is about orchestration and measurement, not more image processing.

## Next

- A shared adapter for CLI models that accepts one video plus caption and returns the review JSON.
- A quota and cost meter that reads real usage before and after a run.
- A 50 to 100 clip test set with mixed audio, fast subtitles, diagrams and conflicting sources.
- A quality report that compares two models on the same prompt, clip and schema.

## Later

- Optional hosted video-native path, with a per-video cost estimate before the run.
- Better text tracking for overlay shown under one second.
- A small dashboard over `QA.jsonl` for a whole project.
- Linux and WSL2 validation.

## Not planned

- Shipping model weights.
- A default cloud call.
- Automatic brand lists without evidence.
- A single summary that hides its sources.

Open an issue if your use case needs a different order.
