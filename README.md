# Rust Stem Separator

**Extract an instrument from a recording and listen to what remains.** Give the specialist a guitar part buried in a band mix. It writes one file for the estimated guitar and another for the rest. Compare both before using either in a rehearsal or lesson.

![From a mixed recording to a backing vocal through a dedicated specialist](docs/choir.svg)

This is the audio worker used by the [StemBatch Rust library](https://github.com/tnzxpool/StemBatch). In [VoiceFollowing](https://github.com/tnzxpool/VoiceFollowing-Releases), the musician chooses a source and a target. StemBatch plans the job. A worker in this repository performs the separation locally. You can also call the worker directly from your own software.

## What to build

| Program | Use it for | Cargo feature |
| --- | --- | --- |
| `stem-module` | Inspect available and planned capabilities as JSON | Default |
| `stem-specialist` | Estimate one target and its residual on CPU with a compatible BS-RoFormer model | `specialist-bs` |
| `stems-rs` | Run the six-part Demucs ONNX path with its matching runtime | `legacy-demucs` |
| `stem-lyrics` | Optional speech and lyric processing | `lyrics-whisper` |

A single specialist needs a matching checkpoint and configuration. Changing the output name does not retrain the model. The five-track pipeline combines several workers in StemBatch. This repository does not run the entire 53-instrument set on a GPU.

## Start with ten seconds

Install [Rust](https://rustup.rs/) and open the project directory. Inspect capabilities and compile the specialist.

```sh
cargo run --locked --bin stem-module -- profiles
cargo build --locked --release --features specialist-bs --bin stem-specialist
```

Use an authorized local recording, an appropriate checkpoint and its matching YAML profile. Choose a new output directory.

```sh
cargo run --locked --release --features specialist-bs --bin stem-specialist -- song.mp3 guitar.safetensors guitar.yaml output-guitar guitar --seconds=10
```

| File | What to listen for |
| --- | --- |
| `guitar.mp3` | Pick attacks, sustained notes and bleed from other instruments |
| `other-after-guitar.mp3` | Notes that leaked through or unrelated sounds removed with the guitar |
| `receipt.json` | Machine-readable settings, file details and SHA-256 fingerprints |

The default output is 320 kbps MP3. Append `--wav` for WAV. The specialist supports compatible `.safetensors`, `.ckpt` and `.pth` files. Use trusted sources only. CPU processing can take longer than the excerpt. For a full track, omit `--seconds=10`.

## Integration and distribution

[Module contract](MODULE_CONTRACT.md) · [Capabilities and limits](STATUS.md) · [Model acquisition](MODEL_ACQUISITION.md) · [Third-party notices](THIRD_PARTY.md)

The project code uses the [MIT license](LICENSE). No trained weights, music or third-party executables are included. Check the original terms for each model before using or redistributing it. The standalone specialist has no job queue or automatic resume.
