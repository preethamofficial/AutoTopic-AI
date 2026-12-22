# Real-data experiment — 2026-12-22

This is a development experiment, not production acceptance. Source: Tanzila Afrin and Azizul Abedin Azmi, [Custom Bangladeshi E-Waste Image Dataset for Object Detection and Recognition, V1](https://data.mendeley.com/datasets/77383kmdnw/1), DOI 10.17632/77383kmdnw.1, published under CC BY 4.0. The archive also identifies [E-Waste Roboflow dataset version 5](https://universe.roboflow.com/azizul-abedin-azmi-uwbiw/e-waste-uvzkj/dataset/5) and CC BY 4.0. Attribute the source and check current terms before reuse. The images and generated artifacts are not committed to this repository.

The Mendeley public metadata provided a 72,987,704-byte ZIP with SHA-256 `f73b30286225c208e98b34f81eb5ffef7baf79e883039d2087e8db53f6ee284e`; the downloaded archive matched. The archive contains object-detection images and YOLO annotations, rather than class folders. Its README describes augmented image variants. `scripts/prepare_ewaste_sample.py` selects single-box examples for metal, paper and plastic, picks the first sorted image per filename-derived source group, crops its annotated box and records per-crop provenance and hashes. This deliberately small, nonrandom subset is not representative. The grouping prevents multiple variants with the same detected filename prefix entering the subset; it cannot establish that different photographs are independent or identify all near-duplicates. The selected source train and test filename groups did not overlap.

The derived train sample had 67 images: metal 12, paper 22, plastic 33. `autotopic optimize` with seed 42 used 53 for training and 14 for model selection. Logistic regression achieved development macro-F1 0.5738 and accuracy 0.6429; the random forest achieved macro-F1 0.3750 and accuracy 0.5000. The model with the higher development macro-F1 was selected. Two repeated preparations and runs on the same machine produced identical crop manifests, validation hashes, candidate scores and selected model. Timings are not reproducible guarantees.

The separately supplied **source test split from the same dataset**, processed by the same crop rule, contained 62 images: metal 13, paper 18, plastic 31. `autotopic evaluate` found no exact content overlap and returned accuracy 0.6613 and macro-F1 0.6247. Recall was metal 0.3846 (13 samples), paper 0.9444 (18), plastic 0.6129 (31). Confusion matrix rows are actual labels and columns predictions in order metal/paper/plastic: `[[5,1,7],[1,17,0],[4,8,19]]`. No numerical acceptance thresholds were established in advance. The test is not independently collected, source images may depict related objects/scenes, and near-duplicate leakage, calibration, domain shift, uncertainty and fairness have not been assessed. No safe-use or release conclusion follows.

Reproduction on an authorized local copy (Python 3.11 and installed project dependencies):

1. Obtain the original V1 ZIP from the dataset page, verify the checksum above and retain the required attribution.
2. `python scripts/prepare_ewaste_sample.py ARCHIVE.zip TRAIN_DIRECTORY TRAIN_MANIFEST.json --split train`
3. `python scripts/prepare_ewaste_sample.py ARCHIVE.zip TEST_DIRECTORY TEST_MANIFEST.json --split test`
4. `autotopic optimize TRAIN_DIRECTORY NEW_RUN_DIRECTORY --seed 42`
5. `autotopic evaluate NEW_RUN_DIRECTORY/model.joblib NEW_RUN_DIRECTORY/report.json TEST_DIRECTORY NEW_EVALUATION.json`

The output directories and report must not exist. The script only accepts the exact archive checksum. The source ZIP and generated crops were held outside the repository. Only trusted joblib models should be loaded. P03, P06 and P07 remain incomplete against the roadmap; this experiment does not supply a representative, independently collected acceptance set or deployment criteria.
