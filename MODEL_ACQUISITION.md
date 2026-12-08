# Model acquisition and terms

This repository ships source code only. It contains no pretrained weights,
ONNX graph, model sidecar, audio, FFmpeg or ONNX Runtime binary. The MIT licence
for this code does not license any model weights.

The host application can explain its specific intended use before directing
the user to a publisher's page. Other applications can adapt that notice to
their own use. A deliberate click or personal download does not expand the
publisher's permission. Until a model's source, exact artifact, conditions of
use, and compatible engine are established, this module must not offer an
automatic download or label that profile runnable.

## Procedure for the current six-source checkpoint

1. Run `stems-rs models` to inspect the model catalog and publisher links.
2. Run `stems-rs model-acquire htdemucs_6s`. The command displays the original
   checkpoint, ONNX export and terms pages, then asks for a typed
   acknowledgement. It cannot verify that the pages were read. The response
   does not grant rights and does not trigger a download.
3. If your intended use is permitted, download the ONNX graph and matching
   `.json` sidecar **yourself from the publisher's page** into a `models/`
   directory inside your own project root. Do not copy model files into this
   source repository. If the terms do not cover your use, stop here.
4. Run `stems-rs model-check <project-root> <model.onnx>` to validate the
   local sidecar declarations and print SHA-256 values. It does not inspect
   the ONNX graph itself. A hash match identifies
   files used in our short CPU tests; it does not certify provenance, model
   quality, security or licensing.
5. Run `stems-rs separate ...` only with a model whose use you are entitled
   to perform. No model is downloaded by the separator.

The standalone `separate` command accepts a local model path without requiring
the acquisition prompt. A mandatory first-use notice in the VoiceFollowing
application is **not implemented yet**; the application must add that gate
before it offers model acquisition to end users.

The original Demucs author states that the terms for pretrained weights are
unclear, HTDemucs-6s was trained on Meta internal data, and he cannot grant a
licence. The ONNX export's MIT metadata conflicts with its noncommercial
description and the original author's statements. Therefore **automatic
download of HTDemucs-6s is disabled** for a commercial VoiceFollowing package
until the competent rights holder gives suitable written permission. A user
click, acknowledgement or personal download does not remove usage limits.

Sources: [original checkpoint](https://huggingface.co/adefossez/HTDemucs-6s),
[maintainer's licence statement](https://github.com/adefossez/demucs#license),
[ONNX export](https://huggingface.co/HRSadeghi/demucs-onnx), and
[original Demucs discussion](https://github.com/facebookresearch/demucs/issues/327).

## Other weights

The wrapper can attempt a local ONNX graph plus a matching sidecar only if its
graph architecture is understood by the vendored `demucs-onnx` engine. Other
weights are **untested and unsupported** until verified. A future
catalog entry must state the model's source, exact artifact revision and
hashes, weight licence and rights holder, conditions for inference and
redistribution, and the tested output roles. A model is not supported merely
because its file loads: it must produce all six expected roles, align frames,
fit the memory budget and pass audio tests. New weights and their licences are
reviewed independently of the wrapper's MIT licence. Catalog entries with
unresolved rights or untested compatibility must keep automatic download
disabled. The catalog is deliberately data, so new models can be documented
without changing the separation algorithm.
