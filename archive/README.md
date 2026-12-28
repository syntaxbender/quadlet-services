# Geçici olarak devre dışı bırakılan servisler

Rollout yalnızca deponun kökündeki `quadlet-containers/` ve `nginx/` dizinlerini
okur. Buradaki dosyalar aynı dizin yapısıyla saklanır.

| Servis hesabı | Nginx ve sertifika dosyalarının adı |
| --- | --- |
| `emrahome` | `emrahomefashion.com` |
| `otocafe` | `otocafe-milan.syntaxbender.com` |
| `ccrstack` | Bu repoda site tanımı yok |
| `emailwiz` | `nginx/stream/emailwiz.conf` ve `quadlet-containers/emailwiz/.config/containers/systemd/emailwiz.container` |

Emailwiz henüz dağıtılmadı. İki dosya da Emailwiz reposundaki
`./emailwiz.sh --mode quadlet --user emailwiz --render-dir ./emailwiz-preview`
komutunun varsayılan çıktısıdır. TCP 25, 465, 587 ve 993 için Nginx Stream
ve aynı portlara karşılık gelen loopback bağlantıları birlikte yönetilir.
Yeni dağıtımdan önce GHCR imajı erişilebilir olmalı. Emailwiz'in `quadlet-rollout`
modu `/etc/emailwiz/` altında yerel ayarları ve TLS dosyalarını hazırlar.
Bu dizini veya anahtarlarını repoya ekleme.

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

## CCR ve Otocafe için Valhalla

Bu iki arşivdeki Quadlet tanımları, `%t/quadlet-secrets/<servis>.env` yolunu kullanır.
Kullanıcının systemd yöneticisi `%t` yerine `/run/user/<UID>` koyar. Bunları
etkinleştirmeden önce [Rollout'ta Valhalla'yı](https://github.com/syntaxbender/quadlet-rollout#valhalla)
yapılandır ve ilgili hesabın ilk şifreli gönderimini doğrula.

| Hesap | Gereken ENV dosyaları |
| --- | --- |
| `ccrstack` | `ccr-router.env`, `ccr-webui.env`, `ccr-speech.env`, `ccr-machines.env` |
| `otocafe` | `otocafe.env` |

`ccr-machines-api` yalnızca `ccr-machines.env` dosyasının varlığını kontrol eder.
Özel GHCR imajının okuma yetkisi ayrıca `%h/.config/containers/ccr-ghcr.json` ile
sağlanır. Bu dosyaları Git'e ekleme. Yeniden başlatmada
`quadlet-secrets-restore.service` yereldeki son başarılı şifreli sürümü açar.
