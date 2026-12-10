# Azure Container Apps Üzerinde Mikroservis E-Ticaret Uygulaması

**Bulut Bilişim Dersi · Proje 6:** Yönetilen konteyner servisinde mikroservis e-ticaret uygulaması
**Öğrenci:** Nisa Naz Korkmaz (231118006)
**Bulut sağlayıcı:** Microsoft Azure (Azure for Students aboneliği)

> **Canlı giriş noktası (API Gateway):** `https://apim-231118006-austriaeast.azure-api.net`
> Örnek: [`/product/products`](https://apim-231118006-austriaeast.azure-api.net/product/products)
> **Demo videosu:** _TODO: video linki_

---

## İçindekiler

1. [Amaç ve kapsam](#1-amaç-ve-kapsam)
2. [Mimari](#2-mimari)
3. [Kullanılan bulut servisleri ve seçim gerekçeleri](#3-kullanılan-bulut-servisleri-ve-seçim-gerekçeleri)
4. [Servisler ve API uç noktaları](#4-servisler-ve-api-uç-noktaları)
5. [Kurulum](#5-kurulum)
6. [Testler ve sonuçlar](#6-testler-ve-sonuçlar)
7. [Maliyet analizi](#7-maliyet-analizi)
8. [Güvenlik](#8-güvenlik)
9. [Karşılaşılan sorunlar ve çözümleri](#9-karşılaşılan-sorunlar-ve-çözümleri)
10. [Sınırlamalar ve geliştirme önerileri](#10-sınırlamalar-ve-geliştirme-önerileri)
11. [Ekran görüntüleri](#11-ekran-görüntüleri)
12. [Yapay zekâ kullanım beyanı](#12-yapay-zekâ-kullanım-beyanı)

---

## 1. Amaç ve kapsam

Projenin amacı, basit bir e-ticaret uygulamasını tek parça (monolit) olarak değil, birbirinden bağımsız çalışan **mikroservisler** olarak tasarlayıp Azure'un yönetilen bulut servisleri üzerinde çalıştırmaktır. Uygulama üç servisten oluşur:

| Servis | Sorumluluğu |
|---|---|
| **product-service** | Ürün kataloğunu listeler |
| **cart-service** | Kullanıcı sepetini yönetir (ekleme, çıkarma, onaylama) |
| **payment-service** | Onaylanan siparişlerin ödemesini işler (simülasyon) |

Proje ödevinde istenen çıktılar ve karşılandıkları yer:

| İstenen çıktı | Karşılandığı yer |
|---|---|
| Ayrı konteynerlerde çalışan ürün, sepet, ödeme servisleri | Bölüm 2, 4 |
| İmajların bulut konteyner kayıt deposunda tutulması | Azure Container Registry, Bölüm 3 |
| API Gateway, yönetilen veritabanı ve mesaj kuyruğu üzerinden haberleşme | API Management, Cosmos DB, Service Bus, Bölüm 2–3 |
| Herkese açık URL'den çalışan uygulama | Yukarıdaki gateway adresi |
| Mimari diyagram | Bölüm 2 |
| Tek servis güncellenirken diğerlerinin kesintisiz çalıştığının demosu | Bölüm 6.3 (1140 istek, 0 hata) |

---

## 2. Mimari

### 2.1 Genel görünüm

```mermaid
flowchart LR
    U["Kullanıcı / İstemci"] -->|HTTPS| APIM["API Management<br/>(Consumption)<br/>Austria East"]

    subgraph ENV["Container Apps Environment: ecommerce-env (Switzerland North)"]
        P["product-service"]
        C["cart-service"]
        PAY["payment-service"]
    end

    APIM -->|"/product/*"| P
    APIM -->|"/cart/*"| C
    APIM -->|"/payment/*"| PAY

    C -->|"checkout: sipariş mesajı"| SB[("Service Bus<br/>orders kuyruğu")]
    SB -->|"arka plan dinleyicisi"| PAY

    C <-->|"carts"| DB[("Cosmos DB<br/>ecommerce veritabanı<br/>Poland Central")]
    PAY <-->|"payments"| DB

    DEV["Geliştirici<br/>docker build / push"] --> ACR["Azure Container Registry<br/>(Basic)"]
    ACR -.->|"imaj çekme"| ENV
    ENV -.->|"loglar"| LA["Log Analytics"]
```

### 2.2 Sipariş akışı

```mermaid
sequenceDiagram
    actor K as Kullanıcı
    participant G as API Gateway
    participant C as cart-service
    participant DB as Cosmos DB
    participant Q as Service Bus (orders)
    participant P as payment-service

    K->>G: POST /cart/cart/{kullanici}/items
    G->>C: isteği iletir
    C->>DB: sepeti kaydeder (carts)
    K->>G: POST /cart/cart/{kullanici}/checkout
    G->>C: isteği iletir
    C->>Q: sipariş mesajı bırakır
    C->>DB: sepeti boşaltır
    C-->>K: "Sipariş alındı" (payment beklenmez)
    Q->>P: mesaj dinleyiciye ulaşır
    P->>DB: ödeme kaydı yazar (payments)
    P->>Q: mesajı tamamlandı olarak siler
```

### 2.3 Tasarım kararları

- **Her servis kendi verisinin sahibidir.** cart-service yalnızca `carts`, payment-service yalnızca `payments` container'ına yazar. Servisler birbirinin verisine doğrudan erişmez; birlikte çalışmaları gerektiğinde mesaj kuyruğunu kullanırlar.
- **Asenkron haberleşme.** Sepet onaylandığında cart-service, payment-service'i doğrudan çağırmaz; siparişi kuyruğa bırakıp kullanıcıya hemen cevap verir. Böylece payment-service geçici olarak kapalı olsa bile sipariş kaybolmaz (Bölüm 6.1).
- **Durumsuz (stateless) konteynerler.** Uygulama verisi konteynerin belleğinde değil Cosmos DB'de tutulur. Konteyner yeniden başlatıldığında ya da yeni sürüm yayına alındığında veri kaybı olmaz (Bölüm 6.2).
- **Tek giriş noktası.** İstemciler üç ayrı adres yerine yalnızca API Management adresini bilir. Servis adresleri değişse bile istemci etkilenmez.
- **Sürüm bilgisi.** Her servis `/` adresinde sürümünü ve kullandığı depolamayı (`cosmos` / `memory`) döndürür. Bu bilgi, geliştirme sırasında yanlış sürümün yayına alındığı bir hatayı tespit etmeyi sağladı (Bölüm 9).

---

## 3. Kullanılan bulut servisleri ve seçim gerekçeleri

| Bileşen | Azure servisi | Kaynak adı | Bölge | Katman |
|---|---|---|---|---|
| Konteyner çalıştırma | Azure Container Apps | `ecommerce-env` + 3 uygulama | Switzerland North | Consumption |
| İmaj deposu | Azure Container Registry | `acrecommerce231118006` | Switzerland North | Basic |
| API Gateway | Azure API Management | `apim-231118006-austriaeast` | Austria East | Consumption |
| Veritabanı | Azure Cosmos DB (NoSQL) | `cosmos-231118006-polandcentral` | Poland Central | Ücretsiz katman |
| Mesaj kuyruğu | Azure Service Bus | `sb-ecommerce-231118006` / `orders` | Switzerland North | Basic |
| Loglama | Log Analytics | otomatik oluşturuldu | Switzerland North | Kullandıkça öde |

Tüm kaynaklar tek bir kaynak grubunda (`rg-ecommerce-demo`) toplanmıştır; proje sonunda tek komutla silinebilir.

**Neden bu servisler?**

- **Container Apps:** Kubernetes'in sunduğu ölçekleme ve sürüm yönetimini, küme yönetme yükü olmadan sağlar. Servis başına 0,25 vCPU ve 0,5 GB bellek, en az 1 kopya (`min-replicas 1`) ile çalıştırıldı. En az bir kopya tutulması, demolarda soğuk başlatma gecikmesini önler.
- **Container Registry:** İmajlar Container Apps ile aynı bölgede, özel bir depoda tutulur. Docker Hub'ın aksine imajlar herkese açık değildir.
- **API Management (Consumption):** Saatlik sabit ücreti yoktur, çağrı başına ücretlendirilir ve aylık ilk 1 milyon çağrı ücretsizdir. Developer ve üzeri katmanlar saatlik ücretli olduğu için öğrenci kredisini hızla tüketirdi.
- **Cosmos DB:** Yönetilen, şema gerektirmeyen bir belge veritabanıdır. Ücretsiz katman 1000 RU/s ve 25 GB'ı kalıcı olarak ücretsiz sunar. Veritabanı 400 RU/s paylaşımlı kapasite ile oluşturuldu, iki container bu kapasiteyi paylaşır. Bölümlendirme anahtarı (partition key) `/user_id`'dir; bir kullanıcının verisi aynı bölümde durur.
- **Service Bus (Basic):** Sade bir kuyruk yeterli olduğu için en ucuz katman seçildi. Mesajlar varsayılan olarak 14 gün saklanır.

**Bölge kararları.** Azure for Students aboneliğine atanmış "Allowed resource deployment regions" politikası yalnızca beş bölgeye izin veriyor: `switzerlandnorth`, `austriaeast`, `polandcentral`, `belgiumcentral`, `denmarkeast`. Servisler İsviçre Kuzey'de kuruldu. Cosmos DB İsviçre ve Avusturya'da kapasite kısıtı nedeniyle oluşturulamadığı için Polonya Orta'da, API Management Consumption katmanı İsviçre Kuzey'de sunulmadığı için Avusturya Doğu'da kuruldu. Bu dağılım bölgeler arası birkaç milisaniyelik ek gecikme getirir; demo ölçeğinde etkisi ihmal edilebilir düzeydedir.

---

## 4. Servisler ve API uç noktaları

Tüm servisler Python 3.12 + FastAPI ile yazılmıştır ve aynı Dockerfile yapısını kullanır (küçük `python:3.12-slim` taban imajı, root olmayan kullanıcı, port 8000).

Gateway üzerinden adresler `https://apim-231118006-austriaeast.azure-api.net` + aşağıdaki yol şeklindedir.

**product-service** (`/product`)

| Yöntem | Yol | Açıklama |
|---|---|---|
| GET | `/product/products` | Tüm ürünler |
| GET | `/product/products/{id}` | Tek ürün |
| GET | `/product/health` | Sağlık kontrolü |

**cart-service** (`/cart`)

| Yöntem | Yol | Açıklama |
|---|---|---|
| GET | `/cart/cart/{kullanici}` | Sepeti görüntüle |
| POST | `/cart/cart/{kullanici}/items` | Sepete ürün ekle. Gövde: `{"product_id": 1, "quantity": 2}` |
| DELETE | `/cart/cart/{kullanici}/items/{product_id}` | Sepetten ürün çıkar |
| POST | `/cart/cart/{kullanici}/checkout` | Sepeti onayla, siparişi kuyruğa gönder |
| GET | `/cart/health` | Sağlık kontrolü |

**payment-service** (`/payment`)

| Yöntem | Yol | Açıklama |
|---|---|---|
| GET | `/payment/payments` | Tüm ödemeler |
| GET | `/payment/payments/{kullanici}` | Kullanıcının ödemeleri |
| POST | `/payment/payments` | Manuel ödeme (test amaçlı) |
| GET | `/payment/health` | Sağlık kontrolü |

Her servisin otomatik oluşturulan etkileşimli API belgesi, servisin kendi adresinde `/docs` altında bulunur.

### Depo yapısı

```
.
├── product-service/      main.py, requirements.txt, Dockerfile
├── cart-service/         main.py, requirements.txt, Dockerfile
├── payment-service/      main.py, requirements.txt, Dockerfile
├── scripts/
│   └── kesintisiz-test.ps1   Kesintisiz güncelleme testi
└── README.md
```

---

## 5. Kurulum

Aşağıdaki adımlar Windows PowerShell'de Azure CLI ve Docker Desktop ile uygulanmıştır.

### 5.1 Ön koşullar

```powershell
az login
az extension add --name containerapp --upgrade
foreach ($ns in "Microsoft.ContainerRegistry","Microsoft.App","Microsoft.OperationalInsights","Microsoft.DocumentDB","Microsoft.ServiceBus","Microsoft.ApiManagement") {
  az provider register --namespace $ns --wait
}
```

### 5.2 Kaynak grubu, imaj deposu ve imajlar

```powershell
az group create --name rg-ecommerce-demo --location westeurope
az acr create --resource-group rg-ecommerce-demo --name acrecommerce231118006 --sku Basic --location switzerlandnorth
az acr update -n acrecommerce231118006 --admin-enabled true
az acr login --name acrecommerce231118006

# Güncel sürüm etiketleri: product v2, cart ve payment v4
$etiketler = [ordered]@{ "product-service" = "v2"; "cart-service" = "v4"; "payment-service" = "v4" }
foreach ($s in $etiketler.Keys) {
  $img = "acrecommerce231118006.azurecr.io/${s}:$($etiketler[$s])"
  docker build -t $img .\$s
  docker push $img
}
```

> Not: Abonelikte ACR Tasks kapalı olduğu için `az acr build` kullanılamadı; imajlar yerelde derlenip gönderildi.

### 5.3 Mesaj kuyruğu ve veritabanı

```powershell
az servicebus namespace create -g rg-ecommerce-demo -n sb-ecommerce-231118006 --location switzerlandnorth --sku Basic
az servicebus queue create -g rg-ecommerce-demo --namespace-name sb-ecommerce-231118006 -n orders

# En az yetki: cart yalnizca gonderir, payment yalnizca okur
az servicebus namespace authorization-rule create -g rg-ecommerce-demo --namespace-name sb-ecommerce-231118006 -n cart-send --rights Send
az servicebus namespace authorization-rule create -g rg-ecommerce-demo --namespace-name sb-ecommerce-231118006 -n payment-listen --rights Listen

az cosmosdb create -n cosmos-231118006-polandcentral -g rg-ecommerce-demo --locations regionName=polandcentral failoverPriority=0 isZoneRedundant=False --enable-free-tier true --default-consistency-level Session
az cosmosdb sql database create --account-name cosmos-231118006-polandcentral -g rg-ecommerce-demo -n ecommerce --throughput 400
az cosmosdb sql container create --account-name cosmos-231118006-polandcentral -g rg-ecommerce-demo --database-name ecommerce -n payments --partition-key-path "/user_id"
az cosmosdb sql container create --account-name cosmos-231118006-polandcentral -g rg-ecommerce-demo --database-name ecommerce -n carts --partition-key-path "/user_id"
```

### 5.4 Container Apps ortamı ve servisler

```powershell
az containerapp env create -n ecommerce-env -g rg-ecommerce-demo --location switzerlandnorth

$acrpass    = (az acr credential show -n acrecommerce231118006 --query "passwords[0].value" -o tsv).Trim()
$cartsb     = az servicebus namespace authorization-rule keys list -g rg-ecommerce-demo --namespace-name sb-ecommerce-231118006 -n cart-send --query primaryConnectionString -o tsv
$paysb      = az servicebus namespace authorization-rule keys list -g rg-ecommerce-demo --namespace-name sb-ecommerce-231118006 -n payment-listen --query primaryConnectionString -o tsv
$cosmosconn = az cosmosdb keys list --type connection-strings -n cosmos-231118006-polandcentral -g rg-ecommerce-demo --query "connectionStrings[0].connectionString" -o tsv

# product-service (bağlantı bilgisi gerektirmez)
az containerapp create -n product-service -g rg-ecommerce-demo --environment ecommerce-env `
  --image acrecommerce231118006.azurecr.io/product-service:v2 --target-port 8000 --ingress external `
  --registry-server acrecommerce231118006.azurecr.io --registry-username acrecommerce231118006 --registry-password $acrpass `
  --min-replicas 1

# cart-service ve payment-service (kuyruk ve veritabanı bağlantıları secret olarak verilir;
# her servis Service Bus'a yalnızca kendi kısıtlı anahtarıyla bağlanır)
$sbAnahtarlari = @{ "cart-service" = $cartsb; "payment-service" = $paysb }
foreach ($s in $sbAnahtarlari.Keys) {
  az containerapp create -n $s -g rg-ecommerce-demo --environment ecommerce-env `
    --image acrecommerce231118006.azurecr.io/${s}:v4 --target-port 8000 --ingress external `
    --registry-server acrecommerce231118006.azurecr.io --registry-username acrecommerce231118006 --registry-password $acrpass `
    --min-replicas 1 --secrets "sbconn=$($sbAnahtarlari[$s])" "cosmosconn=$cosmosconn" `
    --env-vars "SERVICEBUS_CONNECTION=secretref:sbconn" "COSMOS_CONNECTION=secretref:cosmosconn" "PYTHONUNBUFFERED=1"
}
```

### 5.5 API Management

```powershell
az apim create -n apim-231118006-austriaeast -g rg-ecommerce-demo --location austriaeast `
  --publisher-name "Nisa Naz Korkmaz" --publisher-email 231118006@samsun.edu.tr --sku-name Consumption

$apim = "apim-231118006-austriaeast"
$base = "proudplant-a39be68f.switzerlandnorth.azurecontainerapps.io"
$servisler = [ordered]@{ "product" = "product-service"; "cart" = "cart-service"; "payment" = "payment-service" }
foreach ($yol in $servisler.Keys) {
  $app = $servisler[$yol]
  az apim api create -g rg-ecommerce-demo --service-name $apim --api-id "$yol-api" --path $yol `
    --display-name "$app API" --service-url "https://$app.$base" --protocols https --subscription-required false
  foreach ($m in "GET","POST","DELETE") {
    az apim api operation create -g rg-ecommerce-demo --service-name $apim --api-id "$yol-api" `
      --operation-id "$($m.ToLower())-all" --url-template "/*" --method $m --display-name "$m (tum yollar)"
  }
}
```

### 5.6 Hızlı doğrulama

```powershell
$gw = "https://apim-231118006-austriaeast.azure-api.net"
Invoke-RestMethod "$gw/product/products"
Invoke-RestMethod -Method Post -Uri "$gw/cart/cart/deneme/items" -ContentType "application/json" -Body '{"product_id": 1, "quantity": 1}'
Invoke-RestMethod -Method Post -Uri "$gw/cart/cart/deneme/checkout"
Start-Sleep -Seconds 10
Invoke-RestMethod "$gw/payment/payments/deneme"
```

### 5.7 Temizlik

```powershell
az group delete --name rg-ecommerce-demo --yes
```

---

## 6. Testler ve sonuçlar

### 6.1 Ödeme servisi kapalıyken sipariş kaybolmuyor (mesaj kuyruğu)

**Senaryo:** payment-service portaldan durduruldu. Bu sırada üç kullanıcı (demo1, demo2, demo3) sipariş verdi. Ardından payment-service yeniden başlatıldı.

| Adım | Gözlem |
|---|---|
| payment kapalıyken 3 checkout | Üçü de "Sipariş alındı ve ödeme kuyruğuna gönderildi" cevabı aldı |
| Kuyruktaki mesaj sayısı | **3** (siparişler kuyrukta bekliyor) |
| payment yeniden başlatıldıktan sonra | Üç ödeme de aynı saniyede işlendi, `"source": "queue"` |
| Kuyruktaki mesaj sayısı | **0** |

**Sonuç:** Servislerden biri çalışmıyorken bile kullanıcı siparişini verebildi ve hiçbir sipariş kaybolmadı. Kuyruk, servisler arasında bir tampon görevi gördü.

### 6.2 Servisler yeniden başlatıldığında veri kaybolmuyor (Cosmos DB)

**Senaryo:** Bir kullanıcının sepetine ürün eklendi (checkout yapılmadan), başka bir kullanıcı sipariş verdi. Ardından cart-service ve payment-service tamamen durdurulup yeniden başlatıldı.

| Veri | Yeniden başlatma öncesi | Yeniden başlatma sonrası |
|---|---|---|
| kalici1 sepeti | ürün 3, 2 adet | ürün 3, 2 adet |
| kalici2 ödemesi | `3c694b21-...`, 100 TL | `3c694b21-...`, 100 TL |

**Karşılaştırma:** Cosmos DB eklenmeden önce, veriler konteynerin belleğinde tutuluyordu ve payment-service yeniden başlatıldığında önceki ödeme kaydı kaybolmuştu. Cosmos DB entegrasyonundan sonra aynı işlem hiçbir veri kaybına yol açmadı.

### 6.3 Tek servis güncellenirken diğerleri kesintisiz çalışıyor

**Senaryo:** `scripts/kesintisiz-test.ps1` betiği 240 saniye boyunca gateway üzerinden üç servise sürekli istek attı. Test sürerken product-service v1'den v2'ye güncellendi (v2'de kataloğa yeni bir ürün eklendi).

```powershell
# Pencere 1
powershell -ExecutionPolicy Bypass -File .\scripts\kesintisiz-test.ps1
# Pencere 2
az containerapp update -n product-service -g rg-ecommerce-demo --image acrecommerce231118006.azurecr.io/product-service:v2
```

**Çıktı:**

```
13:49:20  product-service artik v1 cevap veriyor (4 urun)
13:49:53  product-service artik v2 cevap veriyor (5 urun)

===== SONUC =====
product  toplam:  380  basarili:  380  hatali:   0
cart     toplam:  380  basarili:  380  hatali:   0
payment  toplam:  380  basarili:  380  hatali:   0
```

| Ölçüt | Değer |
|---|---|
| Toplam istek | 1140 |
| Başarısız istek | **0** |
| Güncelleme komutundan yeni sürümün yayına girmesine kadar geçen süre | ~15 saniye |
| cart ve payment'ın etkilenmesi | Yok |

**Neden kesinti olmadı?** Container Apps yeni sürümü önce ayrı bir kopya olarak başlatır; yeni kopya hazır olana kadar trafik eski sürümde kalır, ardından trafik yeni sürüme aktarılır ve eski kopya kapatılır. `min-replicas 1` ayarı servisin hiçbir anda sıfır kopyaya düşmemesini sağlar. Mikroservis yapısı sayesinde güncelleme yalnızca product-service'i etkiler.

---

## 7. Maliyet analizi

> **TODO:** Azure portalında Maliyet Yönetimi → Maliyet analizi ekranından kaynak bazında gerçek harcamayı aşağıdaki tabloya işleyin ve ekran görüntüsünü ekleyin.

| Servis | Ücretlendirme modeli | Ücretsiz kısım | Proje boyunca harcama |
|---|---|---|---|
| Container Apps | vCPU-saniye ve bellek GB-saniye | Aylık 180.000 vCPU-sn, 360.000 GB-sn, 2 milyon istek | _TODO_ |
| Container Registry (Basic) | Günlük sabit ücret | Yok | _TODO_ |
| API Management (Consumption) | Çağrı başına | Aylık 1 milyon çağrı | _TODO_ |
| Cosmos DB | Ücretsiz katman | 1000 RU/s, 25 GB | _TODO_ |
| Service Bus (Basic) | İşlem başına | Yok (çok düşük birim fiyat) | _TODO_ |
| Log Analytics | Alınan GB başına | Aylık 5 GB | _TODO_ |
| **Toplam** | | | _TODO_ / 100 USD kredi |

**Maliyeti düşük tutmak için alınan önlemler:**
- Abonelikte aylık 20 USD bütçe ve %50 / %80 / %100 eşiklerinde e-posta uyarısı tanımlandı.
- Saatlik ücretli katmanlar (API Management Developer, Cosmos DB sağlanmış yüksek kapasite) yerine kullanım bazlı ve ücretsiz katmanlar seçildi.
- Konteynerler en küçük boyutta (0,25 vCPU, 0,5 GB) çalıştırıldı.
- Tüm kaynaklar tek kaynak grubunda tutuldu; proje bitince `az group delete` ile silinecek.

**Not:** `min-replicas 1` ayarı her servisin sürekli bir kopyasının çalışmasına neden olur. Bu, soğuk başlatmayı önler ancak ücretsiz kotanın daha hızlı tükenmesine yol açabilir. Demo dönemi dışında `min-replicas 0` yapılarak maliyet daha da azaltılabilir.

---

## 8. Güvenlik

- **Kodda şifre yok.** Service Bus ve Cosmos DB bağlantı bilgileri koda yazılmadı; Container Apps **secret** olarak saklanıp ortam değişkenleriyle (`secretref:`) servislere verildi. `.gitignore` ile yerel ortam dosyaları depoya alınmadı.
- **Root olmayan konteyner.** Dockerfile'larda `appuser` adında yetkisiz bir kullanıcı oluşturulup uygulama bu kullanıcıyla çalıştırıldı.
- **Yalnızca HTTPS.** Container Apps ve API Management yalnızca HTTPS üzerinden erişime açıktır (`allowInsecure: false`, `--protocols https`).
- **Özel imaj deposu.** İmajlar herkese açık değildir; ACR'den yalnızca kimlik bilgisiyle çekilebilir.
- **Hesap güvenliği.** Okul hesabında çok faktörlü kimlik doğrulama (MFA) zorunludur; Azure CLI işlemleri MFA ile doğrulanmış oturumla yapıldı.
- **En az yetki ilkesi.** Her servis Service Bus'a yalnızca ihtiyaç duyduğu yetkiyle bağlanır: cart-service'in anahtarı (`cart-send`) sadece mesaj **gönderebilir**, payment-service'in anahtarı (`payment-listen`) sadece mesaj **okuyabilir**. Tam yetkili ana anahtar (`RootManageSharedAccessKey`) hiçbir serviste kullanılmaz. Bir servisin anahtarı ele geçirilse bile saldırgan kuyruğu yönetemez veya silemez.
- **Anahtar yenileme (rotation).** Geliştirme sırasında ACR parolası ve Service Bus ana anahtarı açığa çıktığı için tümü yenilendi. Yenileme kesintisiz yapıldı: önce kullanılmayan ikinci parola yenilenip servislere verildi, servisler yeni sürümle yeniden başlatıldı, uçtan uca test başarıyla geçtikten sonra eski parola ve anahtarlar geçersiz kılındı. Eski anahtarlar iptal edildikten sonra yapılan ikinci test de başarılı oldu; sistemin eski anahtarlara hiçbir bağımlılığı kalmadı.
- **Bütçe uyarısı.** Beklenmeyen harcamalara karşı bütçe alarmı kuruldu.

Bilinen eksikler Bölüm 10'da listelenmiştir.

---

## 9. Karşılaşılan sorunlar ve çözümleri

| Sorun | Neden | Çözüm |
|---|---|---|
| Hiçbir bölgede kaynak oluşturulamadı (`RequestDisallowedByAzure`) | Abonelik politikası yalnızca 5 bölgeye izin veriyor | `az policy assignment list` ile izinli bölgeler bulundu, kaynaklar bu bölgelerde kuruldu |
| CLI ile kaynak oluşturma MFA hatası verdi (`AADSTS50076`) | Okul kiracısı MFA zorunlu tutuyor | `az login --use-device-code --tenant ...` ile MFA'lı oturum açıldı |
| `NotRegistered` hataları | Yeni abonelikte kaynak sağlayıcıları kayıtlı değildi | `az provider register --wait` ile kaydedildi |
| `az acr build` reddedildi | Abonelikte ACR Tasks kapalı | İmajlar yerelde `docker build` ile derlenip `docker push` ile gönderildi |
| Container Apps ACR'ye managed identity ile bağlanamadı | Express ortamı bu yöntemi desteklemiyor | ACR yönetici kullanıcısı ve secret olarak saklanan parola kullanıldı |
| Cosmos DB oluşturulamadı (`ServiceUnavailable`) | İsviçre ve Avusturya'da kapasite kısıtı | Hesap Polonya Orta'da oluşturuldu |
| API Management Consumption oluşturulamadı | Katman İsviçre Kuzey'de sunulmuyor | Gateway Avusturya Doğu'da oluşturuldu |
| Kuyruk entegrasyonundan sonra ödemeler görünmüyordu | Yeni kod dosyaları yerine eski `main.py` paketlenip yayına alınmıştı | Servislerin `/` adresindeki sürüm bilgisiyle tespit edildi; doğru dosyalar yerleştirilip yeniden dağıtıldı |
| Servis yeniden başlayınca sepet ve ödemeler kayboluyordu | Veriler konteyner belleğinde tutuluyordu | Cosmos DB entegrasyonu yapıldı (Bölüm 6.2) |
| Başarısız güncellemelerden sonra uygulama "imaj bulunamadı" hatasında takıldı | Uygulama bozuk bir sürüm durumunda kalmıştı | Uygulama silinip aynı adla yeniden oluşturuldu; adres değişmedi |
| `revision restart` çalışmadı | Express ortamı desteklemiyor | Uygulama durdurup başlatma (stop/start) kullanıldı |
| ACR parolası ve Service Bus anahtarı geliştirme sırasında açığa çıktı | Hata ayıklama çıktılarında görünmeleri | Tümü kesintisiz şekilde yenilendi; servislere kısıtlı yetkili ayrı anahtarlar verildi (Bölüm 8) |
| Secret değişikliği çalışan servise yansımadı | Container Apps secret'ları konteyner başlarken okur | Ortam değişkeni güncellenerek yeni sürüm başlatıldı; servis kesintiye uğramadı |

---

## 10. Sınırlamalar ve geliştirme önerileri

- **Servisler gateway dışından da erişilebilir.** Container Apps adresleri hâlâ herkese açık; bir istemci gateway'i atlayarak servislere doğrudan ulaşabilir. Üretim ortamında servisler iç ağa (internal ingress) alınmalı veya yalnızca gateway'den gelen trafiğe izin verilmelidir.
- **Kimlik doğrulama yok.** API'ler anahtarsız açık. API Management abonelik anahtarı ve istek sınırlama (rate limit) politikası eklenebilir.
- **Bağlantı dizeleri hâlâ anahtar tabanlı.** Servisler kısıtlı yetkili anahtarlar kullanıyor, ancak en iyi uygulama anahtarsız kimlik doğrulamadır. Express ortamı managed identity'yi tam desteklemediği için bu adım atılamadı; standart bir ortamda anahtarlar Key Vault'a taşınmalı veya managed identity kullanılmalıdır. ACR erişimi için de yönetici kullanıcısı yerine managed identity tercih edilmelidir.
- **Ürün kataloğu kodda.** product-service ürünleri bellekte tutuyor; katalog da Cosmos DB'ye taşınabilir.
- **Bölgeler arası dağılım.** Gateway, servisler ve veritabanı üç farklı bölgede. Kısıtlar kalkarsa hepsi tek bölgede toplanmalıdır.
- **Otomatik dağıtım hattı yok.** GitHub Actions ile her `push`'ta imajın derlenip dağıtılması sağlanabilir.
- **Ödeme simülasyonu.** Tutar her ürün için 100 TL varsayılarak hesaplanıyor; gerçek fiyatlar product-service'ten alınabilir.

---

## 11. Ekran görüntüleri

> **TODO:** Görüntüleri `docs/images/` klasörüne ekleyip aşağıdaki satırları güncelleyin.

- Kaynak grubundaki tüm kaynaklar: `![Kaynaklar](docs/images/kaynaklar.png)`
- Container Apps uygulamaları ve çalışma durumu: `![Container Apps](docs/images/containerapps.png)`
- ACR'deki imajlar ve etiketleri: `![ACR](docs/images/acr.png)`
- Service Bus kuyruğu: `![Service Bus](docs/images/servicebus.png)`
- Cosmos DB Data Explorer'da `payments` ve `carts`: `![Cosmos DB](docs/images/cosmos.png)`
- API Management API listesi: `![API Management](docs/images/apim.png)`
- Kesintisiz güncelleme testi çıktısı: `![Test](docs/images/kesintisiz-test.png)`
- Maliyet analizi ve bütçe: `![Maliyet](docs/images/maliyet.png)`

---

## 12. Yapay zekâ kullanım beyanı

> **TODO:** Bu bölümü kendi deneyiminize göre gözden geçirip düzenleyin.

Bu projede **Claude (Anthropic)** yapay zekâ asistanı kullanılmıştır. Kullanıldığı kısımlar:

- Proje yol haritasının ve mimarinin planlanması
- Servis kodlarının (FastAPI), Dockerfile'ların ve test betiğinin ilk taslakları
- Azure CLI komutlarının hazırlanması
- Kurulum sırasında alınan hataların (bölge politikası, MFA, sağlayıcı kaydı, kapasite kısıtları) teşhis edilmesi
- Bu README raporunun taslağı ve mimari diyagramlar

Azure hesabının ve kaynaklarının oluşturulması, komutların çalıştırılması, testlerin yürütülmesi, sonuçların doğrulanması ve kodun incelenmesi öğrenci tarafından yapılmıştır. Rapordaki tüm ölçüm sonuçları projenin kendi ortamında alınmıştır.