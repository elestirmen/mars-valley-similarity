# Genişletilmiş stereo denetimi: kurallar (25 Aralık 2026)

Bu dosya, örnekteki karelerin hiçbirinin stereo puanı görülmeden yazıldı. Puanın tanımı değişmedi: beş Kapadokya vadisi, aynı on ölçü,
ağırlıklar, ölçekler ve eşikler (`puan_tanimi.md`, `tarama_tanimi.md`; eşik 36 m'de 73,1, 72 m'lik kaba taramada 72,2).

**Soru.** Taramada kullanılan MESA yükseklikleri, tek görüntüden bir sinir ağının kestirimidir. Aynı yerlerin iki görüntüden üretilmiş stereo
modelleri de Kapadokya'ya benziyor mu? Yani bu veriyle bulunan benzerliğin ne kadarı gerçek yüzeyde de var?

**Önceden görülenler.** Yöntem, stereo puanına daha önce bakılmış 11 yerde (13 pencere) geliştirildi. Bu sırada ilk denetimde bir hata bulundu:
modelin örtmediği pencere kenarları düz bir değerle doldurulmuş, bu da yapay uçurumlar oluşturmuştu. İlk 100 listesindeki 10 yerin üçü bu yüzden
eşiğin altında kalmıştı; düzeltilmiş yöntemle 10 yerin 10'u da eşiği geçiyor. Bu yerler örneğe alınmadı, ayrı bir grup olarak yazılacak.

**Stereo modeller.** USGS Astrogeology'nin CTX stereo modelleri (katalogda 44.628 model). Ölçülebilen 1.488.935 karenin 145.054'ünün, eşiği geçen
28.010 karenin 2.893'ünün en az %90'ı böyle bir modelin altında. MESA'nın kendisi de 2.817 CTX stereo modeliyle eğitildi,
359'u sınamaya ayrıldı; yani CTX stereo tam bağımsız bir ölçü değildir. Eğitim listesi yayımlanmadı, ama MESA'nın açık kod deposundaki bir tabloda
bu modellerin 5.987 görüntüsünün adı geçiyor. Yayımlanan 359 sınama çiftinin %80'i bu tabloda olduğundan tablonun yaklaşık %80 tam olduğu
varsayılır. Üstündeki modellerden herhangi birinde bu görüntülerden biri kullanılmış kareler örneğe alınmaz.
HiRISE modelleri eğitimde kullanılmadı, ama 1.107 modelin yalnız biri eşiği geçen bir karenin en az %90'ını örtüyor. Asıl soru onlarla sınanamaz.

**Örnek.** Çerçeve, taramada ölçülebilen karelerdir; şu koşullarla: 8,4 km'lik kare bir modelin ayak izinde tam kalır, çevresindeki 18 km'lik
pencerenin en az %90'ı örtülür, model dosyası hâlâ depodadır, kare yayımlanan sıralamadaki yerlerden (ilk 100 ve haritasız 20 yer) ve pilotta
denetlenen yerden en az 20 km uzaktır. Kareler kaba tarama puanına göre altı katmana ayrılır:

| kaba puan | Mars'ta kare | koşullara uyan | örnek |
|---|---|---|---|
| 85 ve üstü | 1.181 | 48 | en çok 60 (47 bulunabildi) |
| 80–85 | 5.204 | 175 | 100 |
| 72,2–80 | 21.625 | 871 | 170 |
| 60–72,2 | 81.438 | 3.624 | 80 |
| 45–60 | 225.703 | 10.213 | 60 |
| 45'in altı | 1.153.784 | 39.701 | 40 |

Seçim rastgeledir (tohum 35), en üst katmandan başlar. Bir model en çok bir karede kullanılır ve örnekteki kareler birbirinden en az 30 km uzaktır.
Birden çok model varsa pencereyi en çok örten alınır. Her katmanda dörtte bir yedek vardır; sıradaki yedek yalnız şu nedenlerle girer: dosya
okunamıyor, modelde karenin %95'inden ya da pencerenin %80'inden azı dolu, 36 m'lik MESA'da boşluk ya da krater taramadaki sınırı aşıyor.
Çıkan kareler nedenleriyle yazılır. Stereo puanına ya da MESA ile uyuşmazlığa bakılarak hiçbir kare çıkarılmaz.

**İki modelli kareler.** Stereo modeller de hatasız değildir. Kaba eşiği geçen ve üstünde ortak görüntüsü olmayan iki model bulunan 80 kare (pencerenin
en az %80'i örtülü, %70'i dolu) ayrıca ölçülür. İki stereo modelin birbirine uyumu, MESA'dan beklenebilecek en iyi uyumu gösterir. Bu grup örnekle
çakışabilir ve ayrı çözümlenir.

