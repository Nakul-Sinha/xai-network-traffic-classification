# Round-4 side analyses

## Labels moved by the matched control (candidates only)

| task | mask | model | changed / total | to used | to unused | fields |
|---|---|---|---|---|---|---|
| iscx2 | ip | cnn | 13/60 | 13 | 0 | ip.ttl (4), tcp.ack (3), ip.flags (2), tcp.dport (2), tcp.seq (2) |
| iscx2 | ip | rf | 0/60 | 0 | 0 |  |
| iscx2 | ip | xgb | 0/60 | 0 | 0 |  |
| iscx2 | none | cnn | 0/42 | 0 | 0 |  |
| iscx2 | none | rf | 0/42 | 0 | 0 |  |
| iscx2 | none | xgb | 0/42 | 0 | 0 |  |
| iscx_nonvpn_apps | ip | cnn | 7/60 | 7 | 0 | tcp.ts (5), ip.flags (2) |
| iscx_nonvpn_apps | ip | rf | 0/60 | 0 | 0 |  |
| iscx_nonvpn_apps | ip | xgb | 0/60 | 0 | 0 |  |
| iscx_vpn_apps | ip | cnn | 5/60 | 5 | 0 | ip.flags (2), tcp.window (1), ip.id (1), ip.ttl (1) |
| iscx_vpn_apps | ip | rf | 0/60 | 0 | 0 |  |
| iscx_vpn_apps | ip | xgb | 0/60 | 0 | 0 |  |
| iscx_vpn_apps | none | cnn | 2/42 | 0 | 2 | ip.id (2) |
| iscx_vpn_apps | none | rf | 0/42 | 0 | 0 |  |
| iscx_vpn_apps | none | xgb | 0/42 | 0 | 0 |  |
| ustc2 | ip | cnn | 1/50 | 1 | 0 | payload (1) |
| ustc2 | ip | rf | 0/50 | 0 | 0 |  |
| ustc2 | ip | xgb | 0/50 | 0 | 0 |  |
| ustc2 | none | cnn | 0/36 | 0 | 0 |  |
| ustc2 | none | rf | 0/36 | 0 | 0 |  |
| ustc2 | none | xgb | 0/36 | 0 | 0 |  |
| ustc_all | ip | cnn | 5/55 | 5 | 0 | ip.flags (5) |
| ustc_all | ip | rf | 0/55 | 0 | 0 |  |
| ustc_all | ip | xgb | 0/55 | 0 | 0 |  |
| ustc_malware | ip | cnn | 12/50 | 12 | 0 | ip.ttl (4), ip.flags (4), payload (4) |
| ustc_malware | ip | rf | 0/50 | 0 | 0 |  |
| ustc_malware | ip | xgb | 0/50 | 0 | 0 |  |
| ustc_malware | none | cnn | 2/36 | 0 | 2 | ip.ttl (2) |
| ustc_malware | none | rf | 0/36 | 0 | 0 |  |
| ustc_malware | none | xgb | 0/36 | 0 | 0 |  |
| vnat_apps | ip | cnn | 3/55 | 0 | 3 | ip.id (3) |
| vnat_apps | ip | rf | 0/55 | 0 | 0 |  |
| vnat_apps | ip | xgb | 0/55 | 0 | 0 |  |
| vnat_apps | none | cnn | 4/39 | 0 | 4 | ip.ttl (2), ip.id (2) |
| vnat_apps | none | rf | 0/39 | 0 | 0 |  |
| vnat_apps | none | xgb | 0/39 | 0 | 0 |  |

Overall: 54/1755 candidate labels change (3.1%).

## Runs in which an explainer names a masked address (legacy scoring)

