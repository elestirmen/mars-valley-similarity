# Benzerlik puanı: tanım (Mars sonuçları görülmeden yazıldı)

> **Geçerli olan, dosyanın sonundaki Sürüm 2'dir.** Aşağıdaki ilk bölüm sürüm 1'dir; Dünya sınavını geçemediği için bırakıldı.

Yazılma: 23 Aralık 2026. Bu dosya yazılırken yalnız Göreme penceresinin ölçümleri ve aday olmayan 13 Mars noktasının ayrıntı
düzeyi biliniyordu; Ihlara, Soğanlı ve diğer sınama alanlarının ölçümü yapılmamış, hiçbir Mars alanı puanlanmamıştı. Dondurulan
dosyaların SHA-256 özetleri `cikti/dondurma.json` içindedir. Sonradan yapılan her değişiklik bu dosyanın sonuna ve rapora yazılır.

**Pencere.** 12 x 12 km ölçüm karesi, çevresinde 3 km pay. İzdüşüm: pencere merkezinde yerel eşit alanlı (LAEA), metre.
Boyutlar gerçek ölçektedir; kütleçekimi farkı için düzeltme yapılmaz.

**Ayrıntı eşitleme.** MESA, HiRISE stereo DEM'lere göre kısa dalga boylarında zayıf (13 yerde medyan genlik oranı 450 m'de 0,46,
1100 m'de 0,69). Dünya DEM'leri bu eğriyle, G(L) = 1 / (1 + (530 m / L)^0,95), bulanıklaştırılır. Sonra iki gezegene aynı Gauss
süzgeci (sigma 75 m) uygulanır, 60 m'lik ızgaraya inilir.

**Ölçütler ve ağırlıklar**

| ölçüt | nasıl ölçülür | dönüşüm | ağırlık |
|---|---|---|---|
| ortanca eğim | eğimin %50'liği | log | 0,10 |
| dik kesim eğimi | eğimin %90'lığı | log | 0,10 |
| yerel yükselti farkı | 500 m yarıçapta en yüksek - en alçak, ortanca | log | 0,15 |
| vadi derinliği | vadi tabanı ağında, 1 km yarıçaplı kapama yüzeyine göre derinlik, ortanca | log | 0,15 |
| vadi aralığı | dört yöndeki kesitlerde kesit boyu / vadi sayısı (en az 10 m belirgin) | log | 0,10 |
| vadi yoğunluğu | havzası >= 0,25 km2 ve derinliği >= 10 m olan kanalların boyu / alan | karekök | 0,10 |
| düz plato oranı | eğim < 5 derece, vadi dışı, 1 km içinde >= 20 m derin vadi var | yok | 0,15 |
| yön düzeni | yamaç yönlerinin çift açılı bileşkesi, 0 (her yön) - 1 (hepsi paralel) | yok | 0,10 |
| dallanma | vadi ağının km'si başına kavşak | yok | 0,05 |

**Puan.** Her ölçütte başvurudan uzaklık d = (değer - başvuru) / ölçek, en çok ±3. Başvuru: Göreme merkezi ve 3 km kaydırılmış dört
pencerenin ortancası. Ölçek: ±60 derece arasındaki 100 rastgele kara penceresinin dağılım genişliği (çeyrekler arası / 1,349; en az
standart sapmanın yarısı). Puan = 100 exp(-karekök(toplam ağırlık x d2)). 100 Göreme'nin kendisidir.