**Ölçüm.** Her karede iki yüzey aynı kodla ve aynı maskeyle ölçülür. Modelin boş hücreleri MESA yüzeyi ile iki yüzeyin yumuşatılmış farkı
toplanarak doldurulur; doldurulan hücreler iki ölçümde de sayılmaz. İki sürüm vardır:
- *A (asıl).* Stereo yüzey MESA kadar yumuşatılır: genlik çarpanı 1 / (1 + (290 m / L)^1,75), L dalga boyu. Eğri yukarıdaki 11 yerde ölçüldü.
  Böylece puan farkı MESA'nın bulanıklığını değil, sinir ağının hatasını gösterir.
- *B.* Stereo yüzey, Kapadokya modellerine uygulanan eğriyle (530 m; 0,95) yumuşatılır. İlk denetim böyle yapılmıştı. Bu eğri HiRISE modellerine
  göre bulunmuştu ve zaten daha yumuşak olan CTX stereo modellerine fazla gelebilir. Bunu ayırt etmek için MESA yüzeyi de aynı düzeye kadar
  yumuşatılıp puanlanır.

**Verilecek sonuçlar.**
1. Asıl sayı: 36 m'lik MESA puanı 73,1'i geçen karelerin stereoda da (A) geçme payı, %95 güven aralığıyla. Katman payları Mars'taki kare
   sayılarıyla ağırlıklandırılır; aralık her katmanın payı Jeffreys dağılımından çekilerek bulunur.
2. Yanında: kaba taramada geçen karelerin stereoda ve 36 m'lik MESA'da geçme payları, B sürümü, katman katman paylar, stereoda geçip MESA'da geçmeyenler.
3. Puan farkı ve eşiği geçen karelerde iki puanın sıra bağıntısı (Spearman).
4. On ölçünün her biri için: ortanca sapma ve dağılım (puanda kullanılan ölçek biriminde), sıra bağıntısı, yalnız o ölçü stereodan alınınca puanın ne
   kadar oynadığı ve iki modelli karelere göre dağılımın ne kadarının MESA'dan geldiği.
5. İlk 100 listesi için: MESA puanı 85 ve üstü olan örnek karelerin stereoda geçme payı ve puan farkı (listedeki yerlerin hepsi haritalanmış vadi
   ağlarında olduğundan bu karelerin haritalı olanları ayrıca da yazılır); yanında listeden modeli bulunan 10 yer.
6. Duyarlılık: hiç yumuşatılmamış stereo, Ihlara'sız dört vadi, en gürültülü çeyreğin çıkarılması, haritalanmış vadi ağı olan ve olmayan kareler.

**Yorum (şimdiden sabit).**
- Asıl payın güven aralığının alt ucu %75 ya da üstündeyse "bulunan benzerliğin büyük çoğunluğu gerçek yüzeyde de var"; %50 ile %75 arasındaysa
  "çoğu gerçek yüzeyde de var, ama tek bir yere stereo denetimi olmadan güvenilmez"; %50'nin altındaysa "bu veriyle bulunan benzerlik tek tek
  yerler için güvenilir değil" denir.
- B'deki kayıp, aynı yumuşatmanın MESA'da yol açtığı kayıptan 10 puandan fazla büyükse aradaki fark sinir ağına, değilse yumuşatmaya yazılır.
- Sıra bağıntısı 0,8 ve üstü güçlü, 0,6–0,8 orta, altı zayıftır. İki stereo modelin kendi arasındaki bağıntı yanında verilir.
- Bir ölçü, ortanca sapması 0,25 ölçekten büyükse "kaymış" sayılır; sıra bağıntısı 0,7'nin altındaysa ve dağılımının yarıdan çoğu MESA'dan
  geliyorsa "sinir ağında güvenilmez" sayılır.
- İlk 100: 85 ve üstü grubunun geçme payında alt uç %75 ya da üstündeyse "liste bir bütün olarak geçerli" denir. Puan farkının çeyrekler arası
  genişliği listenin tek pencere puan aralığından (88,3–93,8; 5,5 puan) büyükse "listenin içindeki sıraya anlam yüklenmez" denir.

**Sınırlar.** Eğitim görüntülerinin bir bölümü bilinmiyor, bu yüzden örnekte az sayıda eğitim yeri kalmış olabilir. Stereo modeller Mars'ın rastgele bir
örneği değil; ilgi çeken yerlerde daha sıktır. CTX stereo da 500 m'nin altındaki ayrıntıda gürültülüdür. İki kaynak aynı kameraya dayandığı için
ortak hataları bu denetimde görünmez.

**Dondurma.** Bu dosyanın, örneğin, kodun ve ölçüm dosyalarının SHA-256 özetleri indirmeden önce `cikti/dondurma_stereo.json` içine yazılır. Sonradan bir şey
değişirse raporda belirtilir.
