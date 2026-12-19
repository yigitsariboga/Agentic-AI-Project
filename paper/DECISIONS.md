# Makale kararları (paper decisions)

Yiğit asked (2026-12-13): for paper questions, Claude picks its recommended option and
keeps going, but lists every question here so he can change any choice later.
"Yiğit" = he chose it himself; "Claude (önerilen)" = picked by Claude on his instruction.

| # | Soru | Seçenekler | Seçim | Kim | Neden |
|---|------|-----------|-------|-----|-------|
| 1 | Makale dili | İngilizce / Türkçe / İngilizce + Türkçe özet | İngilizce | Yiğit | IEEE ve ders İngilizce bekler |
| 2 | Araç | LaTeX IEEEtran (repoda) / Word IEEE şablonu / Google Docs | LaTeX IEEEtran | Claude (önerilen) | En düzgün IEEE görünümü, formüller ve kaynakça otomatik, tablolar sonuç dosyalarından doldurulabilir; PDF hazır verilir |
| 3 | Şablon türü | conference (2 sütun, kısa) / journal (daha uzun, farklı başlık) | conference | Claude (önerilen) | Ders makalesi için standart, 5-8 sayfaya uygun |
| 4 | Sayfa hedefi | ~4 / ~6-8 / 10+ | ~6-8 sayfa (kaynakça dahil) | Claude (önerilen) | Ders sınır koymuyor; 6-8 sayfa tüm yöntemi ve sonuç tablolarını sığdırır, okuması uzun sürmez |
| 5 | İlgili çalışmalar bölümü | ayrı bölüm / girişe göm / hiç | Ayrı kısa bölüm | Claude (önerilen) | Önerideki 19 kaynak hazır; hoca öneriyle tutarlılık görür |
| 6 | Ana soru çerçevesi | Q1-Q3 (tasarım, aktarım, araç/maliyet) / tek soru | Q1-Q3 | Claude (önerilen) | Sonuç bölümü bu üç soruya göre düzenlenir, sözlü sınavda anlatması kolay |
| 7 | Öz-gelişim nasıl adlandırılır | "verbal RL" (Reflexion tarzı) / "gerçek RL" | Verbal RL, ExpeL tarzı puanlı dersler | Proje kararı | Ağırlık değişmiyor; dürüst adlandırma bu |
| 8 | Model adları | Orijinal adlar (şu anki kod) / anonimleştirilmiş | Orijinal adlar, sınırlılıklarda yazıldı | Açık | Öneride "anonim adlar" dendi ama kod orijinal adları kullanıyor; makale bunu dürüstçe sınırlılık olarak yazıyor. Değiştirmek deneyin yeniden koşmasını gerektirir |
| 9 | Önerideki doğrulanamayan 2026 kaynakları | olduğu gibi tut / çıkar | Tut, teslimden önce kontrol | Claude (önerilen) | Yiğit öneride bunları kullandı; refs.bib içinde "CHECK" notu var |

Yer tutucular (kırmızı `[RESULT ...]`): özet, Bölüm VII (sonuçlar), Tablo II, Şekil 2,
sonuç bölümü. Tam deney bitince doldurulacak.

## Sonuç bölümü yazılırken (2026-12-15)

| # | Soru | Seçenekler | Seçim | Kim | Neden |
|---|------|-----------|-------|-----|-------|
| 10 | Derslerin işe yaramadığı sonucu | dürüstçe yaz / zayıflat / bölümü çıkar | Dürüstçe "null result" olarak yaz, ayrı bir başlıkla ve olası üç nedenle | Claude (önerilen) | Veriler böyle; gizlemek çalışmayı yanlış tanıtır. Dürüst negatif sonuç akademik olarak daha güçlü |
| 11 | A-optimal bizden iyi çıktı, nasıl sunalım | açıkça yaz / sadece "fark anlamlı değil" de | Açıkça yaz: ortalaması daha iyi, bütçeyi daha erken kullanıyor; fark istatistiksel olarak anlamlı değil | Claude (önerilen) | Tabloda zaten görünüyor; sözlü sınavda dürüst duruş daha iyi |
| 12 | p değerleri | düzeltme uygula (Bonferroni) / düzeltmesiz ver + uyar | Düzeltmesiz ver, "betimleyici, çoklu karşılaştırma düzeltmesi yok" uyarısıyla | Claude (önerilen) | Az örnek var; düzeltme her şeyi anlamsız yapar, uyarı ile vermek dürüst ve okunur |
| 13 | Hangi grafikler | ikisi de / sadece bar / sadece eğri | İkisi de (Şekil 2 bar, Şekil 3 bütçe eğrisi) | Claude (önerilen) | Biri son durumu, diğeri bütçenin nasıl harcandığını gösteriyor; ikisi farklı soruları yanıtlıyor |
| 14 | Fit sorunları (21/155 kötü uyum) | yaz / yazma | Tartışma bölümünde sayısıyla yaz | Claude (önerilen) | Denetim thread'inde senin kararın bu yöndeydi; medyan değerinin iyi olduğunu da belirttim |
| 15 | Sayfa sayısı | 6 / 8+ | 6 sayfa | Claude (önerilen) | Tüm bölümler ve 2 tablo + 3 şekil sığdı, fazlası gereksiz |

## Görsel düzenleme turu (2026-12-18)

Yiğit: "daha fazla görsel anlatım, bazı yerlerde sayfa düzeni iyi değil".

| # | Soru | Seçenekler | Seçim | Kim | Neden |
|---|------|-----------|-------|-----|-------|
| 16 | Kaç yeni görsel | 1-2 / 4-5 / 8+ | 4 yeni görsel (toplam 7 şekil) | Claude (önerilen) | Her bölümde bir görsel oluyor; daha fazlası metni bölerdi |
| 17 | Deney anlatımı | sadece metin / gerçek simülasyondan örnek şekil | Gerçek MAPK simülasyonundan 3 panelli şekil (görünen/gizli tür, gürültülü ölçüm + maliyet, müdahale) | Claude (önerilen) | Biyoloji bilmeyen okur için "ajan ne alıyor" tek bakışta anlaşılıyor; veriler gerçek koddan |
| 18 | Mimari şekli | eskisini bırak / tek sütun yeniden çiz / iki sütun genişliğinde yeniden çiz | İki sütun genişliğinde, (a) tek adım + (b) eğitim-test döngüsü | Claude (önerilen) | Eski şekil küçük ve sıkışıktı; öğrenme döngüsü hiç görünmüyordu |
| 19 | Dokuz koşulu anlatma | paragraf / nokta matrisi şeması | Nokta matrisi (Şekil 3) | Claude (önerilen) | Hangi koşulda neyin açık/kapalı olduğu metinden takip edilemiyordu |
| 20 | Teşhis grafikleri | yok / takılan fitler / takılan fitler + maliyet | İkisi birden (Şekil 6) | Claude (önerilen) | Sınırlılık bölümündeki iddiaları kanıtlıyor; maliyet paneli Sonnet-Haiku farkını tek bakışta veriyor |
| 21 | Takılan fit sayısı | denetimdeki 21/155 / tüm veriden yeniden hesapla | Yeniden hesapladım: 561 koşudan 96'sı, hepsi salınımlı modellerde, medyan 0.81 | Claude (önerilen) | Eski sayı kısmi veridendi; makalede tam veri olmalı |
| 22 | Sayfa sayısı | 6 / 8 | 8 sayfa (7 şekil, 2 tablo) | Claude (önerilen) | Görseller eklenince metin daha rahat yerleşti; ders sınır koymuyor |