**Dünya sınavı (geçmezse Mars'a geçilmez).** Merkez pencerelerle ve beş pencerenin ortancasıyla ayrı ayrı:
1. Ihlara ile Soğanlı'nın düşük olanı; Konya Ovası, Büyük Kanyon ve Erciyes yamacının hepsinden yüksek.
2. Ihlara ve Soğanlı, rastgele Dünya karalarının en az %80'inden daha benzer.
Bandelier için beklenti yok (ara örnek). Lut Çölü yardangları ek sınamadır: Ihlara ve Soğanlı'nın altında kalması beklenir.

**Mars kuralları.** Çekirdeğin %10'undan fazlası dolgu (provenance 0 değil) ya da veri yoksa pencere elenir, yerine yenisi çekilir.
Kalan dolgu pikselleri ölçüme girmez. Robbins kataloğundaki kraterler (çap >= 1 km) işaretlenir: 8 km'den küçüklerin 1,3 yarıçaplık
dairesi, büyüklerin 0,6-1,15 yarıçaplık duvar halkası ölçüme girmez. Bu alan çekirdeğin yarısını aşarsa pencere "krater etkili"
sayılır; ne aday olur ne de karşılaştırma dağılımına girer. Yön düzeni > 0,5 olan pencere "yardang olabilir" diye işaretlenir.

**Dil.** Bir Mars penceresi Ihlara ve Soğanlı'nın düşük olanına ulaşırsa "güçlü", düşük beklenen alanların en yükseğini aşarsa "orta",
aşmazsa "zayıf" benzerlik denir. Rastgele yerlere göre konum yüzdelikle verilir. Çok pencere denendiği için, en iyi adayın yüzdeliği
"aday sayısı kadar rastgele deneme yapılsaydı ne beklenirdi" sorusuyla birlikte yazılır.

---

# Sürüm 2 (23 Aralık 2026, yine hiçbir Mars alanı puanlanmadan)

**Neden değişti.** Sürüm 1 sınavda alanları doğru sıraladı ama Soğanlı %72'de kaldı (koşul %80) ve rastgele yerlerden en benzer
çıkanların çoğu platoya oyulmuş vadi değil tepelik araziydi. Eski sonuçlar ve kod `arsiv/v1` içindedir.

**Ne değişti** (yalnız ilk sınavda kullanılmış alanlara bakılarak geliştirildi):

1. *Yön cezası* yalnız hem paralel hem dallanmayan araziye verilir: yardang belirtisi = yön düzeni x (1 - km başına kavşak), 0 ile 1
   arasında kırpılır. Soğanlı'nın faya uyan ama dallanan vadileri ceza almaz. Ölçeği en az 0,15'tir.
2. *Düzlük konumu* eklendi: eğimi < 5 derece ve çevresindeki 1 km'de en az 30 m yükselti farkı olan pikseller, o çevrenin üst
   %40'ında mı (plato, +1), alt %30'unda mı (vadi tabanı ya da ova, -1). Denenip bırakılanlar: kapama / açma hacim oranı ve yerel
   hipsometri (Göreme'yi rastgele yerlerden ayırmadı).
3. *Pencere* 12 km'den 8,4 km'ye indi, başvuru Göreme Milli Parkı'nın özüne alındı (38,640 K, 34,845 D; ek pencereler 1,5 km kaydırılmış).
   12 km'lik kare vadileri çevredeki ova ve tepelerle karıştırıyor, Göreme'nin plato özelliğini gizliyordu. Bu üçüncü değişiklik
   baştan öngörülmemişti; düzlük konumu ölçütünün neden işe yaramadığı araştırılırken bulundu.

**Ağırlıklar.** Ortanca eğim 0,08; dik kesim eğimi 0,08; yerel yükselti farkı 0,14; vadi derinliği 0,14; vadi aralığı 0,08; vadi
yoğunluğu 0,08; düz plato oranı 0,10; düzlük konumu 0,15; yardang belirtisi 0,15. Dönüşümler ve puan formülü aynıdır. Ölçek, ilk 100
rastgele kara penceresinden gelir.

**Yeni sınav.** Alanların yalnız kabartmasına bakıldı, hiçbiri ölçülmedi. Üç koşulun üçü de aranır:

1. Damsa vadisi, Koramaz vadisi ve Owens Boğazı'nın en düşüğü; Harran Ovası, Aladağlar, Hasandağı yamacı ve Borkou yardanglarının en
   yükseğinden yüksek (hem merkez pencereyle hem beş pencerenin ortancasıyla).
2. Bu üçü, 100 yeni rastgele kara penceresinin en az %80'inden daha benzer (iki biçimde de).
3. Seçicilik: 100 yeni pencere puan görülmeden gözle etiketlendi (`cikti/etiketler.json`; 3 belirgin, 9 kısmen platoya oyulmuş vadi,
   88 değil). Rastgele seçilen bir "evet" penceresinin puanı bir "hayır" penceresinden en az %70 olasılıkla yüksek olmalı (AUC >= 0,70).

Çat vadisi ara örnektir, beklenti yoktur. Etiketleri, puanın tasarımında da yardımcı olarak kullanılan yapay zekâ modeli (Claude) verdi; bağımsız bir göz değildir.

**Mars kuralları ve dil** sürüm 1'deki gibidir; "yardang olabilir" işareti artık yardang belirtisi > 0,3 olan pencereye konur. "Güçlü"
için eşik Ihlara, Soğanlı, Damsa, Koramaz ve Owens ortancalarının en düşüğü; "orta" için düşük beklenen sekiz alanın en yükseğidir.
Yüzdelik yalnız Mars'ın rastgele pencerelerine göre verilir.
