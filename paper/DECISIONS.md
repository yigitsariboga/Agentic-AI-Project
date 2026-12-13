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
