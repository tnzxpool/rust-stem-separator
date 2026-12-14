# Local audio workers

| Component | Available in this source release |
| --- | --- |
| Specialist | Single requested part and residual. CPU execution, optional duration limit, MP3 or WAV output and JSON receipt. |
| Demucs ONNX | Six-part worker behind the optional legacy-demucs feature. Requires matching external assets and runtime. |
| Five-part separation | The host pipeline coordinates the base separator and specialists. No single five-part worker is included here. |
| GPU model bank | The full set of 53 targets in one GPU workflow is unavailable. |
| Audio quality | Depends on the recording and model. Compare a short passage first, including its transients and final notes. |

See the [build instructions](README.md) and [model acquisition policy](MODEL_ACQUISITION.md).
