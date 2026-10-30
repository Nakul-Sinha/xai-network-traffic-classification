# CIC-IDS2017 flow CSV (corrected "improved" release)

The corrected counterpart of `DATASET.md`, loaded by `load_cicids_improved.py`. It supports the
paper's original-versus-corrected comparison: the Engelen TCP-appendix artifact appears on the
original data and vanishes on the corrected data, while the destination-port shortcut survives.
The data is public and is not redistributed here.

## Provenance

1. **Engelen, Rimmer, Joosen, SPW (WTMC) 2021**, "Troubleshooting an Intrusion Detection Dataset:
   the CICIDS2017 Case Study". Documents the CICFlowMeter TCP-appendix bug (25.9% spurious flows)
   and releases the first corrected flows. https://doi.org/10.1109/SPW53761.2021.00009,
   https://intrusion-detection.distrinet-research.be/WTMC2021/
2. **Liu, Engelen, Lynar, Essam, Joosen, IEEE CNS 2022**, "Error Prevalence in NIDS Datasets: A
   Case Study on CIC-IDS-2017 and CSE-CIC-IDS-2018". The follow-up **improved** regeneration (fixed
   CICFlowMeter, relabelling, `Attempted Category`, payload-aware labels). The data used here
   follows this release's schema. https://intrusion-detection.distrinet-research.be/CNS2022/
3. **Kaggle mirror** `ernie55ernie/improved-cicids2017-and-csecicids2018`, the copy actually
   downloaded (the DistriNet host was unreachable at download time). Only the
   `CICIDS2017_improved/` portion is needed: 5 CSVs, 1,152,270,765 bytes.

Schema fingerprint confirming the CNS2022 improved release: 91 columns including
`Attempted Category`, `Fwd RST Flags`/`Bwd RST Flags`, `ICMP Code`/`ICMP Type`,
`Total TCP Flow Time`, and flow metadata (`id`, `Flow ID`, `Src IP`, `Src Port`, `Dst IP`,
`Timestamp`).

## Staging

Download the five day files individually and unzip them into
`Experiments/realdata/data/cicids2017_improved/` (git-ignored):

    D=Experiments/realdata/data/cicids2017_improved
    for day in monday tuesday wednesday thursday friday; do
      kaggle datasets download ernie55ernie/improved-cicids2017-and-csecicids2018 \
          -f "CICIDS2017_improved/$day.csv" -p $D
    done
    unzip -o "$D/*.zip" -d $D && rm $D/*.zip    # only if the files arrive zipped

To keep the data elsewhere, set `CICIDS_IMPROVED_DATA_DIR` to that directory.
CSE-CIC-IDS2018_improved is not used.

## Measured characterization

Rows per day: monday 371,624; tuesday 322,078; wednesday 496,641; thursday 362,076;
friday 547,557 -> **2,099,976 total** (hygiene drops 5 NaN/Inf rows -> 2,099,971).

Fine labels: 27 (incl. 11,979 `* - Attempted` rows and the CNS2022 relabelling
`Infiltration - Portscan` = 71,767 rows). Family view (base label, Attempted kept):

| family | flows | | family | flows |
|---|---|---|---|---|
| Normal Traffic | 1,582,566 | | Infiltration | 71,848 |
| DoS (incl. Heartbleed 11) | 177,521 | | Brute Force | 6,972 |
| Port Scanning | 159,066 | | Bots | 4,803 |
| DDoS | 95,144 | | Web Attacks | 2,056 |

Default view from `load_cicids_improved.get_flows()` (drop Attempted, drop Infiltration,
harmonize to the original 52-column space): **2,016,189 flows x 52 features, 7 families**
(Normal 1,582,561 / DoS 171,645 / Port Scanning 159,066 / DDoS 95,144 / Brute Force 6,933 /
Bots 736 / Web Attacks 104).

## Original versus corrected

Original = the Kaggle cleaned release (`DATASET.md`); corrected = this improved release.

| quantity | original | corrected (improved) |
|---|---|---|
| flows after hygiene | 2,520,751 | 2,099,971 |
| `Init_Win_bytes_forward == -1` (TCP-appendix signature) | **43.5% of Normal Traffic** (vs <=0.01% of every attack class) | **0 flows, 0.00%** in every family, TCP-only subset and overall (loader-verified) |
| Destination-port concentration | DoS/DDoS/Web Attacks 100% port 80; Brute Force 21/22; Bots 8080 (64%) | **survives correction**: DoS 100% port 80 (n=167,786), DDoS 100% (n=95,144), Web 100% (n=104), Slowloris 100%, Brute Force 21 (57.3%)/22 (42.7%), Bots 8080 (100%, n=736); Normal top = 53 (60.5%), 443 (24.6%), 80 (10.5%) |
| `min_seg_size_forward` | bimodal 20 (1,296,937) / 32 (1,028,633) | mode is now **8** (999,092), then 20 (551,841), 32 (300,894), 24 (148,029), 40 (86,718); the fixed CICFlowMeter computes it differently (UDP/ICMP get 8) |
| `Fwd Header Length` median (family) | Normal 64, Port Scan 40, DoS 200 | Normal 16, Port Scan 40, DoS 232 |
| labels | 7 grouped families | 27 fine labels + `Attempted Category` |

Two facts follow:

1. **The Engelen flow-construction artifact is a real, class-correlated feature in the original
   data (43.5% benign vs ~0% attack) and is removed entirely by the correction (exactly 0 flows).**
2. **The destination-port shortcut is untouched by the correction.** It is a testbed-design
   artifact, not a flow-metering bug: correction removes metering artifacts, not design artifacts.

## Harmonization

`load_cicids_improved.get_flows(harmonize=True)` maps the improved columns onto the identical
52-feature space and 7-family labels of the original release (the column map is checked against
both headers; the metadata columns id/Flow ID/IPs/Src Port/Timestamp never enter X), so the same
audit code runs unchanged on both datasets. `drop_attempted=False` keeps the Attempted rows as a
robustness variant.
