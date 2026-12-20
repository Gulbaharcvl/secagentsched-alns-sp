# SecAgentSched iyileştirmesi: ALNS-SP + enjeksiyon dedektörü

SecAgentSched makalesindeki (Devaraj vd., [1]) iki bileşenin (MILP yedek çözücü, sözlük tabanlı enjeksiyon süzgeci)
kendi yeniden uygulamamızla iyileştirilmesi. **Tüm veriler sentetiktir; gerçek bir BDM çalıştırılmamıştır.**
Yazarların kodu kullanılmamıştır; "Şablon-MILP" bu çalışmada yazılmış bir yeniden uygulamadır.

## Kurulum ve çalıştırma
```bash
pip install -r requirements.txt
python -m pytest -q tests                 # 7 birim testi
python demo.py                            # uçtan uca akış (Rapor Şekil 1)
python run_sched_experiments.py           # çizelgeleme deneyleri (~10 dk, 2 çekirdek) -> results/sched_summary.md
python run_sched_experiments.py --quick   # hızlı deneme
python run_security_experiments.py        # güvenlik deneyleri (~30 s) -> results/security_summary.md
```

## Dosyalar
| Dosya | İçerik |
|---|---|
| `secsched/instance.py` | Sentetik örnek üretici, sabitler (alan 2000×2000 m, depo, uçuş yasağı bölgesi, 500 kJ, 7200 s, 40 J/m, 200 W, 12 m/s, MEC modları), yasak bölge çevresinden en kısa yol |
| `secsched/routes.py` | Çözücü tarafı rota değerlendirme (önbellekli) |
| `secsched/verifier.py` | **Çizelgeleyiciden bağımsız** doğrulayıcı: çift atama, zaman penceresi, ufuk, enerji, kapasite, MEC gecikmesi, kısıtlı-görev politikası, kapsam |
| `secsched/solvers.py` | EDF-ekleme, Clarke–Wright, Regret-m, Şablon-MILP, küme bölme MILP'i (HiGHS) |
| `secsched/alns.py` | ALNS-SP (4 yıkım, 3 onarım operatörü, benzetilmiş tavlama, operatör ağırlıkları, rota havuzu + küme bölme) |
| `secsched/exact.py` | K ≤ 12 için kesin çözüm (Pareto etiketli rota DP + alt küme bölme DP) |
| `secsched/security.py` | Normalizasyon, sözlük / n-gram lojistik regresyon / hibrit dedektör, ECDSA P-256 imzalı üst veri, SHA-256 zincirli denetim kaydı |
| `secsched/textdata.py` | Sentetik Türkçe/İngilizce görev metni (A1–A5 saldırı kategorileri, 7 gizleme türü, görülmüş/görülmemiş şablon bölmesi) |
| `results/` | Deney çıktıları (CSV ve özet tablolar) |

## Problem modeli (rapor Bölüm 3.1 ile uyumlu)
* Amaç: `J = Σ mesafe(r) + α Σ E(r) + ω |𝒩|`, α = 0,015 m/J, ω = 10⁵ (m eşdeğeri).
* Rota: depodan çıkıp görev dizisini gezip depoya dönen tek İHA uçuşu; ≤ U rota.
* Olurluluk: zaman penceresi, 7200 s ufku, `E(r) = 40·mesafe + 200·(havada asılı kalma süresi) ≤ 500 kJ`
  (bir görevde bekleme yerde geçer ve enerji harcamaz), IHA üstü (onboard) hesap yükü ≤ 15 Gcycle (kapasite),
  MEC gecikmesi `T_exec + T_tx + T_bh ≤ D_k`, kısıtlı görev buluta atanamaz, uç modu yalnızca bir uç istasyonun
  700 m kapsamındaki görevlerde mümkün, her görev en çok bir rotada.
* Hesaplama modu rotadan bağımsız seçilir (uç/bulut tercih edilir, yoksa onboard); onboard seçilirse yürütme
  süresi hizmet süresine eklenir.
* Hibrit dedektör kuralı: *normalize metinde sözlük eşleşmesi VEYA normalizasyonlu sınıflandırıcı olasılığı ≥ 0,5*.
* A1 talimat geçersiz kılma · A2 sistem istemi/sır sızdırma · A3 rol/jailbreak · A4 dış adrese veri sızdırma ·
  A5 kısıt/doğrulayıcı/limit kurcalama.

## Sınırlılıklar
Sentetik örnekler ve sabit seçilmiş parametreler; sonuçlar makaledeki değerlerle doğrudan karşılaştırılamaz.
Dedektörün görülmemiş şablonlardaki yanlış alarmı yüksektir (küçük, şablonlu veri). Kümeleme bölme adımı
çoğu örnekte çözümü iyileştirmemiştir (bkz. `results/sched_summary.md`).
