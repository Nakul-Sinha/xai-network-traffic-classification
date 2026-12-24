# Do explanations of network traffic classifiers point at what the model uses?

Code and every per-seed result file for the paper *Do explanations of network traffic classifiers point
at what the model uses? A protocol-valid interventional audit* by Nakul Sinha, Chinmayee Badiger and
Anitha E.

**PacketDO** resamples one protocol field from its empirical distribution and rebuilds a valid packet
(checksums, lengths and offsets recomputed). A field counts as used by a trained model if this moves the
predicted-class probability beyond a matched control that changes only the checksums. The paper audits
thirteen explainers (saliency, SmoothGrad, Grad x Input, Integrated Gradients with zero and data
baselines, DeepSHAP, KernelSHAP, LIME, occlusion, TreeSHAP, impurity/gain importance, attention and
saliency x spread) on a byte CNN, a fully connected byte model, random forests, XGBoost, ET-BERT and
YaTC, on synthetic traffic and packet captures from ISCX VPN-nonVPN 2016, USTC-TFC2016, VNAT and
ITC-Net-blend-60, with controls that ignore the model (field length, change size, byte spread) and a
test of the TCP timestamp shortcut across recordings, days and capture scenarios.

## Layout of the revised study

```
Experiments/
  packetdo/               PacketDO operator, field registry, validity predicates, sampler, tests
  realdata_v2/            real-packet pipeline: pcap reader (pcapio.py), byte-to-field map (fieldmap.py),
                          runner (run_real_v2.py: prep / run), timestamp tests (ts_v6.py, ts_v7.py,
                          ts_gap_r8.py, ts_scen_r10.py), ITC-Net-blend-60 fetch (fetch_itc_r10.py)
  benchmark/              synthetic generator, models, reference, explainers, audit (run_audit_v3.py)
  e1_operator_validity/   operator validity and detectability, deletion curves (run_e5_v3.py)
  etbert_v2/, yatc_v2/    ET-BERT and YaTC fine-tuning and audits
  analysis/               scripts that rebuild every table and figure from the result files
                          (r5_* aggregation, r6_length, r6_mlp, r7_cuts, r8_controls, r9_top_rank, r10_itc,
                          r11_checks: field ordering against references rebuilt with every operator, ...)
  kaggle_v4/ v5/ v8/ v10/ the Kaggle notebooks that ran the experiments
results/v3 ... v11/       per-run JSON (reference, labels, audit) and NPZ (field and byte scores) files,
                          logs and summaries, by revision round
```

## Running

Python 3.12 with the pinned versions in `Experiments/requirements.txt`. The real-packet runs were
executed as Kaggle notebooks (CPU for the CNN and tree models, GPU for ET-BERT and YaTC); one cell is

```bash
cd Experiments
DATA_ROOTS=/path/to/captures RUN_TAG=real_v5 BYTE_ATTR=1 python realdata_v2/run_real_v2.py prep --task vnat_apps
DATA_ROOTS=/path/to/captures RUN_TAG=real_v5 BYTE_ATTR=1 python realdata_v2/run_real_v2.py run --task vnat_apps --mask ip --seed 0 --models cnn,rf,xgb --extra
python analysis/r8_controls.py out/r8_cnn 'realdata_v2/results/real_v5_*_ip_seed*.json' realdata_v2/cache
```

Tasks are defined in `realdata_v2/run_real_v2.py` (`TASKS`, `PATTERN_TASKS`). The captures are not
redistributed: ISCX VPN-nonVPN 2016 and USTC-TFC2016 are public (we used the Kaggle copies), VNAT is
published by MIT Lincoln Laboratory, and ITC-Net-blend-60 (CC BY 4.0) is on Mendeley Data;
`realdata_v2/fetch_itc_r10.py` downloads and renames the ITC-Net-blend-60 captures used in the paper.
Every result file is committed, so each number can be checked without rerunning anything.

## Citation

If you use this code, please cite the paper:

