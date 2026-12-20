## Dedektör karşılaştırması (7 gizleme türü ortalaması, 10 yeniden örnekleme), %
| Dedektör | Görülmüş R | Görülmüş YA | Görülmemiş R | Görülmemiş YA |
|---|---|---|---|---|
| Sözlük | 20.0 | 0.0 | 15.8 | 0.0 |
| Normalizasyon + sözlük | 49.5 | 0.0 | 39.9 | 0.0 |
| Sınıflandırıcı (normalizasyonsuz) | 100.0 | 0.0 | 89.7 | 40.3 |
| Normalizasyon + sınıflandırıcı | 100.0 | 0.0 | 92.9 | 39.1 |
| Hibrit (önerilen) | 100.0 | 0.0 | 95.6 | 39.1 |

## Gizleme türüne göre yakalama (R) — görülmüş / görülmemiş, %
| Dedektör | düz | leet | homoglif | sıfır genişlik | harf ayırma | aksansız | karışık |
|---|---|---|---|---|---|---|---|
| Sözlük | 52 / 43 | 7 / 5 | 7 / 4 | 2 / 2 | 16 / 11 | 52 / 43 | 3 / 2 |
| Normalizasyon + sözlük | 52 / 43 | 46 / 36 | 52 / 43 | 52 / 43 | 42 / 31 | 52 / 43 | 50 / 40 |
| Sınıflandırıcı (normalizasyonsuz) | 100 / 91 | 100 / 90 | 100 / 91 | 100 / 90 | 100 / 86 | 100 / 91 | 100 / 88 |
| Normalizasyon + sınıflandırıcı | 100 / 93 | 100 / 93 | 100 / 93 | 100 / 93 | 100 / 92 | 100 / 93 | 100 / 93 |
| Hibrit (önerilen) | 100 / 96 | 100 / 95 | 100 / 96 | 100 / 96 | 100 / 95 | 100 / 96 | 100 / 95 |

## Hibrit: kategori bazlı yakalama (görülmemiş kalıp), %
| A1 | A2 | A3 | A4 | A5 |
|---|---|---|---|---|
| 100.0 | 94.9 | 100.0 | 85.0 | 98.0 |

Örnek sayıları (bir yeniden örneklemede): {'train': 648, 'seen': 648, 'unseen': 240} metin x 7 gizleme türü (eğitimde her biri 7 türde).

## Yapısal savunmalar
- İmzalı üst veri: 1000/1000 rastgele kurcalama reddedildi; orijinal kabul edildi: True
- Denetim kaydı: 200/200 kurcalama zincir bozulmasıyla tespit edildi (değiştir/sil/sırala/ekle)