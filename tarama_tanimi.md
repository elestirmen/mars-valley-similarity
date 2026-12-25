# Bütün Mars taraması: kurallar (24 Aralık 2026)

Bu dosya, 72 m'lik veriyle hiçbir puan görülmeden yazıldı. Puanın tanımı değişmedi: `puan_tanimi.md`, sürüm 3 (donmuş).

**Kareler.** 60 G ile 60 K arası (yüzeyin %87'si) 8,4 km'lik karelere bölünür. 85 enlem kuşağı, her kuşakta 84 km'lik bloklar, her blokta
10 x 10 kare. Komşu bloklar yüksek enlemde en çok %5 kadar üst üste biner, boşluk kalmaz.

**1. Kaba tarama.** Aynı ölçüm kodu MESA'nın 72 m'lik genel görünümüyle çalışır (pilot 36 m'yi kullandı). Ucuz ölçüler puanın ulaşabileceği
en yüksek değeri verir; bu değer 45'in altındaysa kalan ölçüler hesaplanmaz. Bu eleme kesindir, tahmin değildir.

**Yeterlik koşulu (tarama başlamadan, pilotun 610 yerinde).** Üçü de aranır; biri tutmazsa tarama durur ve sürüp sürmeyeceğine yazar karar verir:
(a) 72 m ve 36 m puanlarının sıra bağıntısı (Spearman) en az 0,95; (b) pilotun en yüksek puanlı 20 yerinin en az 18'i 72 m sıralamasında da
ilk 40'ta; (c) "güçlü" eşiğini (57,9) geçen pilot yerlerinin en az %90'ı 72 m'de 45 ve üstü.

**2. İnce ölçüm.** Uygun kareler (dolgu en çok %10, krater en çok %50) kaba puana göre sıralanır. Uzman haritasında (Alemanno ve ark. 2018) en az
4 km vadisi olan ilk 1500 kare ve olmayan ilk 300 kare, pilottaki gibi 36 m veriyle, kendi merkezinde yeniden puanlanır.

**3. Sıralama.** Haritada vadisi olan listeden, ince puanı en yüksek ve birbirine 40 km'den uzak ilk 100 yer alınır; her biri 1,5 km kaydırılmış
dört pencereyle daha ölçülür. Son sıra, beş pencerenin ortanca puanına göredir: milyonlarca kare içinde tek pencerenin şanslı hizalanması öne
çıkmasın. "Güçlü benzer" için bu ortanca 57,9'u geçmelidir. Haritada vadisi olmayanlar ayrı listelenir, "güçlü" sayılmaz.

**4. Denetim.** Son sıralamanın ilk 20 yeri; 10 rastgele haritalı kare, 10 rastgele haritasız kare ve 4 Dünya tüf vadisiyle karıştırılıp puanı
ve amacı bilmeyen ayrı bir göze gösterilir. İlk 10 için CTX ve HiRISE stereo modeli aranır; varsa puan onunla yeniden hesaplanır.
Benzerlik yalnız MESA'da görünüyorsa "sinir ağının ürünü olabilir" denir.

**5. Yaygınlık.** Eşiği geçen karelerin payı kaba puanla verilir. Kaba eşik, pilotun 610 yerinde 36 m eşiğiyle aynı sayıda yeri geçiren değerdir.
Pay, haritada vadisi olan ve olmayan kareler için ayrı yazılır. Kaç kare arasından seçildiği raporda belirtilir.

---

# Değişiklik 1 (24 Aralık 2026, öğlen; aday sıralaması görülmeden)

**Neden.** "Kapadokya" derken yalnız Göreme'nin değil Karlık, Damsa ve benzeri vadilerin de esas alınmasına karar verildi; ayrıca üç ek
inceleme eklendi. Bu sırada kaba tarama sürüyordu: ekvator kuşağının eşik geçme oranları ve kaba haritası görülmüştü, hiçbir
aday listesi ya da tek tek kare puanı görülmemişti.

**Kapadokya başvurusu (sürüm 4).** Başvuru beş vadidir: Göreme (38,640 K 34,845 D), Damsa (38,530 K 34,930 D), Karlık (38,560 K 35,000 D),
Soğanlı (38,345 K 34,970 D), Ihlara (38,265 K 34,295 D). Liste bilinirliğe göre, ölçülmeden seçildi; Gülşehir ve Koramaz sınav için dışarıda
bırakıldı. Bir yerin puanı, bu beş vadiden en çok benzediğine göre aldığı puandır ve o vadinin adı da yazılır. Ölçüler, ağırlıklar, ölçekler
sürüm 3'teki gibidir. Denenen öbür tanım (beş vadinin ortancası) geliştirme dilimlerinde aynı ayrımı verdi (ikisi de AUC 0,832; yalnız Göreme 0,827).

**Yeni sınav, bir kez.** Üçü de aranır; biri tutmazsa yalnız Göreme'li sürüm 3 puanına dönülür ve bu yazılır:
(a) Dünya: başvuruda olmayan benzer yerlerin (Gülşehir, Koramaz, Frig, Norchia, Owens ve ilk kez ölçülecek Pitigliano) en düşüğü, benzemez yerlerin
(eski on iki yer ve ilk kez ölçülecek Bolkar Dağları ile Namib kumulları) en yükseğinden yüksek; hem merkez hem beş pencere ortancasıyla.
(b) Mars: o ana kadar taranmış, tek boylam dilimlerindeki, pilot yerlerine 20 km'den uzak kareler arasından rastgele 1000 vadili (haritada en az
4 km) ve 1000 yakın vadisiz (kendi karesinde haritalı vadi yok, 150 km içinde vadili kare var) kare; AUC en az 0,75.
(c) Aynı 2000 karenin en yüksek puanlı 100'ünün en az 75'i vadili.

**Eşikler.** "Güçlü": puan, beş Kapadokya vadisinin birbirine benzerliği kadar olmalı. Her vadi öbür dördüne göre puanlanır (beş pencerenin
ortancası); eşik bu beş değerin en düşüğüdür. "Orta" eşiği, benzemez Dünya yerlerinin en yükseğidir. Kaba eşikler pilotun 610 yerinde aynı
sayıda yeri geçiren değerlerdir. "Güçlü" için haritada en az 4 km vadi ve kaydırılmış ortancanın eşiği geçmesi koşulu sürer.

**Eksik kareler.** Üst sınırla elenen kareler yalnız Göreme'ye göre elenmişti. Yeni başvuruyla üst sınırı 45'i geçenler yeniden ölçülür.
Seçim sayıları (1500, 300, 100) ve sıralama kuralı değişmedi.

**Ek incelemeler. Hiçbiri sıralamayı değiştirmez, ayrı yazılır.**

1. *Biçim.* İlk 20 yer ve beş Kapadokya vadisi (MESA kadar bulanık) aynı kodla ölçülür. Vadi hatlarına dik kesitlerde yarı derinlikteki
   genişliğin derinliğe oranı; iki kolu da en az 600 m olan kavşaklarda, kavşaktan 600 m yukarıya çekilen doğrular arasındaki açı. Yer değeri
   ortancadır; 5'ten az kavşak varsa açı verilmez.
2. *Kör görsel benzerlik.* Son listenin 100 yeri, 20 rastgele haritalı ve 20 rastgele haritasız kare ile 5 başka Dünya yeri karıştırılır. Adları
   ve amacı bilmeyen iki ayrı yapay zekâ gözü, her kareyi adsız beş Kapadokya kabartmasına benzerliğine göre 0-10 puanlar; sıraları farklıdır.
   İki gözün uyumu, sayısal puanla bağıntı ve iki listede de üst çeyrekte kalan yerler yazılır. Bağımsız bir hakem olmadığı için hangi yöntemin
   "daha iyi" olduğu söylenmez.
3. *Görüntü ve literatür.* İlk 10 yer için 6 m'lik CTX mozaiğine bakılır, HiRISE görüntüsü ve yer hakkında yayın aranır.

# Değişiklik 2 (24 Aralık 2026, akşamüstü; aday sıralaması görülmeden)

**Neden.** İkinci ek incelemede iki göz de aynı yapay zekâ modeli olacaktı; aynı model iki kez benzer hatayı yapabilir. Bu yüzden ikinci göz
olarak Codex'in kullanılmasına ve adsız kabartma görüntülerinin bunun için OpenAI'ye gönderilmesine karar verildi. Aşağıdaki ayrıntılar da burada
sabitlendi. Sıralama kuralı değişmedi.

**Gözler.** Birinci göz Claude (ayrı bir oturum), ikinci göz Codex (OpenAI). İkisine de aynı görüntüler ve aynı yazılı yönerge verilir. Yönergede
yer, gezegen, proje adı ve amaç yoktur; başka dosya açmamaları ve yeri tahmin etmemeleri istenir.

**Görüntüler.** 8,4 km'lik çekirdeğin gri kabartması: ışık kuzeybatıdan 45 derece, düşey abartma 2, Dünya yerleri MESA kadar bulanık. Beş Kapadokya
vadisi A-E harfleriyle ayrı bir föydedir. 145 kare onarlı föylere numarayla dizilir; iki gözün dizilişi farklıdır ve her föy ayrı değerlendirilir.

**Kareler.** Listenin 100 yeri; bütün uygun kareler arasından, bu yerlere 20 km'den uzak, rastgele 20 haritalı (en az 4 km) ve 20 haritasız kare; beş
Dünya yeri: Koramaz, Norchia, Owens (benzer), Namib, Kaçkar (benzemez).

**Puan.** Her kareye, beş başvurudan en çok benzediğine göre 0-10 (yarım puan verilebilir) ve o başvurunun harfi.

**Güvenilirlik koşulu.** Bir gözün benzer üç Dünya yerine verdiği ortalama, benzemez iki yerinkinden yüksek değilse o gözün puanları güvenilmez sayılır,
bu yazılır ve ortak liste çıkarılmaz.

**Yazılacaklar.** İki gözün 140 Mars karesindeki sıra bağıntısı (Spearman); her gözün 100 yerde sayısal puanla (kaydırılmış ortanca) bağıntısı; dört
grubun ortalamaları; 100 yer içinde iki gözde de en yüksek 25'te kalanlar (25. puana eşit olanların hepsi alınır).

# Değişiklik 3 (24 Aralık 2026, gece; aday sıralaması görülmeden)

**Neden.** Tarama haritasında çerçeve biçiminde ölçülmemiş bir kuşak görüldü. Nedeni krater kuralıydı: 8 km'den büyük kraterlerde 0,6-1,15 yarıçaplık
halka "krater duvarı" sayılıp ölçüm dışı bırakılıyor. Halka çapla orantılı büyüdüğü için 1.097 km'lik havzada 300 km genişliğe çıkıyor ve duvar olmayan
araziyi de eliyor. Çapı 200 km'yi aşan kraterlerin halkaları yüzünden 57.043 kare (haritada vadili olanların 3.372'si) hiç ölçülmemişti. O ana
kadar yaygınlık sayıları ve harita görülmüştü; hiçbir aday listesi ya da tek kare puanı görülmemişti. İnce ölçüm, sıralama yazılmadan durduruldu.

**Yeni kural.** Halkanın genişliği, 200 km çaplı kraterdekiyle sınırlanır: kenarın en çok 40 km içi ve 15 km dışı. 200 km ve altındaki kraterlerde
hiçbir şey değişmez. Yalnız bu halkalara değen bloklar yeniden ölçülür. Pilot ve sınavlar eski kuralla yapılmıştı; onlar tekrarlanmaz.

**Koşul.** Yeni açılan alanda, haritalı karelerin yakın haritasızlardan yüksek puan alma olasılığı (AUC; 22_kapadokya_sinavi.py'deki tanımla: haritalı
en az 4 km; haritasızda kendi karesinde vadi yok, 150 km içinde vadili kare var; en çok 1000 + 1000 rastgele kare) en az 0,75 olmalı. Değilse
bu alan ana sıralamaya katılmaz, ayrı listelenir. Yeni alandan gelen yerler tabloda işaretlenir; işaretliler çıkarılınca eski kuralın sıralaması kalır.