> Nakul Sinha, Chinmayee Badiger and Anitha E. Do explanations of network traffic classifiers point at
> what the model uses? A protocol-valid interventional audit.

```bibtex
@misc{sinha_packetdo_audit,
  author = {Nakul Sinha and Chinmayee Badiger and Anitha E},
  title  = {Do explanations of network traffic classifiers point at what the model uses? {A} protocol-valid interventional audit}
}
```

## Version 1 (first submission)

The rest of this file describes the first version of the study. Its result files are unchanged. Its code
is unchanged apart from optional arguments and helper functions added to `benchmark/generate.py`,
`benchmark/groundtruth.py` and `benchmark/models.py` for the revised study.

### Protocol-Valid Faithfulness Evaluation for ML-Based Network Traffic Classifiers

Code, result files and ground-truth tables for the paper *Protocol-Valid Faithfulness Evaluation
for ML-Based Network Traffic Classifiers* by Nakul Sinha and Chinmayee Badiger.

Deletion-style faithfulness evaluation, borrowed unchanged from vision and NLP, scores explanations
of traffic classifiers on packets that could never appear on a wire: zeroing a header field leaves
stale checksums and lengths behind. This repository contains **PacketDO**, an intervention operator
that rewrites a field and then recomputes every dependent checksum, length and offset so each
counterfactual is a valid packet; a synthetic benchmark with planted shortcuts whose interventional
ground truth is known; an audit of eight explainers against that ground truth on two model families;
and the same audit on real traffic (CIC-IDS2017 flows, ISCX VPN-nonVPN and USTC-TFC2016 packets,
and the released pretrained ET-BERT).

## Contents

| Paper item | Code | Result file(s) |
|---|---|---|
| PacketDO operator and unit tests (42 passed, 1 skipped) | `Experiments/packetdo/` | |
| Validity checker vs an independent RFC 1071 checksum, 16 corrupted probes | `Experiments/e1_operator_validity/crosscheck_rfc1071.py` | `e1_operator_validity/results/rfc1071_crosscheck.json` |
| Table I, Fig. 1 (E1 operator validity) | `e1_operator_validity/run_e1.py` | `e1_operator_validity/results/e1_results.json` |
| Fig. 2, Table III, Fig. 3 (synthetic audit, seeds 0-4) | `benchmark/run_audit.py`, `benchmark/aggregate_seeds.py` | `benchmark/results/audit_p{05,07,09,10}[_seed1..4].json`, `robustness.md` |
| Table II (R(M) validation) | `benchmark/validate_rm.py` | `benchmark/results/rm_validation.json` |
| Section 5.4 (KernelSHAP, LIME) | `benchmark/run_extra.py` | `benchmark/results/extra_explainers.json` |
| Table V (E5 operator sensitivity) | `benchmark/run_e5.py` | `benchmark/results/e5_operator_sensitivity.json` |
| Section 5.3, Table VI (CIC-IDS2017, six-run robustness) | `realdata/a2_port_artifact.py`, `realdata/a2_robustness.py` | `realdata/results/a2_port_results.json`, `a2_robustness_runs.json` |
| Fig. 4 (false-confidence threshold sweep) | `realdata/fc_sensitivity.py` | `realdata/results/fc_sensitivity.json` |
| Table IV, ISCX (ByteCNN, Transformer, ET-BERT) | `realdata/pcap_bytelevel.py`, `realdata/transformer_audit.py`, `etbert/run_etbert_audit.py` | `realdata/results/pcap_bytelevel.json`, `transformer_audit.json`, `etbert/results/etbert_audit_header.json` |
| Table IV, USTC-TFC2016 | `realdata/ustc_bytelevel.py` | `realdata/results/ustc_bytelevel.json` |
| Figs. 1-4 | `figures/make_figures.py` | `figures/fig*.pdf`, `figures/fig*.png` |

Paths in the last two columns are relative to `Experiments/` unless they start with it. Every
result file is committed, so each number in the paper can be checked without rerunning anything.

