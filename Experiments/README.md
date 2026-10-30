# Experiments

Code and results for the paper. Run every command from this directory.

## Layout

- `packetdo/` - the PacketDO intervention operator: field registry, operator (`packet_do` and the
  `zero_mask` baseline), protocol-validity predicates, pooled donor sampler, and unit tests
  (`packetdo/tests/`).
- `e1_operator_validity/` - E1: zero-masking vs PacketDO protocol validity (Table I, Fig. 1), and
  `crosscheck_rfc1071.py`, which re-derives every validity verdict with an independent
  from-scratch RFC 1071 checksum (no scapy) and checks that 16 adversarially corrupted packets
  are rejected (`results/rfc1071_crosscheck.json`).
- `benchmark/` - synthetic planted-shortcut benchmark: seeded generator (`generate.py`), the two
  model families (`models.py`), interventional ground truth N(F), S(F), R(M) (`groundtruth.py`),
  the explainers (`explainers.py`, `explainers_extra.py`), the audit driver (`run_audit.py`), the
  provenance-checked multi-seed aggregation (`aggregate_seeds.py`), R(M) validation
  (`validate_rm.py`), the KernelSHAP/LIME extension (`run_extra.py`) and the E5 operator-sensitivity
  driver (`run_e5.py`). Results in `benchmark/results/`.
- `realdata/` - real traffic: the CIC-IDS2017 flow-level study (`a2_port_artifact.py`) and its
  six-run robustness harness (`a2_robustness.py`, `a2_robustness_aggregate.py`), the
  false-confidence threshold sweep (`fc_sensitivity.py`), and the byte-level studies on ISCX
  VPN-nonVPN (`pcap_bytelevel.py`, `transformer_audit.py`) and USTC-TFC2016 (`ustc_bytelevel.py`).
  Dataset notes: `DATASET.md`, `CORRECTED_DATASET.md`, `PCAP_DATASET.md`, `ustc_DATASET.md`.
- `etbert/` - audit of the released pretrained ET-BERT on the ISCX task (see `etbert/README.md`).
- `figures/` - `make_figures.py` regenerates Figs. 1-4 of the paper from the result files.

## Reproduce

    pip install -r requirements.txt
    make all                   # or: python reproduce.py
    python reproduce.py --quick

`make test` alone runs the PacketDO unit tests (42 passed, 1 skipped). Results land in each
experiment's `results/` directory; every run is seeded. Targets that need public datasets
(`make realdata`, `make bytelevel`, `make etbert`) are described in the Makefile and the dataset
notes.