| model | explainer | runs |
|---|---|---|
| cnn | DeepSHAP | 0/35 |
| cnn | Grad x Input | 0/35 |
| cnn | IG, data baseline | 0/35 |
| cnn | IntegratedGradients | 0/35 |
| cnn | KernelSHAP | 0/35 |
| cnn | LIME | 7/35 |
| cnn | Occlusion (zero field) | 0/35 |
| cnn | Saliency | 33/35 |
| cnn | SmoothGrad | 34/35 |
| rf | Impurity (global) | 0/35 |
| rf | KernelSHAP | 0/35 |
| rf | LIME | 0/35 |
| rf | TreeSHAP interventional | 0/35 |
| rf | TreeSHAP path-dependent | 0/35 |
| xgb | Gain (global) | 0/35 |
| xgb | KernelSHAP | 0/35 |
| xgb | LIME | 0/35 |
| xgb | TreeSHAP interventional | 0/35 |
| xgb | TreeSHAP path-dependent | 0/35 |

## Fields changed in fewer than half of the packets: excess per actual change

| task | model | field | change rate | excess | excess per change | labels |
|---|---|---|---|---|---|---|
| iscx2 | cnn | ip.flags | 0.24 | 0.0038 | 0.0159 | n,u |
| iscx2 | cnn | ip.tos | 0.37 | 0.0005 | 0.0014 | u |
| iscx2 | cnn | tcp.flags | 0.40 | 0.0003 | 0.0008 | u |
| iscx2 | rf | ip.flags | 0.24 | 0.0056 | 0.0234 | n,u |
| iscx2 | rf | ip.tos | 0.37 | 0.1074 | 0.2876 | n |
| iscx2 | rf | tcp.flags | 0.40 | 0.0049 | 0.0121 | n,u |
| iscx2 | xgb | ip.flags | 0.24 | 0.0000 | 0.0000 | u |
| iscx2 | xgb | ip.tos | 0.37 | 0.2603 | 0.6962 | n |
| iscx2 | xgb | tcp.flags | 0.40 | 0.0005 | 0.0012 | u |
| iscx_nonvpn_apps | cnn | ip.flags | 0.33 | 0.0581 | 0.1744 | n |
| iscx_nonvpn_apps | cnn | ip.tos | 0.17 | 0.0006 | 0.0034 | u |
| iscx_nonvpn_apps | cnn | payload | 0.48 | 0.0843 | 0.1751 | n |
| iscx_nonvpn_apps | cnn | tcp.flags | 0.49 | 0.0021 | 0.0043 | u |
| iscx_nonvpn_apps | cnn | tcp.ts | 0.46 | 0.0569 | 0.1252 | n |
| iscx_nonvpn_apps | rf | ip.flags | 0.33 | 0.0914 | 0.2732 | n |
| iscx_nonvpn_apps | rf | ip.tos | 0.17 | 0.0618 | 0.3626 | n |
| iscx_nonvpn_apps | rf | payload | 0.48 | 0.0611 | 0.1269 | n |
| iscx_nonvpn_apps | rf | tcp.flags | 0.49 | 0.0187 | 0.0379 | n |
| iscx_nonvpn_apps | rf | tcp.ts | 0.46 | 0.1224 | 0.2685 | n |
| iscx_nonvpn_apps | xgb | ip.flags | 0.33 | 0.0213 | 0.0636 | n |
| iscx_nonvpn_apps | xgb | ip.tos | 0.17 | 0.0468 | 0.2761 | n |
| iscx_nonvpn_apps | xgb | payload | 0.48 | 0.0059 | 0.0123 | u |
| iscx_nonvpn_apps | xgb | tcp.flags | 0.49 | 0.0025 | 0.0050 | u |
| iscx_nonvpn_apps | xgb | tcp.ts | 0.46 | 0.2096 | 0.4599 | n |
| iscx_vpn_apps | cnn | ip.flags | 0.26 | 0.0104 | 0.0394 | n,u |
| iscx_vpn_apps | cnn | ip.tos | 0.46 | 0.0604 | 0.1330 | n,u |
| iscx_vpn_apps | cnn | payload | 0.49 | 0.0715 | 0.1450 | n |
| iscx_vpn_apps | cnn | tcp.flags | 0.42 | 0.0018 | 0.0044 | u |
| iscx_vpn_apps | rf | ip.flags | 0.26 | 0.0504 | 0.1909 | n |
| iscx_vpn_apps | rf | ip.tos | 0.46 | 0.1295 | 0.2840 | n |
| iscx_vpn_apps | rf | payload | 0.49 | 0.0482 | 0.0977 | n |
| iscx_vpn_apps | rf | tcp.flags | 0.42 | 0.0121 | 0.0289 | n,u |
| iscx_vpn_apps | xgb | ip.flags | 0.26 | 0.0050 | 0.0188 | u |
| iscx_vpn_apps | xgb | ip.tos | 0.46 | 0.1243 | 0.2736 | n |
| iscx_vpn_apps | xgb | payload | 0.49 | 0.0039 | 0.0079 | u |
| iscx_vpn_apps | xgb | tcp.flags | 0.42 | 0.0027 | 0.0063 | u |
| ustc2 | cnn | ip.flags | 0.39 | 0.0024 | 0.0063 | u |
| ustc2 | cnn | ip.ttl | 0.39 | 0.0017 | 0.0043 | u |
| ustc2 | cnn | payload | 0.16 | 0.0139 | 0.0883 | n,u |
| ustc2 | rf | ip.flags | 0.39 | 0.0192 | 0.0493 | n,u |
| ustc2 | rf | ip.ttl | 0.39 | 0.0194 | 0.0496 | n,u |
| ustc2 | rf | payload | 0.16 | 0.0273 | 0.1733 | n,u |
| ustc2 | xgb | ip.flags | 0.39 | 0.0000 | 0.0000 | u |
| ustc2 | xgb | ip.ttl | 0.39 | 0.0000 | 0.0000 | u |
| ustc2 | xgb | payload | 0.16 | 0.0030 | 0.0188 | u |
| ustc_all | cnn | ip.flags | 0.20 | 0.0242 | 0.1203 | n |
| ustc_all | cnn | payload | 0.39 | 0.1637 | 0.4200 | n |
| ustc_all | cnn | tcp.ts | 0.49 | 0.1378 | 0.2785 | n |
| ustc_all | rf | ip.flags | 0.20 | 0.0497 | 0.2477 | n |
| ustc_all | rf | payload | 0.39 | 0.1507 | 0.3867 | n |
| ustc_all | rf | tcp.ts | 0.49 | 0.1494 | 0.3017 | n |
| ustc_all | xgb | ip.flags | 0.20 | 0.0115 | 0.0568 | u |
| ustc_all | xgb | payload | 0.39 | 0.0116 | 0.0297 | u |
| ustc_all | xgb | tcp.ts | 0.49 | 0.2806 | 0.5669 | n |
| ustc_malware | cnn | ip.flags | 0.35 | 0.0409 | 0.1194 | n,u |
| ustc_malware | cnn | payload | 0.25 | 0.0679 | 0.2711 | n |
| ustc_malware | rf | ip.flags | 0.35 | 0.0927 | 0.2687 | n |
| ustc_malware | rf | payload | 0.25 | 0.0533 | 0.2130 | n |
| ustc_malware | xgb | ip.flags | 0.35 | 0.0180 | 0.0522 | n,u |
| ustc_malware | xgb | payload | 0.25 | 0.0092 | 0.0366 | u |
| vnat_apps | cnn | ip.tos | 0.42 | 0.0004 | 0.0008 | u |
| vnat_apps | cnn | ip.ttl | 0.35 | 0.0080 | 0.0232 | u |
| vnat_apps | cnn | tcp.flags | 0.44 | 0.0005 | 0.0010 | u |
| vnat_apps | rf | ip.tos | 0.42 | 0.1000 | 0.2371 | n |
| vnat_apps | rf | ip.ttl | 0.35 | 0.1410 | 0.4062 | n |
| vnat_apps | rf | tcp.flags | 0.44 | 0.0191 | 0.0436 | n,u |
| vnat_apps | xgb | ip.tos | 0.42 | 0.0665 | 0.1575 | n,u |
| vnat_apps | xgb | ip.ttl | 0.35 | 0.1836 | 0.5289 | n |
| vnat_apps | xgb | tcp.flags | 0.44 | 0.0002 | 0.0004 | u |