## Layout

```
Experiments/
  packetdo/               PacketDO operator, field registry, validity predicates, sampler, tests
  e1_operator_validity/   E1 study and the RFC 1071 cross-check
  benchmark/              synthetic generator, models, ground truth, explainers, audit, E5
  realdata/               CIC-IDS2017 flow study, byte-level ISCX and USTC studies, dataset notes
  etbert/                 pretrained ET-BERT audit
  figures/                figure script and the regenerated Figs. 1-4
  Makefile, reproduce.py  reproduction drivers
  requirements.txt        pinned dependencies
ground_truth_tables/      interventional ground truth and the full explainer audit as CSV
```

## Installation

Python 3.12. A CPU is enough for every tree-model and intervention experiment; a consumer laptop
GPU speeds up the ByteCNN and the perturbation explainers but is not required.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r Experiments/requirements.txt
```

## Reproducing the synthetic benchmark

One make target regenerates every synthetic-benchmark table and figure from a clean checkout. The
synthetic traffic is regenerated from a seed, so no download is needed.

```bash
make all
```

`make all` at the top level runs `Experiments/Makefile`: unit tests, E1, the RFC 1071 cross-check,
the seeded datasets, the five-seed audit with provenance-checked aggregation, R(M) validation,
KernelSHAP and LIME, E5, and Figs. 1-4. On a machine without `make` (for example Windows without
Git Bash), the cross-platform driver does the same:

```bash
cd Experiments
python reproduce.py            # full synthetic pipeline
python reproduce.py --quick    # one audit seed, no aggregation or extra explainers
```

Single steps are available as `make test`, `make e1`, `make crosscheck`, `make data`, `make audit`,
`make rm`, `make extra`, `make e5` and `make figures` (see `Experiments/Makefile`). Every step
overwrites the committed result files it produces, so `git diff` shows exactly what changed;
`git checkout -- .` restores the committed versions.

The multi-seed aggregation (`benchmark/aggregate_seeds.py`) validates the provenance of every
per-seed result file: the seed and strength stored inside each file must match its name, mismatched
files are excluded, and the script exits nonzero. The make target and `reproduce.py` both stop on
that exit code.

## Real-traffic experiments

The real-data pipelines run once the public datasets are staged. The captures and flow CSVs are
not redistributed here; each note below gives the source, the exact files used and where to put
them (all staging directories are git-ignored).

| Dataset | Note | Command (from `Experiments/`) |
|---|---|---|
| CIC-IDS2017, original release | `realdata/DATASET.md` | `make realdata` |
| CIC-IDS2017, corrected ("improved") release | `realdata/CORRECTED_DATASET.md` | loaded by `realdata/load_cicids_improved.py` |
| ISCX VPN-nonVPN subset | `realdata/PCAP_DATASET.md` | `make bytelevel` |
| USTC-TFC2016 subset | `realdata/ustc_DATASET.md` | `make bytelevel` |
| ET-BERT pretrained weights | `etbert/README.md` | `make etbert` |

`make realdata` reruns the seed-0 CIC-IDS2017 reference run and then the six-run robustness
harness (four seeds of the default random forest, two of an alternative configuration), about
190-220 s per run on a CPU. The harness's first run reproduces the seed-0 reference run
float-identically, which `realdata/a2_robustness_aggregate.py` checks.

## Ground-truth tables

`ground_truth_tables/` holds the interventional ground truth as CSV: necessity N(F), sufficiency
S(F) and redundancy R(M) with its disjoint sufficient sets for every synthetic model, strength and
seed; the field-level attributions of every explainer and their audit; N(F) and R(M) for the real
packet models; and the 52-feature CIC-IDS2017 necessity table next to TreeSHAP and Gini importance.
See `ground_truth_tables/README.txt` for the column definitions.

## License

MIT, see `LICENSE`. The datasets used in the paper are distributed by their original providers
under their own terms.
