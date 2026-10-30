Interventional ground-truth tables released with the paper.

synthetic_groundtruth_N_S_R.csv
  Necessity N(F), sufficiency S(F) and redundancy R(M) with its disjoint sufficient sets,
  per model (ByteCNN, RandomForest), planting strength p, seed (0-4) and candidate field.
  800 held-out test packets per cell; null_control_N is the tcp.sport control.
synthetic_explainer_audit_all_seeds.csv
  Field-level attributions of the six explainers and their audit against N(F).
real_packets_groundtruth_N_R.csv
  N(F) and R(M) for the ISCX VPN (ByteCNN, Transformer, ET-BERT) and USTC-TFC2016
  (ByteCNN) models, measured with PacketDO on real captured packets.
cicids2017_all52_necessity_vs_shap_seed0.csv
  CIC-IDS2017 flow-level necessity (accuracy and macro-F1) of all 52 features next to
  global TreeSHAP and Gini importance, seed-0 reference run.

Definitions: N(F) = Acc(M) - Acc(M under do(F := resample)); S(F) = accuracy when every
candidate field except F is resampled; R(M) = number of disjoint minimal sufficient field
sets (sufficiency fraction f = 0.5). All interventions use PacketDO and a frozen model.
