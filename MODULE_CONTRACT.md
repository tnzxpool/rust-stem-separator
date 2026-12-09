# Stem module contract (proposal v1)

This MIT source directory is the separable audio component. It accepts a
**local audio input** and produces selected stems plus a machine-readable
receipt under an output directory. YouTube search, lyrics, archives, user
registration and the VoiceFollowing UI belong to host applications. The
interface should be useful from a Rust library, CLI, or job worker without
embedding a VoiceFollowing path or user account in the core.

## Profiles and current truth

`stem-module profiles` and `rust_stem_separator::profiles::capabilities_json()`
return `stem-module-capabilities-v1`. A consumer must inspect `readiness`
before offering a run button:

| Profile | Intended outputs | Runtime state |
| --- | --- | --- |
| `cpu-five` | vocals, drums, bass, guitar, other | Candidate SCNet plus guitar extraction. Rust execution, whole-song quality and total app budget of 8 GiB remain unverified. |
| `gpu-mega53` | 53 named stems | Full Mega53 was tried separately on Kaggle. Rust/GPU engine and local resource envelope have not been implemented or measured. Author recommends at least 16 GiB VRAM. |
| `legacy-six-diagnostic` | six Demucs stems plus optional mix copy | Existing local CLI runs on CPU, but the musical result failed listening and is not a production profile. |
| `cpu-bs-specialist` (feature `specialist-bs`) | selected stem and residual | Experimental CPU CLI runs with a compatible local BS-RoFormer safetensors or PyTorch `.ckpt`/`.pth` checkpoint. Guitar passed a short listening gate; bass ran on 11 seconds but listening approval and whole-song quality remain open. |

The Rust SCNet probe reproduced the Python reference numerically on 11 seconds,
but listening found its bass stem empty and bass material in `other`. CPU5
therefore remains unavailable pending a verified bass specialist and full
composition.

The full Mega53 checkpoint and the smaller Mega53 guitar/bass specialist
checkpoints are different artifacts. Profile names are stable identifiers,
not an assertion that any compatible weight file is licensed or installed.

A specialist is a model descriptor, not a separate Rust program per instrument.
The host supplies the architecture adapter ID, intended stem, exact checkpoint
and config hashes, source/terms, device and resource ceiling in its request.
One BS-RoFormer engine can serve multiple compatible specialist checkpoints;
other architectures need their own optional adapters. Chaining a specialist
after Mega53 is a new, explicit job on selected audio, never an automatic
second pass over all 53 outputs. The profile CLI exposes profiles only; no
general separation request endpoint is implemented yet. The optional
`stem-specialist` CLI is a narrower experimental endpoint for one BS-RoFormer
specialist. It accepts a local input, compatible checkpoint, YAML profile,
new output directory and stem ID; it emits two direct MP3 files and a
versioned JSON receipt with artifact hashes. The local guitar checkpoint
passed a short listening gate, but CPU5 and Mega53 remain unfinished. This
CLI reloads the model per call and has no job queue, resume or GPU backend.

## Proposed request and receipt

The reusable request is a versioned structure with `profileId`, local
`input`, `outputDirectory`, requested stem IDs, output format/bitrate, model
references, optional metadata, and a resource policy (device, concurrency,
memory ceiling). A host can add its own job ID and business metadata outside
the core. The core validates paths, profile readiness, model compatibility,
declared execution provider and available resources **before** creating an
output stage. It never silently changes GPU to CPU or accepts an unrelated
checkpoint because its filename matches.

The normal output is direct MP3 at 320 kbit/s. WAV remains an explicit output
option, never an intermediate file in the MP3 path. This is a contract target
for the new CPU5 profile; the existing diagnostic CLI already produces MP3
without intermediate WAV.

Success returns a versioned receipt with input identity, profile ID, exact
model artifact hashes, actual device/provider, sample rate, frame count,
duration, output format, per-stem stable ID/path, elapsed time and measured
peak memory. Failure returns an explicit reason and leaves the original audio
untouched. Progress, cancellation and cleanup are scoped to one job. Outputs
are staged under the project root and committed atomically; cleanup only
removes that job's recorded incomplete files. A cancelled job can retain
completed stems for a future verified resume, but resume is not implemented.

For `cpu-five`, the target names are vocals/drums/bass/guitar/other. Any
hybrid allocation must be checked against the same source audio, aligned in
time, and auditioned for missing or duplicated material. For `gpu-mega53`,
the 53 outputs may overlap and are **not** guaranteed to sum to the original.
Selecting and saving useful stems can lower disk usage, but cannot be assumed
to reduce inference memory or compute. The host should play alternatives
mutually exclusively unless the user deliberately accepts a combination.

## Model acquisition and portability

The source package contains no checkpoint, derived graph, private audio or
third-party executable. A model catalog entry needs publisher, exact version
and hash, architecture/profile, source page, terms page, permitted use evidence
and download policy. The host presents these terms in the context of its own
intended use; other applications can present their own context. A deliberate
user action is required for a permitted download. An acknowledgement never
turns unclear or restricted terms into permission. Unknown provenance or
unresolved rights keep automatic download disabled.

The default core and `stem-module profiles` build without ONNX Runtime. The
optional `legacy-demucs` CLI still uses external FFmpeg and ONNX Runtime. It
does not satisfy the longer-term all-Rust/no-native-C target, and the proposed
profiles do not change that fact. VoiceFollowing integration should be an
adapter from this contract to its queue, archive, track IDs and UI. No claim
of release readiness follows from this contract alone.

The Rust module must not require Python for profiles it actually implements.
For VoiceFollowing, the base package should extract and launch without a
bundled Python runtime. Normal use must also remain Python-free: opening the
app, browsing the archive, selecting a setlist, importing an MP3 and
separating it into the base stems, playing existing tracks and using the
mixer must never prompt for Python or interrupt playback. The base separator
still needs a working, quality-verified Rust engine; CPU5 is not runnable yet. Any
remaining Python dependency on those paths must be ported or replaced before
the base package is released. Only an explicitly selected advanced feature
may offer a separate Python runtime acquisition, before that feature starts,
with clear size, source, terms and progress. It must not download or install
Python silently. Model weights do not themselves require Python; each runnable
Rust profile needs an implementation of the exact network, checkpoint reader,
DSP and codec path. The current CPU5/GPU53 profiles have none of these
completed. A pure-Rust CPU path is a separate gate from a CUDA path: a P40
build necessarily relies on the native NVIDIA driver/CUDA stack. Python is
also permissible for private reference and conversion tests.
