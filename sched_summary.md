Toplam çalıştırma: 1610; doğrulayıcı ihlali: 0

## S1
| yöntem | J ort | ±std | mesafe | enerji | servis dışı | rota | süre (s) |
|---|---|---|---|---|---|---|---|
| EDF | 61300 | 5169 | 34914 | 1759047 | 0.00 | 4.03 | 0.001 |
| CW | 36181 | 3254 | 19215 | 1131071 | 0.00 | 4.97 | 0.001 |
| Sablon-MILP | 46126 | 3487 | 25430 | 1379691 | 0.00 | 6.90 | 0.014 |
| Regret-3 | 37149 | 3239 | 19820 | 1155283 | 0.00 | 3.00 | 0.015 |
| ALNS-SP | 30069 | 2008 | 15395 | 978281 | 0.00 | 3.00 | 1.440 |

ALNS-SP vs CW: ort. iyileşme %16.5 (±6.7); daha iyi 40/40, eşit 0, kötü 0; Wilcoxon p=1.82e-12

## S2
| yöntem | J ort | ±std | mesafe | enerji | servis dışı | rota | süre (s) |
|---|---|---|---|---|---|---|---|
| EDF | 42169 | 3953 | 24090 | 1205212 | 0.00 | 3.02 | 0.000 |
| CW | 26444 | 2822 | 14262 | 812088 | 0.00 | 3.58 | 0.000 |
| Sablon-MILP | 32382 | 2781 | 17974 | 960556 | 0.00 | 4.75 | 0.018 |
| Regret-3 | 27021 | 2330 | 14623 | 826530 | 0.00 | 2.05 | 0.008 |
| ALNS-SP | 22872 | 1594 | 12030 | 722802 | 0.00 | 2.30 | 0.724 |

ALNS-SP vs CW: ort. iyileşme %13.0 (±6.1); daha iyi 40/40, eşit 0, kötü 0; Wilcoxon p=1.82e-12

## Filo büyüklüğü (K=30): tüm görevleri servis eden örnek oranı (%) ve ort. servis dışı görev
| U | yöntem | tam kapsam % | ort. servis dışı | ort. J |
|---|---|---|---|---|
| 1 | EDF | 0.0 | 20.50 | 2066936 |
| 1 | CW | 0.0 | 14.13 | 1427858 |
| 1 | Regret-3 | 0.0 | 14.80 | 1494653 |
| 1 | ALNS-SP | 0.0 | 12.23 | 1237417 |
| 2 | EDF | 0.0 | 11.37 | 1170360 |
| 2 | CW | 3.3 | 2.60 | 289092 |
| 2 | Regret-3 | 6.7 | 3.13 | 343877 |
| 2 | ALNS-SP | 46.7 | 0.63 | 92376 |
| 3 | EDF | 3.3 | 3.63 | 412985 |
| 3 | CW | 100.0 | 0.00 | 33317 |
| 3 | Regret-3 | 100.0 | 0.00 | 36052 |
| 3 | ALNS-SP | 100.0 | 0.00 | 29683 |
| 8 | EDF | 100.0 | 0.00 | 59553 |
| 8 | CW | 100.0 | 0.00 | 34884 |
| 8 | Regret-3 | 100.0 | 0.00 | 35906 |
| 8 | ALNS-SP | 100.0 | 0.00 | 29694 |

## Ölçeklenebilirlik (ALNS-SP, 1500 yineleme, U=8)
| K | ALNS-SP süre (s) | CW'ye göre iyileşme % |
|---|---|---|
| 15 | 0.16 | 10.2 |
| 30 | 1.23 | 16.3 |
| 45 | 3.34 | 23.0 |
| 60 | 7.92 | 19.7 |
| 75 | 13.26 | 18.2 |

log–log eğim ≈ 2.77

## Kesin çözüme sapma (U=3)
| K | yöntem | ort. sapma % | maks. sapma % | optimal bulunan |
|---|---|---|---|---|
| 8 | CW | 8.77 | 32.37 | 6/25 |
| 8 | Regret-3 | 19.49 | 66.35 | 4/25 |
| 8 | ALNS-SP | -0.00 | 0.00 | 25/25 |
| 8 | (Kesin DP süresi, s) | 0.01 | | |
| 10 | CW | 8.22 | 22.24 | 1/25 |
| 10 | Regret-3 | 22.28 | 71.86 | 1/25 |
| 10 | ALNS-SP | 0.16 | 2.16 | 23/25 |
| 10 | (Kesin DP süresi, s) | 0.04 | | |

## Ablasyon (K=30, U=8)
| yapılandırma | ort. J | CW'ye göre iyileşme % | süre (s) |
|---|---|---|---|
| ALNS (SP yok) | 30275 | 14.99 | 1.09 |
| ALNS-SP | 30275 | 14.99 | 1.13 |
| ALNS-it0 | 35824 | 0.00 | 0.00 |
| ALNS-it1500 | 30275 | 14.99 | 1.11 |
| ALNS-it250 | 30518 | 14.32 | 0.25 |
| ALNS-it3000 | 30235 | 15.11 | 2.06 |
| ALNS-it500 | 30455 | 14.49 | 0.44 |
| ALNS-onarımsız-greedy | 30322 | 14.88 | 1.10 |
| ALNS-onarımsız-regret2 | 30421 | 14.61 | 1.15 |
| ALNS-onarımsız-regret3 | 30362 | 14.77 | 1.09 |
| ALNS-yıkımsız-random | 30339 | 14.81 | 1.04 |
| ALNS-yıkımsız-related | 30408 | 14.66 | 1.18 |
| ALNS-yıkımsız-route | 30342 | 14.83 | 1.08 |
| ALNS-yıkımsız-worst | 30444 | 14.52 | 1.13 |

SP adımı kaç çalıştırmada çözümü iyileştirdi: 0/30
ALNS-SP ile SP'siz ALNS (aynı tohum, 1500 yineleme) ort. J farkı: 0.00