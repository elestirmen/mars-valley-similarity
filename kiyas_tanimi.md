# Basit yöntemlerle kıyas: kurallar (25 Aralık 2026)

Bu dosya, kıyasın hiçbir sonucu görülmeden yazıldı. Önceden bilinenler: puanın kendi sonuçları (tek dilimlerde vadili / yakın vadisiz AUC 0,775;
ilk 100'de puanla yapay zekâ gözleri arasında bağıntı 0,03) ve on ölçünün tek tek ayrım gücü, ama yalnız puanın geliştirildiği çift dilimlerde
(`kod/11_gelistirme_v3.py`). Basit yöntemlerin tek dilimlerdeki ve göz puanlarındaki başarısına bakılmadı. Puanın tanımı bu kıyasla değişmez.

**Soru.** On ölçülü puan, daha basit bir yöntemin yapamadığı bir şey yapıyor mu?

**Yöntemler.** Hepsi aynı kareyi, aynı 60 m'lik yüzeyi, aynı maskeyi ve aynı beş vadiyi kullanır; karenin değeri en çok benzediği vadiye göredir.

- *Puan*: on ölçü, donmuş ağırlıklar.
- *Basit yöntemler* (asıl kıyas bunlarladır): (1) yalnız ortanca eğim; (2) yalnız yerel yükselti farkı; (3) ikisi eşit ağırlıkla; (4) geomorphon:
  her hücre on yüzey biçiminden birine ayrılır (düzlük, tepe, sırt, omuz, burun, yamaç, oyuk, etek, vadi, çukur; Jasiewicz ve Stepinski 2013),
  karede hangi biçimlerin yan yana geldiği sayılır (55 çift) ve bu dağılım vadininkiyle karşılaştırılır. Örnek araziye benzer yer aramak için
  yayımlanmış bir yöntemdir ve bizim ölçülerimizden bağımsızdır (Jasiewicz, Netzel ve Stepinski 2013, Geomorphometry 2013 bildirisi).
- *Puanın parçaları* (yalnız bilgi): on ölçü eşit ağırlıkla; vadi ağı dışındaki dokuz ölçü; yalnız vadi ağı. Geomorphon için ayrıca başka
  iki yarıçap (600 ve 3000 m), Jensen-Shannon uzaklığı ve yalnız biçim payları.
- Geomorphon ayarı o bildiriden alındı, burada denenip seçilmedi: görüş yarıçapı 1200 m, düzlük eşiği 0,8 derece, 4 komşuluk, normalleştirilmiş Wave-Hedges
  benzerliği (iki karede de boş olan çiftin oranı 1 sayılır). Farklar: onların karesi 15 km ve verisi 30 m, bizimki 8,4 km ve 60 m; vadinin dağılımı
  beş pencerenin ortalamasıdır.

**Sınamalar.**

1. *Vadi sınaması.* Puanın geliştirilmesinde kullanılmayan tek boylam dilimlerinden rastgele 2000 vadili (uzman haritasında en az 4 km) ve 2000 yakın
   vadisiz (karesinde haritalı vadi yok, 150 km içinde vadili kare var) kare; pilot yerlerine 20 km'den uzak. Sonuç AUC'dir: vadili karenin vadisizden yüksek değer alma
   olasılığı. Aralıklar 5 derecelik hücreler yeniden örneklenerek (10.000 kez) bulunur, çünkü komşu kareler birbirinden bağımsız değildir.
2. *Görünüş sınaması.* İki yapay zekâ gözünün ortalama benzerlik puanıyla sıra bağıntısı (Spearman). Asıl küme, puana göre seçilmemiş 40 rastgele karedir.
   İlk 100 yer puanın kendisiyle seçildiği için oradaki bağıntı yalnız bilgi olarak verilir. İnsan puanları toplanınca aynı hesap onlarla
   tekrarlanır ve o sonuç yapay zekâlarınkinin yerine geçer.
3. *Rastgele kareler* (bilgi): tek dilimlerden 4000 rastgele karenin en benzer %2'sinde vadili olanların payı ve yöntemlerin aynı kareleri seçip seçmediği.
4. *Dünya sınaması* (bilgi): sürüm 4 sınavındaki 6 benzer ve 14 benzemez yer, beş pencerenin ortancasıyla. Puan bu yerlerin bir bölümüne bakılarak
   geliştirildiği için bu sınama puanın lehine yanlıdır.

**Karar.** Dört basit yöntemin her biri için puanın üstünlüğü (fark) ve dört kıyasa göre düzeltilmiş aralığı (%98,75) yazılır. Aralığın üstü sıfırın altındaysa "basit yöntem
daha iyi"; aralık sıfırı içeriyorsa "ayırt edilemedi"; aralık sıfırın üstünde ama fark 0,02'den (görünüş sınamasında 0,05'ten) küçükse "puan daha iyi, ama fark önemsiz";
değilse "puan daha iyi" denir.

**Yorum (şimdiden sabit).**
- Puan vadi sınamasında dört basit yöntemin hepsinden iyiyse: "on ölçü, vadi bulmada basit yöntemlerden fazlasını yapıyor".
- Biri bile puandan iyi ya da ondan ayırt edilemiyorsa: "vadi bulmak için bu kadar ölçü gerekmiyor" denir ve o yöntem adıyla yazılır.
- Görünüş sınamasında 40 kare azdır; "ayırt edilemedi" çıkması eşitlik kanıtı sayılmaz.
- Hiçbir sonuç puanı, eşiği, sıralamayı ya da listeyi değiştirmez.

**Sınırlar.** Uzman haritası küçük ve silik vadileri kaçırmış olabilir. Vadi sınaması "vadi var mı" sorusudur; Kapadokya'ya benzerlik bundan dardır. Etiketleme
setinde basit yöntemlerin öne çıkardığı yerler yoktur; bu yüzden "basit yöntemin en iyi yerleri göze daha mı benzer" sorusu bu kıyasla yanıtlanamaz.
