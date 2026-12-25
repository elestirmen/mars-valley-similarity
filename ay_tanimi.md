# Ay pilotu: kurallar (24 Aralık 2026)

Bu dosya hiçbir Ay puanı hesaplanmadan yazıldı. O ana kadar yalnız veri kaynaklarına, iki yükseklik verisinin ayrıntı düzeyine ve Hadley Oluğu'nda
iki verinin birbirine uyumuna bakılmıştı. Puanın tanımı değişmedi: beş Kapadokya vadisi, aynı on ölçü, ağırlıklar, ölçekler ve eşikler
(`puan_tanimi.md`, `tarama_tanimi.md`; güçlü 73,1, orta 57,3).

**Soru.** İki soru var. Ay'da vadi biçimi Kapadokya'ya en çok benzeyen yerler hangileri? Daha önemlisi, suyun hiç akmadığı bir yerde bu puan ne
sıklıkla yüksek çıkıyor? Ay'ın kıvrımlı olukları lavın açtığı kanallar sayılıyor. Puan onlarda Mars'ın haritalanmış vadilerindeki kadar sık
yükseliyorsa, Mars'taki yüksek puan da suya işaret etmez.

**Veri.** Ana veri SLDEM2015 (LOLA lazer yükseklik ölçümü ile Kaguya kamerasının birleşimi, 59 m, 60 G ile 60 K arası). Denetim verisi USGS'in Kaguya
stereo modelleri (2. sürüm). İkisi de büyük ölçüde aynı kameraya dayanır, ama ayrı yazılımlarla üretildi; bu yüzden denetim tam bağımsız sayılmaz.
İki verinin ayrıntı düzeyi 18 yerde LROC NAC stereo modelleriyle ölçüldü: SLDEM 200 m dalga boyuna kadar genliği koruyor ama 300 m'nin altı
çoğunlukla gürültü; Kaguya modelleri 310 m'de genliği yarıya indiriyor. İkisi de Mars verisi MESA kadar bulanıklaştırılır.

**Kareler.** 8,4 km, Mars'takiyle aynı. Üç küme, hepsi 58 G ile 58 K arası:
(a) *Oluk:* Losarcos ve Dombard'ın (2026) 1 km'den geniş kıvrımlı oluk haritası (Hurwitz ve ark. 2013 numaralarıyla); her oluk boyunca 8,4 km'de bir kare.
(b) *Adlı:* IAU listesindeki bütün Rima ve Vallis adları. Verilen merkez vadinin tam üstünde olmayabildiği için kare, merkezden kuzey-güney ve
doğu-batı yönünde en çok 4,2 km kaydırılıp ortalama vadi derinliğinin en büyük olduğu yere oturtulur (4,2 km adımlı dokuz konum).
(c) *Rastgele:* alan bakımından düzgün 300 nokta, tohum 20261225.

**Uygunluk.** Mars'taki gibi: boşluk en çok %10, 1 km ve üstü kraterlerin (Robbins 2018) örttüğü pay en çok %50.

**Sınama.** Oluk ve rastgele kareler arasında AUC en az 0,75 olmalı. Olmazsa "puan Ay'da vadiyi vadisizden ayıramıyor" yazılır ve sıralama
yalnız bilgi olarak verilir.

**Yaygınlık.** Her kümede güçlü ve orta eşiğini geçen pay, %95 güven aralığıyla yazılır. Kıyas, Mars pilotunun aynı yöntemle ölçülmüş kareleridir (36 m):
sınav kümesinin vadili kareleri (91) ile rastgele kareleri (150 rastgele ve 165 rastgele vadisiz). Yan yana oluk kareleri bağımsız olmadığı için
oluk payının güven aralığı oluklar yeniden örneklenerek bulunur. Yorum şimdiden sabittir:
- Oluk karelerinin güçlü payı Mars vadili payının yarısı ya da fazlasıysa: "puan, suyun açtığı vadiyi lavın açtığından ayıramıyor".
- Yarısından azsa ve güven aralıkları örtüşmüyorsa: "puan Ay'ın oluklarında belirgin biçimde daha seyrek yükseliyor".
- Başka bir sonuç çıkarsa "belirsiz" denir.

**Sıralama.** Üç kümenin uygun kareleri birlikte sıralanır. Birbirine 20 km'den uzak ilk 30 kare 1,5 km kaydırılmış dört pencereyle daha ölçülür; son sıra beş
pencerenin ortancasına göredir ve ilk 20 verilir. "Güçlü benzer" için ortancanın 73,1'i geçmesi gerekir.

**Denetim.** İlk 20 yer, pencereyi tek başına en az %97 dolduran en çok iki Kaguya modeliyle yeniden puanlanır. Kör göz sınaması Mars'taki yönerge ve
görüntü düzeniyle yapılır: ilk 20 Ay yeri, 10 rastgele oluk karesi, 10 rastgele kare, Mars sıralamasının ilk 10'u ve aynı beş Dünya yeri (tohum 51). Puanlayan,
adları ve amacı bilmeyen iki ayrı Claude oturumudur, dizilişleri farklıdır. İkisi aynı model olduğu için iki bağımsız göz sayılmaz. Görüntüler dışarı gönderilmez.
Güvenilirlik koşulu Mars'takiyle aynıdır (benzer Dünya yerleri benzemezlerden yüksek puan almalı).
