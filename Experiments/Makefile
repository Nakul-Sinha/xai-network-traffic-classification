# Reproduce the paper's synthetic-benchmark tables and figures from a clean checkout.
#   make all        - test -> e1 -> crosscheck -> data -> audit -> rm -> extra -> e5 -> figures
#   make test       - PacketDO unit tests
#   make e1         - E1 operator-validity study (Table I, Fig. 1)
#   make crosscheck - validity checker vs an independent RFC 1071 checksum + 16 corrupted probes
#   make data       - regenerate the synthetic benchmark datasets (seeded)
#   make audit      - 5-seed audit sweep + provenance-checked aggregation (Table III, Figs. 2-3)
#   make rm         - R(M) validation, legacy vs corrected estimator (Table II)
#   make extra      - KernelSHAP and LIME on the p=1.0 ByteCNN (Section 5.4)
#   make e5         - E5 operator-sensitivity study (Table V)
#   make figures    - Figs. 1-4 from the result files (Fig. 4 reads committed real-data results)
# Targets that need public datasets staged first (see realdata/*DATASET.md, etbert/README.md):
#   make realdata   - CIC-IDS2017 seed-0 reference run + six-run robustness harness (Table VI)
#   make bytelevel  - ISCX and USTC-TFC2016 byte-level studies + Transformer audit (Table IV)
#   make etbert     - pretrained ET-BERT audit (Table IV)
# Every target overwrites the committed result files it produces; `git checkout -- .` restores them.
PY = python

.PHONY: all test e1 crosscheck data audit rm extra e5 figures realdata bytelevel etbert clean
all: test e1 crosscheck data audit rm extra e5 figures
	@echo "=== full pipeline complete ==="

test:
	$(PY) -m pytest packetdo/tests -q

e1:
	$(PY) e1_operator_validity/run_e1.py --n 2000 --seed 0

crosscheck:
	$(PY) e1_operator_validity/crosscheck_rfc1071.py --n 2000 --seed 0

data:
	mkdir -p benchmark/data
	$(PY) benchmark/generate.py --p 0.5 --n 6000 --seed 0 --out benchmark/data/p05.npz
	$(PY) benchmark/generate.py --p 0.7 --n 6000 --seed 0 --out benchmark/data/p07.npz
	$(PY) benchmark/generate.py --p 0.9 --n 6000 --seed 0 --out benchmark/data/p09.npz
	$(PY) benchmark/generate.py --p 1.0 --n 6000 --seed 0 --out benchmark/data/p10.npz

audit: data
	$(PY) benchmark/run_audit.py --seed 0
	$(PY) benchmark/run_audit.py --seed 1
	$(PY) benchmark/run_audit.py --seed 2
	$(PY) benchmark/run_audit.py --seed 3
	$(PY) benchmark/run_audit.py --seed 4
	$(PY) benchmark/aggregate_seeds.py

rm: data
	$(PY) benchmark/validate_rm.py

extra: data
	$(PY) benchmark/run_extra.py

e5: data
	$(PY) benchmark/run_e5.py

figures:
	$(PY) realdata/fc_sensitivity.py
	$(PY) figures/make_figures.py

realdata:
	$(PY) realdata/a2_port_artifact.py
	rm -f realdata/results/a2_robustness_runs.json
	$(PY) realdata/a2_robustness.py
	$(PY) realdata/a2_robustness_aggregate.py

bytelevel:
	$(PY) realdata/pcap_bytelevel.py
	$(PY) realdata/transformer_audit.py
	$(PY) realdata/ustc_bytelevel.py

etbert:
	$(PY) etbert/run_etbert_audit.py --variant header --gt_n 800

clean:
	rm -f benchmark/data/*.npz benchmark/data/*.pkl
	rm -f benchmark/results/audit_*.json benchmark/results/*.md
