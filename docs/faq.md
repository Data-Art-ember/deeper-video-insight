# FAQ

## Does DVI send my video to a server?

No, not by default. Stages 1 to 4 run local programs. Stage 5 is an agent you choose. If you connect a hosted model, that model receives whatever you send. Review your adapter and the provider terms first.

## Why not use a video-native model directly?

You can. A model that watches and hears a clip can replace most of stages 1 to 5. We tested that path and it worked on short clips. It also costs money per video, hides how frames were sampled and makes later Q&A depend on the provider.

DVI stays useful when you need a local, repeatable record with timestamps, when you process thousands of clips, or when you need to check a specific claim. A hybrid is reasonable: local transcript and samples, hosted model for hard cases.

## Why is speech recognition so slow?

Cohere Transcribe 2 runs on CPU float32 in this setup. The M2 has no CUDA. Faster paths exist, but each needs a new accuracy check. The project keeps the tested path as the default.

## Can I skip speech recognition?

Only when the clip has no speech and images carry the message. Do not skip it by default. Two clips in the test set would be misread without images, and one would be misread without speech.

## Why keep the original ASR text?

So a later reviewer can see what the model heard, not what a language model wished it heard. Corrections belong in the review output, not in the source file.

## Why not sample every frame?

Storage and attention both explode. A 76-second clip at 30 fps has 2,280 frames. The review only needs the seconds that decide a claim. Ask for 1, 2 or 4 frames per second inside a named window.

## Can I run this on Linux?

The code uses Unix file locks and `resource`. WSL2 should work on a Linux drive, but it is untested. You must check FFmpeg, the lock files and the model runtime. Do not assume macOS results transfer.

## How do I add project fields?

Copy `examples/video_review/`, edit `schema.json` and `prompt.md`, then run `reverse_video.project_batch`. Keep shared fields stable and put project fields in the project layer.

## How do I cite a claim?

Use the ID that proves it. A speech claim points to a transcript segment. An on-screen claim points to a survey cell or crop. A caption claim points to `caption`. If no ID proves it, write the limit instead of the claim.