## Split, seed 0 (flows per class, training share of packets)

- iscx2: facebook: 198 flows, 139 train, share 0.70; ftps: 94 flows, 66 train, share 0.70
- iscx_nonvpn_apps: facebook: 84 flows, 59 train, share 0.70; hangouts: 48 flows, 34 train, share 0.70; skype: 160 flows, 112 train, share 0.70; email: 239 flows, 167 train, share 0.70; ftps: 50 flows, 35 train, share 0.70; sftp: 66 flows, 46 train, share 0.70; scp: 151 flows, 106 train, share 0.70; netflix: 191 flows, 134 train, share 0.70; spotify: 108 flows, 76 train, share 0.70; vimeo: 243 flows, 170 train, share 0.70; youtube: 229 flows, 160 train, share 0.70
- iscx_vpn_apps: facebook: 192 flows, 134 train, share 0.70; ftps: 88 flows, 62 train, share 0.70; sftp: 11 flows, 8 train, share 0.68; netflix: 96 flows, 67 train, share 0.70; vimeo: 93 flows, 65 train, share 0.70; youtube: 63 flows, 44 train, share 0.70; spotify: 69 flows, 48 train, share 0.70; email: 143 flows, 100 train, share 0.69; bittorrent: 182 flows, 127 train, share 0.70
- ustc2: Miuref: 3912 flows, 2738 train, share 0.70; Geodo: 4560 flows, 3192 train, share 0.70
- ustc_all: Cridex: 968 flows, 678 train, share 0.70; Geodo: 969 flows, 678 train, share 0.70; Htbot: 597 flows, 418 train, share 0.70; Miuref: 941 flows, 659 train, share 0.70; Neris: 764 flows, 535 train, share 0.70; Nsis-ay: 213 flows, 149 train, share 0.70; Shifu: 305 flows, 214 train, share 0.70; Virut: 920 flows, 644 train, share 0.70; Zeus: 838 flows, 587 train, share 0.70; BitTorrent: 965 flows, 676 train, share 0.70; FTP: 989 flows, 692 train, share 0.70; Gmail: 948 flows, 664 train, share 0.70; MySQL: 993 flows, 695 train, share 0.70; Outlook: 968 flows, 678 train, share 0.70; Skype: 957 flows, 670 train, share 0.70; SMB: 971 flows, 680 train, share 0.70; Weibo: 978 flows, 685 train, share 0.70; WorldOfWarcraft: 942 flows, 659 train, share 0.70
- ustc_malware: Cridex: 1857 flows, 1300 train, share 0.70; Geodo: 1925 flows, 1348 train, share 0.70; Htbot: 1037 flows, 726 train, share 0.70; Miuref: 1796 flows, 1257 train, share 0.70; Neris: 1438 flows, 1007 train, share 0.70; Nsis-ay: 281 flows, 197 train, share 0.70; Shifu: 322 flows, 225 train, share 0.70; Virut: 1712 flows, 1198 train, share 0.70; Zeus: 1503 flows, 1052 train, share 0.70
- vnat_apps: ssh: 560 flows, 392 train, share 0.70; rdp: 13 flows, 9 train, share 0.69; sftp: 11 flows, 8 train, share 0.70; scp: 30 flows, 21 train, share 0.70; netflix: 71 flows, 50 train, share 0.70; youtube: 153 flows, 107 train, share 0.70; vimeo: 308 flows, 216 train, share 0.70; skype: 628 flows, 440 train, share 0.70
