# AutoTopic AI

A local-first machine-learning project, beginning with an image-classification baseline for labelled waste images. This is an early vertical slice, not a production-ready autonomous platform.

## Setup

Python 3.11+ is required. In a virtual environment, run `pip install -e .`. Dependencies are open source; installation may require internet access. Training and inference make no network calls and incur no API charges. Compute is CPU for this baseline.

Organize your own images as `dataset/class-name/image.jpg`, with at least five unique, valid images per class and at least two classes. Use data you have permission to use. Keep a separate, representative dataset for independent evaluation; this baseline does not yet support that evaluation.

```
autotopic inspect dataset
autotopic train dataset artifacts/run1
autotopic predict artifacts/run1/model.joblib path/to/image.jpg
```

Inspection lists invalid images and exact duplicates without changing source files. Training writes a model and JSON report. The random holdout is a development measurement, not evidence of real-world accuracy. Near-duplicates and related groups can leak across the split. Scores are uncalibrated and the model cannot reject unknown inputs. Do not use it for safety-critical or automated waste-handling decisions. Only load model files you trust: joblib files can execute code when loaded.

See [PROGRESS.md](PROGRESS.md) for implemented scope, verification and outstanding work.
