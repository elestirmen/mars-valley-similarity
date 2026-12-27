# Puan Kapadokya'ya özgü mü: kurallar (27 Aralık 2026)

Bu dosya sınamanın hiçbir sonucu görülmeden yazıldı. Önceden bilinenler: Kapadokya listesi (72 m'lik taramada 28.010 kare), yalnız vadi ağı uzunluğunun vadi
bulmada puan kadar iyi olduğu (AUC 0,818 ve 0,821) ve 80 karelik listede ikisinin %42,5 ortak olduğu. Neden yapılıyor: makalenin gönderim öncesi incelemesinde
"başka beş vadi başvuru alınsa aynı liste çıkabilir" denildi; bu hiç sınanmamıştı. Puanın tanımı, ağırlıkları ve ölçekleri değişmez.

**Soru.** Beş Kapadokya vadisi yerine Dünya'nın başka vadili yerleri başvuru alınsa, Mars'ta seçilen kareler değişir mi? Yeni liste, Kapadokya'nın başka
vadileriyle kurulan listelerden daha mı uzak düşer?

**Başvuru havuzları.** İkisi de rastgele noktalardan, aynı kuralla kurulur; seçimde görüntüye, ada ve Mars sonucuna bakılmaz.

- *Dünya*: ±60 derece arasında alan bakımından düzgün dağılmış rastgele kara noktaları (tohum 71), Copernicus karosu olan ilk 500 nokta. Orta Anadolu kutusu
  (37-40 K, 33-37 D) dışarıda bırakılır.
- *Kapadokya*: 38,15-38,85 K, 34,20-35,20 D kutusunda rastgele noktalar (tohum 72), ilk 120 nokta. Beş başvuru vadisinin merkezine ve havuza daha önce girmiş
  noktalara 8,4 km'den yakın olanlar alınmaz.
- Her nokta puandaki gibi ölçülür: Mars ayrıntısına yumuşatılmış GLO-30, 8,4 km kare, merkez ve 1,5 km kaydırılmış dört pencerenin ortancası. Zaman kazanmak için
  önce yalnız merkez ölçülür; ağı 25 km'nin altında olan nokta bırakılır. Suyu %10'u ya da boşluğu %2'yi aşan pencere geçersizdir.
- Havuza girme koşulu: ortanca vadi ağı en az 29,8 km (beş vadinin en kısası). Böylece kıyas vadili yerler arasındadır.
- *Benzer Dünya* alt havuzu: ayrıca ortanca eğim, %90 eğimi, yerel yükselti farkı ve vadi derinliği beş vadinin aralığında (alt uç 1,25'e bölünür, üst uç 1,25 ile çarpılır).
- Kapadokya havuzunda 8'den az yer kalırsa aynı tohumla noktalar sürdürülür (en çok 400).

**Hesap.** Her havuzdan rastgele beşliler çekilir (500'er beşli, tohum 73; Kapadokya havuzu küçükse aynı beşli yinelenmez). Beşli, puandaki beş vadinin yerine konur; kareler
puanlanır ve en yüksek puanlı 28.010 kare seçilir (Kapadokya listesiyle aynı sayı). Taramada üst sınırla elenip bütün ölçüleri alınmamış karelere, eksik ölçülerin
uzaklığı sıfır sayılarak üst sınır verilir; seçilenlerin eşiğini geçebilecek olanların payı yazılır. Bu pay Dünya beşlilerinin ortancasında %5'i aşarsa karar bu kareler
ölçüldükten sonra verilir.

**Ölçülen.** *Ortak pay*: beşlinin listesindeki karelerin yüzde kaçı Kapadokya listesinde de var.

**Karar (yalnız asıl kıyas için: Dünya havuzu, bütün kareler).** p = ortak payı, Kapadokya beşlilerinin ortancasına ulaşan ya da onu geçen Dünya beşlilerinin oranı.

- p en çok 0,05: liste, başvurunun Kapadokya olmasına bağlıdır; puan yalnız "vadili yer" bulmuyor.
- 0,05 ile 0,25 arası: Kapadokya'ya bağlılık zayıf.
- 0,25'in üstü: puan Kapadokya'ya özgü değil, daha geniş bir arazi sınıfını buluyor; makalenin asıl iddiası buna göre daraltılır.

**Yan sonuçlar** (karara girmez, hepsi yazılır): aynı hesap "benzer Dünya" havuzuyla; yalnız haritalı vadisi olan 48.507 kare içinde ilk 9742 kare ile; yalnız vadi ağı uzunluğuna göre
seçilen 28.010 karenin ortak payı; her beşlinin 2000 vadili / 2000 yakın vadisiz karedeki AUC'si.

**Sınırlar.** Kapadokya havuzu tek bir yörenin yerleridir ve beş vadiye coğrafi olarak yakındır; yüksek ortaklık kaya türünden, iklimden ya da ortak yükselti verisinden gelebilir.
Sınama puanın hangi başvuruya bağlı olduğunu gösterir, seçilen yerlerin bir uzmanın gözünde Kapadokya'ya benzediğini göstermez.

---

**Değişiklik 1 (27 Aralık 2026, sonuç görüldükten sonra).** Yalnız denetim satırı düzeltildi: yeniden hesaplanan puan, taramanın eski bloklarında sürüm 3 puanını tutan sütunla
karşılaştırılıyordu (`denetim_puan_farki` = 35). Doğru sütunla fark sıfıra yakın ve eşiği geçen kare sayısı 28.010'dur. Karar, eşikler ve öbür sayılar değişmedi; ilk çıktı `cikti/ozgulluk_ilk.json`.
Sınamadan önceki özetler `cikti/dondurma_ozgulluk.json` içinde "degisiklik" altında durur.
