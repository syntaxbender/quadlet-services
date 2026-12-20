# Geçici olarak devre dışı bırakılan servisler

Rollout yalnızca deponun kökündeki `quadlet-containers/` ve `nginx/` dizinlerini
okur. Buradaki dosyalar aynı dizin yapısıyla saklanır.

| Servis hesabı | Nginx ve sertifika dosyalarının adı |
| --- | --- |
| `emrahome` | `emrahomefashion.com` |
| `otocafe` | `otocafe-milan.syntaxbender.com` |
| `ccrstack` | Bu repoda site tanımı yok |

Bir servisi yeniden dağıtmak için hesap dizinini ve varsa ilgili HTTPS ile
sertifika dosyalarını aynı commit içinde kökteki eski yollarına taşı.
Önce sunucuda servis hesabının, Rollout kaydının ve DNS kayıtlarının hazır
olduğunu kontrol et.

Rollout'a kayıtlı bir hesapta daha önce dağıtılan birimler, tanımları
arşivlendiğinde sonraki dağıtımda durdurulur. Sunucudaki kalıcı veriler
bu arşive taşınmaz.

## Milaskoltuk sertifikası

Milaskoltuk yayında kalır. Yalnızca eski HTTP-01 sertifika tanımı arşivdedir.
Nginx, ana alan adı ve alt alan adları için sunucudaki
`/etc/letsencrypt/live/milaskoltukyikama.com-wildcard/` dizinini kullanır.
İlk dağıtımdan önce bu sertifikayı DNS-01 ile al. Otomatik yenileme için
Certbot'un DNS doğrulamasını ayrıca yapılandır.
