<div align="center">

<img src="docs/images/banner.svg" alt="Bulut E-Ticaret Mikroservis Mimarisi" width="100%">

![Microsoft Azure](https://img.shields.io/badge/Microsoft%20Azure-0078D4?style=for-the-badge)
![Container Apps](https://img.shields.io/badge/Container%20Apps-7C3AED?style=for-the-badge)
![Python](https://img.shields.io/badge/Python%203.12-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)

![Cosmos DB](https://img.shields.io/badge/Cosmos%20DB-14B8A6?style=flat-square)
![Service Bus](https://img.shields.io/badge/Service%20Bus-F59E0B?style=flat-square)
![API Management](https://img.shields.io/badge/API%20Management-8B5CF6?style=flat-square)
![Container Registry](https://img.shields.io/badge/Container%20Registry-3B82F6?style=flat-square)
![Kesintisiz güncelleme](https://img.shields.io/badge/Kesintisiz%20g%C3%BCncelleme-1140%2F1140-22C55E?style=flat-square)
![Kayıp sipariş](https://img.shields.io/badge/Kay%C4%B1p%20sipari%C5%9F-0-EC4899?style=flat-square)

**Bulut Bilişim · Proje 6 · Yönetilen konteyner servisinde mikroservis e-ticaret uygulaması**

Nisa Naz Korkmaz · 231118006 · Samsun Üniversitesi

[🚀 Canlı API](https://apim-231118006-austriaeast.azure-api.net/product/products) · [🎬 Demo videosu](https://www.youtube.com/watch?v=hlau7IMvWFE) · [Sunum dosyası](docs/sunum.pdf) · [🏗️ Mimari](#mimari) · [🧪 Testler](#testler)

</div>

---

## ✨ Bir bakışta

Bu proje, küçük bir e-ticaret uygulamasını **üç bağımsız mikroservise** bölüp Microsoft Azure'un yönetilen bulut servisleri üzerinde çalıştırıyor. Kullanıcı tek bir kapıdan (API Gateway) giriyor; ürünler listeleniyor, sepet dolduruluyor, sipariş bir **mesaj kuyruğu** üzerinden ödeme servisine iletiliyor ve tüm veriler **yönetilen bir veritabanında** kalıcı olarak saklanıyor.

<p align="center"><img src="docs/images/sonuclar.svg" alt="Test sonuçları özeti" width="88%"></p>

**İçindekiler:** [1. Amaç](#amac) · [2. Mimari](#mimari) · [3. Bulut servisleri](#bulut-servisleri) · [4. Servisler ve API](#servisler) · [5. Kurulum](#kurulum) · [6. Testler](#testler) · [7. Maliyet](#maliyet) · [8. Güvenlik](#guvenlik) · [9. Sorunlar](#sorunlar) · [10. Sınırlamalar](#sinirlamalar) · [11. Yapay zekâ beyanı](#yapay-zeka)

<a id="amac"></a>

## 🎯 1. Amaç ve kapsam

Amaç, bir uygulamayı tek parça (monolit) olarak değil, her biri kendi işinden sorumlu küçük servisler olarak tasarlamak ve bu servisleri bulutun **yönetilen** hizmetleriyle çalıştırmak. Böylece bir servis güncellenirken veya çökerken diğerleri çalışmaya devam eder, veri kaybolmaz ve her servis kendi yüküne göre ölçeklenebilir.

| Servis | Sorumluluğu | Verisi |
|---|---|---|
| 🛍️ **product-service** | Ürün kataloğunu listeler | Kod içinde sabit katalog |
| 🛒 **cart-service** | Sepete ekleme, çıkarma, sepeti onaylama | Cosmos DB `carts` |
| 💳 **payment-service** | Onaylanan siparişlerin ödemesini işler (simülasyon) | Cosmos DB `payments` |

### Ödevde istenenler ve karşılandıkları yer

| İstenen | Durum | Nerede | İstenen | Durum | Nerede |
|---|:---:|---|---|:---:|---|
| Ürün, sepet ve ödeme servisleri ayrı konteynerlerde | ✅ | [Bölüm 2](#mimari), [Bölüm 4](#servisler) | Yönetilen veritabanı | ✅ | Azure Cosmos DB |
| İmajlar bulut konteyner kayıt deposunda | ✅ | Azure Container Registry | Bulut mesaj kuyruğu | ✅ | Azure Service Bus |
| Yönetilen API Gateway | ✅ | Azure API Management | Bulut servislerini gösteren mimari diyagram | ✅ | [Bölüm 2](#mimari) |
| Herkese açık URL'den çalışan uygulama | ✅ | [Canlı API](https://apim-231118006-austriaeast.azure-api.net/product/products) | Tek servis güncellenirken diğerlerinin kesintisiz çalışması | ✅ | [Bölüm 6.3](#test-kesintisiz) · **1140 istek, 0 hata** |

<a id="mimari"></a>

## 🏗️ 2. Mimari

### 2.1 Genel görünüm

```mermaid
flowchart LR
    U(["👩‍💻 Kullanıcı / İstemci"]) -->|HTTPS| APIM["🚪 API Management<br/>Consumption · Austria East"]

    subgraph ENV["📦 Container Apps Environment · ecommerce-env · Switzerland North"]
        direction TB
        P["🛍️ product-service"]
        C["🛒 cart-service"]
        PAY["💳 payment-service"]
    end

    APIM -->|"/product/*"| P
    APIM -->|"/cart/*"| C
    APIM -->|"/payment/*"| PAY

    C -->|"checkout:<br/>sipariş mesajı"| SB[("📨 Service Bus<br/>orders kuyruğu")]
    SB -->|"arka plan<br/>dinleyicisi"| PAY

    C <-->|carts| DB[("🗄️ Cosmos DB<br/>ecommerce · Poland Central")]
    PAY <-->|payments| DB

    DEV(["🧑‍🔧 Geliştirici<br/>docker build / push"]) --> ACR["🏷️ Container Registry<br/>Basic"]
    ACR -.->|imaj çekme| ENV
    ENV -.->|loglar| LA["📊 Log Analytics"]

    classDef user fill:#fdf2f8,stroke:#ec4899,color:#831843
    classDef gw fill:#ede9fe,stroke:#8b5cf6,color:#3b0764
    classDef svc fill:#dbeafe,stroke:#3b82f6,color:#1e3a8a
    classDef queue fill:#fef3c7,stroke:#f59e0b,color:#78350f
    classDef data fill:#ccfbf1,stroke:#14b8a6,color:#134e4a
    classDef ops fill:#f1f5f9,stroke:#64748b,color:#1e293b
    class U,DEV user
    class APIM gw
    class P,C,PAY svc
    class SB queue
    class DB data
    class ACR,LA ops
    style ENV fill:#f0f9ff,stroke:#7dd3fc,color:#0c4a6e
```

### 2.2 Bir siparişin yolculuğu

```mermaid
%%{init: {"sequence": {"mirrorActors": false}}}%%
sequenceDiagram
    autonumber
    actor K as 👩‍💻 Kullanıcı
    participant G as 🚪 API Gateway
    participant C as 🛒 cart-service
    participant DB as 🗄️ Cosmos DB
    participant Q as 📨 Service Bus
    participant P as 💳 payment-service

    rect rgb(252, 231, 243)
    K->>G: POST /cart/cart/{kullanici}/items
    G->>C: isteği iletir
    C->>DB: sepeti kaydeder (carts)
    end

    rect rgb(254, 243, 199)
    K->>G: POST /cart/cart/{kullanici}/checkout
    G->>C: isteği iletir
    C->>Q: sipariş mesajını kuyruğa bırakır
    C->>DB: sepeti boşaltır
    C-->>K: "Sipariş alındı" (payment beklenmez)
    end

    rect rgb(220, 252, 231)
    Q->>P: mesaj dinleyiciye ulaşır
    P->>DB: ödeme kaydını yazar (payments)
    P->>Q: mesajı tamamlandı olarak siler
    end
```

### 2.3 Tasarım kararları

| Karar | Neden? |
|---|---|
| 🗂️ **Ayrı veri sahipliği** | cart-service yalnızca `carts`, payment-service yalnızca `payments` container'ına yazar; aralarında kuyruk üzerinden haberleşirler. |
| 📨 **Asenkron haberleşme** | cart-service siparişi kuyruğa bırakıp hemen cevap verir; payment-service kapalı olsa bile sipariş kaybolmaz ([6.1](#test-kuyruk)). |
| 🧊 **Durumsuz konteynerler** | Veri Cosmos DB'de durur; konteyner yeniden başlasa da kaybolmaz ([6.2](#test-kalicilik)). |
| 🚪 **Tek giriş noktası** | İstemciler yalnızca gateway adresini bilir; arkadaki servisler değişse de etkilenmez. |
| 🏷️ **Sürüm ve sağlık bilgisi** | Her servis `/` adresinde sürümünü ve depolama türünü, `/health` adresinde ayakta olduğunu bildirir. Yanlış sürümün yayına alındığı bir hatayı bulmamızı sağladı ([Bölüm 9](#sorunlar)). |

<a id="bulut-servisleri"></a>

## ☁️ 3. Bulut servisleri ve seçim gerekçeleri

| Azure servisi | Kaynak adı | Neden seçildi? |
|---|---|---|
| 📦 **Container Apps** (Consumption) | `ecommerce-env` + 3 uygulama | Küme yönetmeden otomatik ölçekleme ve sürüm yönetimi. Her servis 0,25 vCPU, 0,5 GB; soğuk başlatmaya karşı `min-replicas 1`. |
| 🏷️ **Container Registry** (Basic) | `acrecommerce231118006` | İmajlar herkese kapalı depoda, ayrı sürüm etiketleriyle durur; gerekirse eski sürüme dönülür. |
| 🚪 **API Management** (Consumption) | `apim-231118006-austriaeast` | Sabit ücret yok, aylık ilk 1 milyon çağrı ücretsiz. `/*` joker işlemi yolu ilgili servise iletir. |
| 🗄️ **Cosmos DB** (ücretsiz katman) | `cosmos-231118006-polandcentral` | 1000 RU/s ve 25 GB kalıcı ücretsiz. Bölümlendirme anahtarı `/user_id`. |
| 📨 **Service Bus** (Basic) | `sb-ecommerce-231118006` / `orders` | En ekonomik kuyruk; mesajlar 14 gün saklanır. |
| 📊 **Log Analytics** | otomatik oluşturuldu | Servis logları; aylık 5 GB ücretsiz. |

Tüm kaynaklar tek bir kaynak grubunda (`rg-ecommerce-demo`) duruyor; proje bitince tek komutla silinebiliyor.

<table>
<tr>
<td width="33%" align="center"><img src="docs/images/kaynaklar.png" alt="Kaynak grubu" width="95%"><br/><sub>📸 Kaynak grubu</sub></td>
<td width="33%" align="center"><img src="docs/images/containerapps.png" alt="Container Apps" width="95%"><br/><sub>📸 Container Apps</sub></td>
<td width="33%" align="center"><img src="docs/images/servicebus-yetkiler.png" alt="Service Bus ilkeleri" width="95%"><br/><sub>📸 Kısıtlı Service Bus anahtarları</sub></td>
</tr>
</table>

<details>
<summary><b>📸 ACR ve API Management ekran görüntüleri</b></summary>
<table>
<tr>
<td width="50%"><img src="docs/images/acr.png" alt="ACR etiketleri" width="95%"></td>
<td width="50%"><img src="docs/images/apim.png" alt="APIM API'leri" width="95%"></td>
</tr>
</table>
</details>

### 🌍 Bölge kararları

Azure for Students aboneliğindeki **"Allowed resource deployment regions"** politikası yalnızca beş bölgeye izin veriyor: `switzerlandnorth`, `austriaeast`, `polandcentral`, `belgiumcentral`, `denmarkeast`. Container Apps, ACR ve Service Bus İsviçre Kuzey'de; Cosmos DB yoğunluk nedeniyle Polonya Orta'da; API Management ise Consumption katmanı nedeniyle Avusturya Doğu'da kuruldu. Bölgeler arası ek gecikme birkaç milisaniye ve demo ölçeğinde ihmal edilebilir.

<a id="servisler"></a>

## 🔌 4. Servisler ve API uç noktaları

Tüm servisler **Python 3.12 + FastAPI** ile yazıldı ve aynı Dockerfile yapısını kullanıyor: `python:3.12-slim` taban imajı, root olmayan kullanıcı, port 8000. Gateway üzerinden adresler: `https://apim-231118006-austriaeast.azure-api.net` + aşağıdaki yol.

| Servis | Uç noktalar |
|---|---|
| 🛍️ product `/product` | `GET /products` · `GET /products/{id}` |
| 🛒 cart `/cart` | `GET /cart/{kullanici}` · `POST /cart/{kullanici}/items` · `DELETE /cart/{kullanici}/items/{id}` · `POST /cart/{kullanici}/checkout` |
| 💳 payment `/payment` | `GET /payments` · `GET /payments/{kullanici}` · `POST /payments` |
| Hepsi | `GET /health` |

Sepete ekleme isteği: `{"product_id": 1, "quantity": 2}`. Her servisin etkileşimli belgesi kendi adresinde `/docs` altında.

- 🛒 **cart-service**, checkout çağrılınca sepeti okur, siparişi JSON olarak `orders` kuyruğuna bırakır ve sepeti boşaltır. Her kullanıcının sepeti Cosmos DB'de tek belgedir (`id = user_id`). Cosmos tanımlı değilse belleğe düşer.
- 💳 **payment-service**, açılırken ayrı iş parçacığında kuyruk dinleyicisi başlatır. Mesaj ancak **başarılı işlendikten sonra** silinir, hata olursa tekrar denenir:

```python
for msg in receiver:
    try:
        order = json.loads(str(msg))
        process_order(order)               # ödemeyi Cosmos DB'ye yaz
        receiver.complete_message(msg)     # başarılıysa kuyruktan sil
    except Exception as e:
        receiver.abandon_message(msg)      # başarısızsa tekrar denensin
```

<a id="kurulum"></a>

## 🛠️ 5. Kurulum

Adımlar Windows PowerShell'de **Azure CLI** ve **Docker Desktop** ile uygulandı.

<details>
<summary><b>1️⃣ Ön koşullar, kaynak grubu ve imajlar</b></summary>

```powershell
az login
az extension add --name containerapp --upgrade
foreach ($ns in "Microsoft.ContainerRegistry","Microsoft.App","Microsoft.OperationalInsights","Microsoft.DocumentDB","Microsoft.ServiceBus","Microsoft.ApiManagement") {
  az provider register --namespace $ns --wait
}
az group create --name rg-ecommerce-demo --location westeurope
az acr create --resource-group rg-ecommerce-demo --name acrecommerce231118006 --sku Basic --location switzerlandnorth
az acr update -n acrecommerce231118006 --admin-enabled true
az acr login --name acrecommerce231118006

$etiketler = [ordered]@{ "product-service" = "v2"; "cart-service" = "v4"; "payment-service" = "v4" }
foreach ($s in $etiketler.Keys) {
  $img = "acrecommerce231118006.azurecr.io/${s}:$($etiketler[$s])"
  docker build -t $img .\$s
  docker push $img
}
```
</details>

<details>
<summary><b>2️⃣ Mesaj kuyruğu, veritabanı ve servisler</b></summary>

```powershell
az servicebus namespace create -g rg-ecommerce-demo -n sb-ecommerce-231118006 --location switzerlandnorth --sku Basic
az servicebus queue create -g rg-ecommerce-demo --namespace-name sb-ecommerce-231118006 -n orders
az servicebus namespace authorization-rule create -g rg-ecommerce-demo --namespace-name sb-ecommerce-231118006 -n cart-send --rights Send
az servicebus namespace authorization-rule create -g rg-ecommerce-demo --namespace-name sb-ecommerce-231118006 -n payment-listen --rights Listen

az cosmosdb create -n cosmos-231118006-polandcentral -g rg-ecommerce-demo --locations regionName=polandcentral failoverPriority=0 isZoneRedundant=False --enable-free-tier true --default-consistency-level Session
az cosmosdb sql database create --account-name cosmos-231118006-polandcentral -g rg-ecommerce-demo -n ecommerce --throughput 400
az cosmosdb sql container create --account-name cosmos-231118006-polandcentral -g rg-ecommerce-demo --database-name ecommerce -n payments --partition-key-path "/user_id"
az cosmosdb sql container create --account-name cosmos-231118006-polandcentral -g rg-ecommerce-demo --database-name ecommerce -n carts --partition-key-path "/user_id"

az containerapp env create -n ecommerce-env -g rg-ecommerce-demo --location switzerlandnorth
$acrpass    = (az acr credential show -n acrecommerce231118006 --query "passwords[0].value" -o tsv).Trim()
$cartsb     = az servicebus namespace authorization-rule keys list -g rg-ecommerce-demo --namespace-name sb-ecommerce-231118006 -n cart-send --query primaryConnectionString -o tsv
$paysb      = az servicebus namespace authorization-rule keys list -g rg-ecommerce-demo --namespace-name sb-ecommerce-231118006 -n payment-listen --query primaryConnectionString -o tsv
$cosmosconn = az cosmosdb keys list --type connection-strings -n cosmos-231118006-polandcentral -g rg-ecommerce-demo --query "connectionStrings[0].connectionString" -o tsv

az containerapp create -n product-service -g rg-ecommerce-demo --environment ecommerce-env `
  --image acrecommerce231118006.azurecr.io/product-service:v2 --target-port 8000 --ingress external `
  --registry-server acrecommerce231118006.azurecr.io --registry-username acrecommerce231118006 --registry-password $acrpass --min-replicas 1

$sbAnahtarlari = @{ "cart-service" = $cartsb; "payment-service" = $paysb }
foreach ($s in $sbAnahtarlari.Keys) {
  az containerapp create -n $s -g rg-ecommerce-demo --environment ecommerce-env `
    --image acrecommerce231118006.azurecr.io/${s}:v4 --target-port 8000 --ingress external `
    --registry-server acrecommerce231118006.azurecr.io --registry-username acrecommerce231118006 --registry-password $acrpass `
    --min-replicas 1 --secrets "sbconn=$($sbAnahtarlari[$s])" "cosmosconn=$cosmosconn" `
    --env-vars "SERVICEBUS_CONNECTION=secretref:sbconn" "COSMOS_CONNECTION=secretref:cosmosconn" "PYTHONUNBUFFERED=1"
}
```
</details>

<details>
<summary><b>3️⃣ API Management, doğrulama ve temizlik</b></summary>

```powershell
az apim create -n apim-231118006-austriaeast -g rg-ecommerce-demo --location austriaeast `
  --publisher-name "Nisa Naz Korkmaz" --publisher-email 231118006@samsun.edu.tr --sku-name Consumption

$apim = "apim-231118006-austriaeast"; $base = "proudplant-a39be68f.switzerlandnorth.azurecontainerapps.io"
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

# Doğrulama ve temizlik
$gw = "https://apim-231118006-austriaeast.azure-api.net"
Invoke-RestMethod "$gw/product/products"
Invoke-RestMethod -Method Post -Uri "$gw/cart/cart/deneme/items" -ContentType "application/json" -Body '{"product_id": 1, "quantity": 1}'
Invoke-RestMethod -Method Post -Uri "$gw/cart/cart/deneme/checkout"
Start-Sleep -Seconds 10; Invoke-RestMethod "$gw/payment/payments/deneme"
# az group delete --name rg-ecommerce-demo --yes
```
</details>

<a id="testler"></a>

## 🧪 6. Testler ve sonuçlar

<a id="test-kuyruk"></a>

### 6.1 📨 Ödeme servisi kapalıyken sipariş kaybolmuyor
payment-service durduruldu, üç kullanıcı (`demo1`, `demo2`, `demo3`) sipariş verdi ve servis yeniden başlatıldı.

| Adım | Gözlem |
|---|---|
| 🔴 payment kapalıyken 3 checkout | Üçü de *"Sipariş alındı ve ödeme kuyruğuna gönderildi"* cevabı aldı |
| 📬 Kuyruktaki mesaj sayısı | **3**: siparişler kuyrukta bekliyor |
| 🟢 payment yeniden başlatıldı | Üç ödeme de **aynı saniyede** işlendi (`"source": "queue"`) |
| 📭 Kuyruktaki mesaj sayısı | **0**: bekleyen veya kaybolan sipariş yok |

<a id="test-kalicilik"></a>

### 6.2 🗄️ Servisler yeniden başlatıldığında veri kaybolmuyor
`kalici1` kullanıcısının sepetine ürün eklendi, `kalici2` sipariş verdi; ardından cart-service ve payment-service **durdurulup yeniden başlatıldı**.

| Veri | Yeniden başlatma öncesi | Yeniden başlatma sonrası |
|---|---|---|
| 🛒 `kalici1` sepeti | ürün 3 · 2 adet | ürün 3 · 2 adet ✅ |
| 💳 `kalici2` ödemesi | `3c694b21-...` · 100 TL | `3c694b21-...` · 100 TL ✅ |

<table>
<tr>
<td width="33%" align="center"><img src="docs/images/servicebus.png" alt="orders kuyruğu" width="95%"><br/><sub>📸 6.1: 0 bekleyen mesaj</sub></td>
<td width="33%" align="center"><img src="docs/images/kalicilik-testi.png" alt="Yeniden başlatma sonrası" width="95%"><br/><sub>📸 6.2: veriler yerinde</sub></td>
<td width="33%" align="center"><img src="docs/images/cosmos.png" alt="Cosmos DB kayıtları" width="95%"><br/><sub>📸 6.2: Cosmos DB kaydı</sub></td>
</tr>
</table>

<a id="test-kesintisiz"></a>

### 6.3 🔄 Tek servis güncellenirken diğerleri kesintisiz çalışıyor
[`scripts/kesintisiz-test.ps1`](scripts/kesintisiz-test.ps1) 240 saniye boyunca üç servise sürekli istek attı. Test sürerken product-service **v1'den v2'ye** güncellendi.

```text
13:49:20  product-service artik v1 cevap veriyor (4 urun)
13:49:53  product-service artik v2 cevap veriyor (5 urun)
===== SONUC =====
product  toplam:  380  basarili:  380  hatali:   0
cart     toplam:  380  basarili:  380  hatali:   0
payment  toplam:  380  basarili:  380  hatali:   0
```

**Sonuç:** **1140 istekte 0 hata**. Yeni sürüm ~15 saniyede yayına girdi; Container Apps yeni kopya hazır olunca trafiği aktardı ve `min-replicas 1` kesintiyi önledi.

<p align="center"><img src="docs/images/kesintisiz-test.png" alt="Kesintisiz güncelleme testi" width="46%"><br><sub>Video çekimi sırasında tekrarlanan test (90 sn): v1 → v2 geçişi, 420 istek, 0 hata</sub></p>

<a id="maliyet"></a>

## 💰 7. Maliyet analizi

Rakamlar **10 Aralık 2026** itibarıyladır (Azure maliyet verisini 8-24 saat gecikmeyle işler).

| Servis | Ücretsiz kısım | 10 Aralık | Servis | Ücretsiz kısım | 10 Aralık |
|---|---|---:|---|---|---:|
| 🏷️ Container Registry | Yok (günlük sabit) | $0,09 | 📦 Container Apps | 180k vCPU-sn, 2M istek | henüz yansımadı |
| 📨 Service Bus (Basic) | Yok | < $0,01 | 🗄️ Cosmos DB | 1000 RU/s, 25 GB | henüz yansımadı |
| 📊 Log Analytics | Aylık 5 GB | $0,00 | 🚪 API Management | Aylık 1M çağrı | henüz yansımadı |

**Toplam:** **$0,09 / $100 kredi**. Aylık 20 USD bütçe uyarısı tanımlandı; demo dışı `min-replicas 0` ile maliyet neredeyse sıfıra iner.

<table>
<tr>
<td width="33%" align="center"><img src="docs/images/maliyet.png" alt="Maliyet analizi" width="95%"><br/><sub>📸 Toplam $0,09</sub></td>
<td width="33%" align="center"><img src="docs/images/ogrenci-kredisi.png" alt="Öğrenci kredisi" width="95%"><br/><sub>🎓 100 USD kredi</sub></td>
<td width="33%" align="center"><img src="docs/images/butce.png" alt="Aylık bütçe" width="95%"><br/><sub>🔔 20 USD bütçe uyarısı</sub></td>
</tr>
</table>

<a id="guvenlik"></a>

## 🔐 8. Güvenlik

| Önlem | Ayrıntı |
|---|---|
| 🙈 **Kodda şifre yok** | Service Bus ve Cosmos DB bağlantı bilgileri Container Apps **secret** olarak saklanıyor, `secretref:` ile veriliyor. |
| 🔑 **En az yetki ilkesi** | cart-service yalnızca **gönderir** (`cart-send`), payment-service yalnızca **okur** (`payment-listen`). Tam yetkili anahtar kullanılmıyor. |
| 🔄 **Kesintisiz anahtar yenileme** | Açığa çıkan ACR parolası ve Service Bus anahtarı yenilendi; yeni anahtar devreye alınıp test geçince eskiler iptal edildi. |
| 👤 **Root olmayan konteyner** | Uygulamalar `appuser` adında yetkisiz bir kullanıcıyla çalışıyor. |
| 🔒 **HTTPS & MFA** | Tüm trafik HTTPS ve özel ACR üzerinden; okul hesabında MFA zorunlu. |

<a id="sorunlar"></a>

## 🧩 9. Karşılaşılan sorunlar ve çözümleri

| Sorun ve nedeni | Çözüm |
|---|---|
| ☁️ `RequestDisallowedByAzure`: abonelik politikası 5 bölgeye izin veriyor | `az policy assignment list` ile izinli bölgeler bulundu |
| ☁️ `AADSTS50076`: okul kiracısı MFA zorunlu | `az login --use-device-code --tenant ...` ile oturum |
| ☁️ `NotRegistered`: kaynak sağlayıcıları kayıtlı değildi | `az provider register --wait` |
| ☁️ Cosmos DB (kapasite) ve APIM (katman yok) ilk bölgede açılamadı | Polonya Orta ve Avusturya Doğu'da kuruldu |
| 📦 `az acr build` reddedildi: ACR Tasks kapalı | Yerelde `docker build` + `docker push` |
| 📦 Managed identity / `revision restart` Express'te desteklenmiyor | ACR parolası secret; durdur/başlat için REST API |
| 📦 Başarısız güncellemelerden sonra "imaj bulunamadı" | Uygulama silinip aynı adla oluşturuldu |
| 🐛 v2 etiketiyle yanlışlıkla **eski kod** paketlenmişti | `/` adresindeki sürüm bilgisiyle tespit edildi, yeniden dağıtıldı |
| 🐛 Yeniden başlatınca veriler kayboluyordu (bellek) | Cosmos DB entegrasyonu ([6.2](#test-kalicilik)) |

<a id="sinirlamalar"></a>

## 🌱 10. Sınırlamalar ve geliştirme önerileri

| Sınırlama | Öneri |
|---|---|
| 🚪 Gateway atlanarak servislere doğrudan ulaşılabilir | Servisleri iç ağa (internal ingress) almak |
| 🔓 API'ler anahtarsız açık | API Management abonelik anahtarı ve rate limit politikası |
| 🔑 Bağlantılar anahtar tabanlı | Key Vault veya managed identity |
| 🛍️ Katalog sabit, ödeme tutarı 100 TL varsayılıyor | Kataloğu Cosmos DB'ye taşımak, fiyatı product-service'ten almak |
| 🌍 Kaynaklar üç bölgede · Otomatik CI/CD yok | Tek bölgede toplamak · GitHub Actions hattı |

<a id="yapay-zeka"></a>

## 🤖 11. Yapay zekâ kullanım beyanı

Bu projede **Claude (Anthropic)** yapay zekâ asistanı kullanılmıştır: proje yol haritası ve mimari planlama, FastAPI servis/Dockerfile/test betiği ilk taslakları, Azure CLI komutlarının hazırlanması, kurulum hatalarının teşhisi ve bu README'nin taslağı/diyagramları.
