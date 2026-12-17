<div align="center">

<img src="docs/images/banner.svg" alt="Bulut E-Ticaret Mikroservis Mimarisi" width="100%">

<br/>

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

Nisa Naz Korkmaz · 231118006

[🚀 Canlı API](https://apim-231118006-austriaeast.azure-api.net/product/products) &nbsp;·&nbsp;
[🎬 Demo videosu](https://www.youtube.com/watch?v=hlau7IMvWFE) &nbsp;·&nbsp;
[📊 Sunum (PDF)](docs/sunum.pdf) &nbsp;·&nbsp;
[🏗️ Mimari](#mimari) &nbsp;·&nbsp;
[🧪 Testler](#testler)


</div>

---

## ✨ Bir bakışta

Bu proje, küçük bir e-ticaret uygulamasını **üç bağımsız mikroservise** bölüp Microsoft Azure'un yönetilen bulut servisleri üzerinde çalıştırıyor. Kullanıcı tek bir kapıdan (API Gateway) giriyor; ürünler listeleniyor, sepet dolduruluyor, sipariş bir **mesaj kuyruğu** üzerinden ödeme servisine iletiliyor ve tüm veriler **yönetilen bir veritabanında** kalıcı olarak saklanıyor.

<p align="center">
  <img src="docs/images/sonuclar.svg" alt="Test sonuçları özeti" width="100%">
</p>

> [!TIP]
> Uygulamayı hemen denemek için tarayıcıda şu adresi açabilirsiniz:
> **https://apim-231118006-austriaeast.azure-api.net/product/products**

---

## 📑 İçindekiler

| | Bölüm | | Bölüm |
|---|---|---|---|
| 🎯 | [1. Amaç ve kapsam](#amac) | 💰 | [7. Maliyet analizi](#maliyet) |
| 🏗️ | [2. Mimari](#mimari) | 🔐 | [8. Güvenlik](#guvenlik) |
| ☁️ | [3. Bulut servisleri](#bulut-servisleri) | 🧩 | [9. Karşılaşılan sorunlar](#sorunlar) |
| 🔌 | [4. Servisler ve API'ler](#servisler) | 🌱 | [10. Sınırlamalar ve geliştirme](#sinirlamalar) |
| 🛠️ | [5. Kurulum](#kurulum) | 🗓️ | [11. Projenin hikâyesi](#hikaye) |
| 🧪 | [6. Testler ve sonuçlar](#testler) | 🤖 | [12. Yapay zekâ kullanım beyanı](#yapay-zeka) |

---

<a id="amac"></a>

## 🎯 1. Amaç ve kapsam

Amaç, bir uygulamayı tek parça (monolit) olarak değil, her biri kendi işinden sorumlu küçük servisler olarak tasarlamak ve bu servisleri bulutun **yönetilen** hizmetleriyle çalıştırmak. Böylece:

- 🔄 Bir servis güncellenirken diğerleri çalışmaya devam eder.
- 🛡️ Bir servis çökse bile sistemin geri kalanı ayakta kalır ve veri kaybolmaz.
- 📈 Her servis kendi yüküne göre bağımsız ölçeklenebilir.

| Servis | Sorumluluğu | Verisi |
|---|---|---|
| 🛍️ **product-service** | Ürün kataloğunu listeler | Kod içinde sabit katalog |
| 🛒 **cart-service** | Sepete ekleme, çıkarma, sepeti onaylama | Cosmos DB `carts` |
| 💳 **payment-service** | Onaylanan siparişlerin ödemesini işler (simülasyon) | Cosmos DB `payments` |

### Ödevde istenenler ve karşılandıkları yer

| İstenen | Durum | Nerede |
|---|:---:|---|
| Ürün, sepet ve ödeme servisleri ayrı konteynerlerde | ✅ | [Bölüm 2](#mimari), [Bölüm 4](#servisler) |
| İmajlar bulut konteyner kayıt deposunda | ✅ | Azure Container Registry |
| Yönetilen API Gateway | ✅ | Azure API Management |
| Yönetilen veritabanı | ✅ | Azure Cosmos DB |
| Bulut mesaj kuyruğu | ✅ | Azure Service Bus |
| Herkese açık URL'den çalışan uygulama | ✅ | [Canlı API](https://apim-231118006-austriaeast.azure-api.net/product/products) |
| Bulut servislerini gösteren mimari diyagram | ✅ | [Bölüm 2](#mimari) |
| Tek servis güncellenirken diğerlerinin kesintisiz çalıştığının demosu | ✅ | [Bölüm 6.3](#test-kesintisiz) · **1140 istek, 0 hata** |

---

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

> [!NOTE]
> **Her servis kendi verisinin sahibi.** cart-service yalnızca `carts`, payment-service yalnızca `payments` container'ına yazar. Servisler birbirinin verisine dokunmaz; birlikte çalışmaları gerektiğinde mesaj kuyruğunu kullanırlar.

| Karar | Neden? |
|---|---|
| 📨 **Asenkron haberleşme** | Sepet onaylanınca cart-service, payment-service'i beklemez; siparişi kuyruğa bırakıp hemen cevap verir. payment-service kapalı olsa bile sipariş kaybolmaz ([6.1](#test-kuyruk)). |
| 🧊 **Durumsuz konteynerler** | Veri konteynerin belleğinde değil Cosmos DB'de durur. Konteyner yeniden başlasa veya yeni sürüm yayına alınsa da veri kaybolmaz ([6.2](#test-kalicilik)). |
| 🚪 **Tek giriş noktası** | İstemciler üç ayrı adres yerine yalnızca gateway adresini bilir. Arkadaki servisler değişse bile istemci etkilenmez. |
| 🏷️ **Sürüm bilgisi** | Her servis `/` adresinde sürümünü ve kullandığı depolamayı (`cosmos` / `memory`) döndürür. Bu küçük ayrıntı, yanlış sürümün yayına alındığı bir hatayı bulmamızı sağladı ([Bölüm 9](#sorunlar)). |
| 💓 **Sağlık kontrolü** | Her serviste `/health` uç noktası var; bulut ve gateway testleri servisin ayakta olduğunu buradan anlar. |

---

<a id="bulut-servisleri"></a>

## ☁️ 3. Bulut servisleri ve seçim gerekçeleri

| | Bileşen | Azure servisi | Kaynak adı | Bölge | Katman |
|:---:|---|---|---|---|---|
| 📦 | Konteyner çalıştırma | Azure Container Apps | `ecommerce-env` + 3 uygulama | 🇨🇭 Switzerland North | Consumption |
| 🏷️ | İmaj deposu | Azure Container Registry | `acrecommerce231118006` | 🇨🇭 Switzerland North | Basic |
| 🚪 | API Gateway | Azure API Management | `apim-231118006-austriaeast` | 🇦🇹 Austria East | Consumption |
| 🗄️ | Veritabanı | Azure Cosmos DB (NoSQL) | `cosmos-231118006-polandcentral` | 🇵🇱 Poland Central | Ücretsiz katman |
| 📨 | Mesaj kuyruğu | Azure Service Bus | `sb-ecommerce-231118006` / `orders` | 🇨🇭 Switzerland North | Basic |
| 📊 | Loglama | Log Analytics | otomatik oluşturuldu | 🇨🇭 Switzerland North | Kullandıkça öde |

Tüm kaynaklar tek bir kaynak grubunda (`rg-ecommerce-demo`) duruyor; proje bitince tek komutla silinebiliyor.

<p align="center">
  <img src="docs/images/kaynaklar.png" alt="Kaynak grubundaki tüm kaynaklar" width="90%"><br/>
  <sub>📸 <code>rg-ecommerce-demo</code> kaynak grubu: türleri ve üç farklı bölge</sub>
</p>

### Neden bu servisler?

<details>
<summary><b>📦 Azure Container Apps</b>: Kubernetes'in gücü, küme yönetmeden</summary>

<br/>

Otomatik ölçekleme ve sürüm yönetimi sunar ama küme kurmayı, düğüm yönetmeyi gerektirmez. Her servis **0,25 vCPU ve 0,5 GB bellekle**, en az bir kopya (`min-replicas 1`) olacak şekilde çalışıyor. En az bir kopya tutmak, demolarda ilk isteğin soğuk başlatma yüzünden gecikmesini önlüyor.

<img src="docs/images/containerapps.png" alt="Container Apps ortamındaki üç uygulama" width="100%">
</details>

<details>
<summary><b>🏷️ Azure Container Registry</b>: imajlar için özel depo</summary>

<br/>

İmajlar Container Apps ile aynı bölgede, herkese kapalı bir depoda duruyor. Docker Hub'ın aksine imajlar herkese açık değil. Her servisin sürümleri ayrı etiketlerle (`v1`, `v2`...) saklanıyor; geri dönmek gerekirse eski etiket hazır.

<img src="docs/images/acr.png" alt="ACR'de cart-service imajının sürüm etiketleri" width="100%">
</details>

<details>
<summary><b>🚪 Azure API Management (Consumption)</b>: tek kapı, sabit ücret yok</summary>

<br/>

Saatlik sabit ücreti olmayan, çağrı başına ücretlendirilen ve aylık ilk **1 milyon çağrının ücretsiz** olduğu katman. Developer ve üzeri katmanlar saatlik ücretli olduğu için öğrenci kredisini kısa sürede tüketirdi. Her servis için bir API tanımlandı; `/*` joker işlemi gelen her yolu ilgili servise iletiyor.

<img src="docs/images/apim.png" alt="API Management'taki üç API" width="100%">
</details>

<details>
<summary><b>🗄️ Azure Cosmos DB</b>: şemasız, yönetilen belge veritabanı</summary>

<br/>

Ücretsiz katman **1000 RU/s ve 25 GB'ı** kalıcı olarak ücretsiz sunuyor. `ecommerce` veritabanı 400 RU/s paylaşımlı kapasiteyle oluşturuldu, `carts` ve `payments` container'ları bu kapasiteyi paylaşıyor. Bölümlendirme anahtarı `/user_id`: bir kullanıcının bütün verisi aynı bölümde duruyor, sorgular hızlı.
</details>

<details>
<summary><b>📨 Azure Service Bus (Basic)</b>: servisler arası güvenilir mesajlaşma</summary>

<br/>

Sade bir kuyruk yeterli olduğu için en ekonomik katman seçildi. Mesajlar varsayılan olarak 14 gün saklanıyor; tüketen servis kapalıyken bile kaybolmuyor.
</details>

### 🌍 Bölge kararları

> [!IMPORTANT]
> Azure for Students aboneliğine atanmış **"Allowed resource deployment regions"** politikası yalnızca beş bölgeye izin veriyor: `switzerlandnorth`, `austriaeast`, `polandcentral`, `belgiumcentral`, `denmarkeast`.

| Bileşen | Seçilen bölge | Gerekçe |
|---|---|---|
| Container Apps, ACR, Service Bus | 🇨🇭 İsviçre Kuzey | İzinli bölgeler arasında kaynakların sorunsuz açıldığı ilk bölge |
| Cosmos DB | 🇵🇱 Polonya Orta | İsviçre ve Avusturya'da yüksek talep nedeniyle yeni hesap kabul edilmedi |
| API Management | 🇦🇹 Avusturya Doğu | Consumption katmanı İsviçre ve Polonya'da sunulmadı |

Bu dağılım bölgeler arası birkaç milisaniyelik ek gecikme getiriyor; demo ölçeğinde etkisi ihmal edilebilir. Kısıtlar olmasaydı tüm kaynaklar tek bölgede toplanırdı.

---

<a id="servisler"></a>

## 🔌 4. Servisler ve API uç noktaları

Tüm servisler **Python 3.12 + FastAPI** ile yazıldı ve aynı Dockerfile yapısını kullanıyor: küçük `python:3.12-slim` taban imajı, root olmayan kullanıcı, port 8000.

Gateway üzerinden adresler şu biçimde: `https://apim-231118006-austriaeast.azure-api.net` + aşağıdaki yol.

<table>
<tr>
<td valign="top" width="33%">

#### 🛍️ product-service
`/product`

| | Yol |
|---|---|
| `GET` | `/products` |
| `GET` | `/products/{id}` |
| `GET` | `/health` |

</td>
<td valign="top" width="33%">

#### 🛒 cart-service
`/cart`

| | Yol |
|---|---|
| `GET` | `/cart/{kullanici}` |
| `POST` | `/cart/{kullanici}/items` |
| `DELETE` | `/cart/{kullanici}/items/{id}` |
| `POST` | `/cart/{kullanici}/checkout` |
| `GET` | `/health` |

</td>
<td valign="top" width="33%">

#### 💳 payment-service
`/payment`

| | Yol |
|---|---|
| `GET` | `/payments` |
| `GET` | `/payments/{kullanici}` |
| `POST` | `/payments` |
| `GET` | `/health` |

</td>
</tr>
</table>

Sepete ekleme isteğinin gövdesi: `{"product_id": 1, "quantity": 2}`. Her servisin otomatik oluşturulan etkileşimli belgesi, servisin kendi adresinde `/docs` altında.

### 🧠 Kod nasıl çalışıyor?

<details>
<summary><b>🛒 cart-service siparişi kuyruğa nasıl bırakıyor?</b></summary>

<br/>

Checkout çağrıldığında sepet okunur, sipariş JSON olarak `orders` kuyruğuna bırakılır ve sepet boşaltılır. Kullanıcı payment-service'i beklemeden cevabını alır.

```python
def send_order_to_queue(order: dict):
    with ServiceBusClient.from_connection_string(SERVICEBUS_CONNECTION) as client:
        sender = client.get_queue_sender(queue_name=QUEUE_NAME)
        with sender:
            sender.send_messages(ServiceBusMessage(json.dumps(order)))
```
</details>

<details>
<summary><b>💳 payment-service kuyruğu nasıl dinliyor?</b></summary>

<br/>

Uygulama açılırken ayrı bir iş parçacığında (thread) sürekli çalışan bir dinleyici başlar. Mesaj gelince ödeme kaydı Cosmos DB'ye yazılır ve mesaj ancak **başarılı işlendikten sonra** kuyruktan silinir. Bir hata olursa mesaj bırakılır ve tekrar denenir; böylece hiçbir sipariş yarıda kaybolmaz.

```python
for msg in receiver:
    try:
        order = json.loads(str(msg))
        process_order(order)               # ödemeyi Cosmos DB'ye yaz
        receiver.complete_message(msg)     # başarılıysa kuyruktan sil
    except Exception as e:
        receiver.abandon_message(msg)      # başarısızsa tekrar denensin
```
</details>

<details>
<summary><b>🗄️ Veriler Cosmos DB'de nasıl tutuluyor?</b></summary>

<br/>

Her kullanıcının sepeti tek bir belgedir (`id = user_id`). `upsert_item` belge yoksa oluşturur, varsa günceller. Cosmos bağlantısı tanımlı değilse servis otomatik olarak belleğe düşer ve `/` adresinde `"storage": "memory"` gösterir; böylece yerel test kolaylaşır.

```python
def save_items(user_id: str, items: list):
    if container:
        container.upsert_item({"id": user_id, "user_id": user_id, "items": items})
    else:
        memory_carts[user_id] = items
```
</details>

### 📁 Depo yapısı

```
📦 azure-microservices-ecommerce
├── 🛍️ product-service/      main.py · requirements.txt · Dockerfile
├── 🛒 cart-service/         main.py · requirements.txt · Dockerfile
├── 💳 payment-service/      main.py · requirements.txt · Dockerfile
├── 🧪 scripts/
│   └── kesintisiz-test.ps1  Kesintisiz güncelleme testi
├── 🖼️ docs/images/          Diyagramlar ve ekran görüntüleri
└── 📄 README.md
```

---

<a id="kurulum"></a>

## 🛠️ 5. Kurulum

Adımlar Windows PowerShell'de **Azure CLI** ve **Docker Desktop** ile uygulandı. Her adımı açmak için başlığına tıklayın.

<details>
<summary><b>1️⃣ Ön koşullar</b></summary>

```powershell
az login
az extension add --name containerapp --upgrade
foreach ($ns in "Microsoft.ContainerRegistry","Microsoft.App","Microsoft.OperationalInsights","Microsoft.DocumentDB","Microsoft.ServiceBus","Microsoft.ApiManagement") {
  az provider register --namespace $ns --wait
}
```
</details>

<details>
<summary><b>2️⃣ Kaynak grubu, imaj deposu ve imajlar</b></summary>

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

> [!NOTE]
> Abonelikte ACR Tasks kapalı olduğu için `az acr build` kullanılamadı; imajlar yerelde derlenip gönderildi.
</details>

<details>
<summary><b>3️⃣ Mesaj kuyruğu ve veritabanı</b></summary>

```powershell
az servicebus namespace create -g rg-ecommerce-demo -n sb-ecommerce-231118006 --location switzerlandnorth --sku Basic
az servicebus queue create -g rg-ecommerce-demo --namespace-name sb-ecommerce-231118006 -n orders

# En az yetki: cart yalnızca gönderir, payment yalnızca okur
az servicebus namespace authorization-rule create -g rg-ecommerce-demo --namespace-name sb-ecommerce-231118006 -n cart-send --rights Send
az servicebus namespace authorization-rule create -g rg-ecommerce-demo --namespace-name sb-ecommerce-231118006 -n payment-listen --rights Listen

az cosmosdb create -n cosmos-231118006-polandcentral -g rg-ecommerce-demo --locations regionName=polandcentral failoverPriority=0 isZoneRedundant=False --enable-free-tier true --default-consistency-level Session
az cosmosdb sql database create --account-name cosmos-231118006-polandcentral -g rg-ecommerce-demo -n ecommerce --throughput 400
az cosmosdb sql container create --account-name cosmos-231118006-polandcentral -g rg-ecommerce-demo --database-name ecommerce -n payments --partition-key-path "/user_id"
az cosmosdb sql container create --account-name cosmos-231118006-polandcentral -g rg-ecommerce-demo --database-name ecommerce -n carts --partition-key-path "/user_id"
```
</details>

<details>
<summary><b>4️⃣ Container Apps ortamı ve servisler</b></summary>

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

# cart-service ve payment-service: bağlantılar secret olarak verilir,
# her servis Service Bus'a yalnızca kendi kısıtlı anahtarıyla bağlanır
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
<summary><b>5️⃣ API Management</b></summary>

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
</details>

<details>
<summary><b>6️⃣ Hızlı doğrulama</b></summary>

```powershell
$gw = "https://apim-231118006-austriaeast.azure-api.net"
Invoke-RestMethod "$gw/product/products"
Invoke-RestMethod -Method Post -Uri "$gw/cart/cart/deneme/items" -ContentType "application/json" -Body '{"product_id": 1, "quantity": 1}'
Invoke-RestMethod -Method Post -Uri "$gw/cart/cart/deneme/checkout"
Start-Sleep -Seconds 10
Invoke-RestMethod "$gw/payment/payments/deneme"
```
</details>

<details>
<summary><b>🧹 Temizlik</b></summary>

```powershell
az group delete --name rg-ecommerce-demo --yes
```
</details>

---

<a id="testler"></a>

## 🧪 6. Testler ve sonuçlar

<a id="test-kuyruk"></a>

### 6.1 📨 Ödeme servisi kapalıyken sipariş kaybolmuyor

**Senaryo:** payment-service portaldan durduruldu. Bu sırada üç kullanıcı (`demo1`, `demo2`, `demo3`) sipariş verdi. Ardından payment-service yeniden başlatıldı.

| Adım | Gözlem |
|---|---|
| 🔴 payment kapalıyken 3 checkout | Üçü de *"Sipariş alındı ve ödeme kuyruğuna gönderildi"* cevabı aldı |
| 📬 Kuyruktaki mesaj sayısı | **3**: siparişler kuyrukta bekliyor |
| 🟢 payment yeniden başlatıldı | Üç ödeme de **aynı saniyede** işlendi (`"source": "queue"`) |
| 📭 Kuyruktaki mesaj sayısı | **0**: bekleyen veya kaybolan sipariş yok |

> [!TIP]
> **Sonuç:** Servislerden biri çalışmıyorken bile kullanıcı siparişini verebildi ve hiçbir sipariş kaybolmadı. Kuyruk, servisler arasında bir tampon görevi gördü.

<p align="center">
  <img src="docs/images/servicebus.png" alt="orders kuyruğu: aktif, 0 bekleyen mesaj" width="90%"><br/>
  <sub>📸 Testlerden sonra <code>orders</code> kuyruğu: aktif, bekleyen ve teslim edilemeyen mesaj yok</sub>
</p>

<a id="test-kalicilik"></a>

### 6.2 🗄️ Servisler yeniden başlatıldığında veri kaybolmuyor

**Senaryo:** `kalici1` kullanıcısının sepetine ürün eklendi (checkout yapılmadan), `kalici2` sipariş verdi. Ardından cart-service ve payment-service **tamamen durdurulup yeniden başlatıldı**.

| Veri | Yeniden başlatma öncesi | Yeniden başlatma sonrası |
|---|---|---|
| 🛒 `kalici1` sepeti | ürün 3 · 2 adet | ürün 3 · 2 adet ✅ |
| 💳 `kalici2` ödemesi | `3c694b21-...` · 100 TL | `3c694b21-...` · 100 TL ✅ |

> [!WARNING]
> **Önceki durumla karşılaştırma:** Cosmos DB eklenmeden önce veriler konteynerin belleğinde tutuluyordu ve payment-service yeniden başlatıldığında önceki ödeme kaydı kaybolmuştu. Cosmos DB'den sonra aynı işlem hiçbir veri kaybına yol açmadı.

<p align="center">
  <img src="docs/images/kalicilik-testi.png" alt="Yeniden başlatma sonrası sepet ve ödeme verileri" width="90%"><br/>
  <sub>📸 Servisler durdurulup başlatıldıktan sonra: sepet ve ödeme yerinde</sub>
</p>

<p align="center">
  <img src="docs/images/cosmos.png" alt="Cosmos DB Veri Gezgini'nde payments kayıtları" width="90%"><br/>
  <sub>📸 Cosmos DB Veri Gezgini: açık olan kayıt, yeniden başlatma testinden sağ çıkan <code>kalici2</code> ödemesi</sub>
</p>

<a id="test-kesintisiz"></a>

### 6.3 🔄 Tek servis güncellenirken diğerleri kesintisiz çalışıyor

**Senaryo:** [`scripts/kesintisiz-test.ps1`](scripts/kesintisiz-test.ps1) 240 saniye boyunca gateway üzerinden üç servise sürekli istek attı. Test sürerken product-service **v1'den v2'ye** güncellendi (v2'de kataloğa yeni bir ürün eklendi).

```powershell
# Pencere 1: testi başlat
powershell -ExecutionPolicy Bypass -File .\scripts\kesintisiz-test.ps1
# Pencere 2: test sürerken güncelle
az containerapp update -n product-service -g rg-ecommerce-demo --image acrecommerce231118006.azurecr.io/product-service:v2
```

```text
13:49:20  product-service artik v1 cevap veriyor (4 urun)
13:49:53  product-service artik v2 cevap veriyor (5 urun)

===== SONUC =====
product  toplam:  380  basarili:  380  hatali:   0
cart     toplam:  380  basarili:  380  hatali:   0
payment  toplam:  380  basarili:  380  hatali:   0
```

| Ölçüt | Değer |
|---|---|
| 📮 Toplam istek | **1140** |
| ❌ Başarısız istek | **0** |
| ⏱️ Güncelleme komutundan yeni sürümün yayına girmesine | **~15 saniye** |
| 🛒💳 cart ve payment'ın etkilenmesi | **Yok** |

<!-- TODO: Videoda testi tekrar çalıştırırken ekran görüntüsünü alıp aşağıdaki satırın başındaki işareti kaldırın -->
<!-- <p align="center"><img src="docs/images/kesintisiz-test.png" alt="Kesintisiz güncelleme testi" width="90%"></p> -->

> [!NOTE]
> **Neden kesinti olmadı?** Container Apps yeni sürümü önce ayrı bir kopya olarak başlatır; yeni kopya hazır olana kadar trafik eski sürümde kalır, ardından trafik yeni sürüme aktarılır ve eski kopya kapatılır. `min-replicas 1` ayarı servisin hiçbir anda sıfır kopyaya düşmemesini sağlar. Mikroservis yapısı sayesinde güncelleme yalnızca product-service'i etkiler.

---

<a id="maliyet"></a>

## 💰 7. Maliyet analizi

> [!IMPORTANT]
> Rakamlar **10 Aralık 2026** itibarıyladır. Azure maliyet verisini 8-24 saat gecikmeyle işler.
> **TODO:** Teslimden önce Maliyet analizi ekranından son rakamları alıp tabloyu ve görüntüyü güncelleyin.

| Servis | Ücretlendirme modeli | Ücretsiz kısım | 10 Aralık itibarıyla |
|---|---|---|---:|
| 🏷️ Container Registry (Basic) | Günlük sabit ücret | Yok | $0,09 |
| 📨 Service Bus (Basic) | İşlem başına | Yok (çok düşük birim fiyat) | < $0,01 |
| 📊 Log Analytics | Alınan GB başına | Aylık 5 GB | $0,00 |
| 📦 Container Apps | vCPU-saniye, bellek GB-saniye | Aylık 180.000 vCPU-sn, 360.000 GB-sn, 2 milyon istek | henüz yansımadı |
| 🗄️ Cosmos DB | Ücretsiz katman | 1000 RU/s, 25 GB | henüz yansımadı |
| 🚪 API Management (Consumption) | Çağrı başına | Aylık 1 milyon çağrı | henüz yansımadı |
| **Toplam** | | | **$0,09 / $100 kredi** |

<p align="center">
  <img src="docs/images/maliyet.png" alt="Kaynak grubu maliyet analizi" width="90%"><br/>
  <sub>📸 <code>rg-ecommerce-demo</code> maliyet analizi: toplam $0,09</sub>
</p>

<table>
<tr>
<td width="50%" align="center"><img src="docs/images/ogrenci-kredisi.png" alt="Azure for Students kredisi" width="100%"><br/><sub>🎓 Azure for Students: 100 USD kredi, 365 gün</sub></td>
<td width="50%" align="center"><img src="docs/images/butce.png" alt="Aylık bütçe" width="100%"><br/><sub>🔔 Abonelikte aylık 20 USD bütçe ve e-posta uyarısı</sub></td>
</tr>
</table>

**Maliyeti düşük tutmak için alınan önlemler:**

- 🔔 Abonelikte **aylık 20 USD bütçe** ve e-posta uyarısı tanımlandı.
- 🆓 Saatlik ücretli katmanlar (API Management Developer, sağlanmış yüksek kapasiteli Cosmos DB) yerine kullanım bazlı ve ücretsiz katmanlar seçildi.
- 🤏 Konteynerler en küçük boyutta (0,25 vCPU, 0,5 GB) çalıştırıldı.
- 🧹 Tüm kaynaklar tek kaynak grubunda; proje bitince `az group delete` ile silinecek.

> [!TIP]
> `min-replicas 1` her servisin sürekli bir kopyasının çalışmasına yol açar: soğuk başlatmayı önler ama ücretsiz kotanın daha hızlı tükenmesine neden olabilir. Demo dönemi dışında `min-replicas 0` yapılarak maliyet neredeyse sıfıra indirilebilir.

---

<a id="guvenlik"></a>

## 🔐 8. Güvenlik

| | Önlem | Ayrıntı |
|:---:|---|---|
| 🙈 | **Kodda şifre yok** | Service Bus ve Cosmos DB bağlantı bilgileri Container Apps **secret** olarak saklanıyor ve ortam değişkenleriyle (`secretref:`) servislere veriliyor. |
| 🔑 | **En az yetki ilkesi** | cart-service'in anahtarı (`cart-send`) sadece mesaj **gönderebilir**, payment-service'in anahtarı (`payment-listen`) sadece **okuyabilir**. Tam yetkili ana anahtar hiçbir serviste kullanılmıyor. Bir servisin anahtarı ele geçirilse bile kuyruk yönetilemez veya silinemez. |
| 🔄 | **Kesintisiz anahtar yenileme** | Geliştirme sırasında açığa çıkan ACR parolası ve Service Bus ana anahtarı yenilendi (aşağıda). |
| 👤 | **Root olmayan konteyner** | Dockerfile'larda `appuser` adında yetkisiz bir kullanıcı oluşturulup uygulama bu kullanıcıyla çalıştırılıyor. |
| 🔒 | **Yalnızca HTTPS** | Container Apps ve API Management yalnızca HTTPS'e açık (`allowInsecure: false`, `--protocols https`). |
| 🏷️ | **Özel imaj deposu** | İmajlar herkese açık değil; ACR'den yalnızca kimlik bilgisiyle çekilebiliyor. |
| 📱 | **Çok faktörlü doğrulama** | Okul hesabında MFA zorunlu; Azure CLI işlemleri MFA ile doğrulanmış oturumla yapıldı. |

<p align="center">
  <img src="docs/images/servicebus-yetkiler.png" alt="Service Bus paylaşılan erişim ilkeleri" width="90%"><br/>
  <sub>📸 Servise özel anahtarlar: <code>cart-send</code> yalnızca Gönder, <code>payment-listen</code> yalnızca Dinle</sub>
</p>

### 🔄 Anahtar yenileme nasıl yapıldı?

Anahtarlar servisler hiç kesintiye uğramadan yenilendi. Sıralama önemli: **önce yeniyi devreye al, sonra eskiyi iptal et.** Tersi yapılırsa servisler bağlantıyı kaybeder.

```mermaid
flowchart LR
    A["1️⃣ Kullanılmayan ikinci<br/>ACR parolasını yenile"] --> B["2️⃣ Servislere yeni<br/>parolayı ver"]
    B --> C["3️⃣ Servise özel kısıtlı<br/>Service Bus anahtarları"]
    C --> D["4️⃣ Yeni sürümle<br/>yeniden başlat"]
    D --> E{"5️⃣ Uçtan uca<br/>test geçti mi?"}
    E -->|evet| F["6️⃣ Eski parola ve<br/>anahtarları iptal et"]
    F --> G["7️⃣ Tekrar test ✅<br/>Eskiye bağımlılık yok"]
    E -->|hayır| B
    classDef s fill:#e0f2fe,stroke:#0ea5e9,color:#0c4a6e
    classDef q fill:#fef3c7,stroke:#f59e0b,color:#78350f
    classDef ok fill:#dcfce7,stroke:#22c55e,color:#14532d
    class A,B,C,D s
    class E q
    class F,G ok
```

---

<a id="sorunlar"></a>

## 🧩 9. Karşılaşılan sorunlar ve çözümleri

Projenin en öğretici kısmı burasıydı. Her sorun, gerçek bir bulut ortamında karşılaşılabilecek bir durumu temsil ediyor.

<details open>
<summary><b>☁️ Abonelik ve bölge kısıtları</b></summary>

| Sorun | Neden | Çözüm |
|---|---|---|
| Hiçbir bölgede kaynak oluşturulamadı (`RequestDisallowedByAzure`) | Abonelik politikası yalnızca 5 bölgeye izin veriyor | `az policy assignment list` ile izinli bölgeler bulundu |
| CLI ile kaynak oluşturma MFA hatası (`AADSTS50076`) | Okul kiracısı MFA'yı zorunlu tutuyor | `az login --use-device-code --tenant ...` ile MFA'lı oturum |
| `NotRegistered` hataları | Yeni abonelikte kaynak sağlayıcıları kayıtlı değildi | `az provider register --wait` |
| Cosmos DB oluşturulamadı (`ServiceUnavailable`) | İsviçre ve Avusturya'da kapasite kısıtı | Hesap Polonya Orta'da oluşturuldu |
| API Management Consumption oluşturulamadı | Katman İsviçre ve Polonya'da sunulmuyor | Gateway Avusturya Doğu'da kuruldu |
| Başarısız deneme sonrası aynı isim başka bölgede kullanılamadı | Yarım kalan kayıt ismi rezerve ediyordu | Her bölge denemesinde farklı isim kullanıldı, yarım kayıtlar silindi |

</details>

<details>
<summary><b>📦 Container Apps ve ACR</b></summary>

| Sorun | Neden | Çözüm |
|---|---|---|
| `az acr build` reddedildi | Abonelikte ACR Tasks kapalı | Yerelde `docker build` + `docker push` |
| Managed identity ile ACR'ye bağlanılamadı | Express ortamı desteklemiyor | ACR yönetici kullanıcısı, parola secret olarak |
| Başarısız güncellemelerden sonra "imaj bulunamadı" | Uygulama bozuk bir sürüm durumunda takıldı | Uygulama silinip aynı adla yeniden oluşturuldu; adres değişmedi |
| `revision restart` çalışmadı | Express ortamı desteklemiyor | Azure REST API ile durdur/başlat |
| Secret değişikliği çalışan servise yansımadı | Secret'lar konteyner başlarken okunuyor | Ortam değişkeni güncellenerek yeni sürüm başlatıldı; servis kesilmedi |

</details>

<details>
<summary><b>🐛 Uygulama hataları</b></summary>

| Sorun | Neden | Çözüm |
|---|---|---|
| Kuyruk entegrasyonundan sonra ödemeler görünmüyordu | Klasörde eski `main.py` kalmış, v2 etiketiyle **eski kod** paketlenmişti | Servislerin `/` adresindeki **sürüm bilgisiyle** tespit edildi, doğru dosyalarla yeniden dağıtıldı |
| Servis yeniden başlayınca sepet ve ödemeler kayboluyordu | Veriler konteyner belleğindeydi | Cosmos DB entegrasyonu ([6.2](#test-kalicilik)) |
| Loglarda uygulama çıktıları görünmüyordu | Python konteynerde `print` çıktısını tamponluyordu | `PYTHONUNBUFFERED=1` ortam değişkeni |
| Test sırasında checkout ekleme isteğinden önce işlendi | Test istekleri aynı anda gönderilmişti | Testler PowerShell ile sıralı çalıştırıldı |

> [!NOTE]
> ACR'de cart-service'in 4 etiketi var: **v1** temel sürüm, **v2** kuyruk eklemesi için etiketlendi ama yanlışlıkla eski kodla paketlendi, **v3** doğru kuyruk kodu, **v4** Cosmos DB eklemesi.

</details>

<details>
<summary><b>🔐 Güvenlik</b></summary>

| Sorun | Neden | Çözüm |
|---|---|---|
| ACR parolası ve Service Bus anahtarı açığa çıktı | Hata ayıklama çıktılarında görünmeleri | Kesintisiz şekilde yenilendi, servislere kısıtlı yetkili ayrı anahtarlar verildi ([Bölüm 8](#guvenlik)) |

</details>

---

<a id="sinirlamalar"></a>

## 🌱 10. Sınırlamalar ve geliştirme önerileri

| | Sınırlama | Öneri |
|:---:|---|---|
| 🚪 | Container Apps adresleri hâlâ herkese açık; gateway atlanarak servislere doğrudan ulaşılabilir | Servisleri iç ağa (internal ingress) almak veya yalnızca gateway trafiğine izin vermek |
| 🔓 | API'ler anahtarsız açık | API Management abonelik anahtarı ve istek sınırlama (rate limit) politikası |
| 🔑 | Bağlantılar hâlâ anahtar tabanlı (kısıtlı da olsa) | Key Vault veya managed identity ile anahtarsız kimlik doğrulama (Express ortamı bunu tam desteklemiyor) |
| 🛍️ | Ürün kataloğu kodda sabit | Kataloğu da Cosmos DB'ye taşımak |
| 🌍 | Gateway, servisler ve veritabanı üç farklı bölgede | Kısıtlar kalkınca tümünü tek bölgede toplamak |
| 🤖 | Otomatik dağıtım hattı yok | GitHub Actions ile her `push`'ta derleme ve dağıtım |
| 💳 | Ödeme tutarı ürün başına 100 TL varsayılıyor | Gerçek fiyatı product-service'ten almak |

---

<a id="hikaye"></a>

## 🗓️ 11. Projenin hikâyesi

```mermaid
timeline
    title Projenin gelişimi
    Kasım 2026 : Proje planı ve yol haritası
               : Bulut hesabı denemeleri (Azure, AWS, Google Cloud)
    9 Aralık   : Azure for Students hesabı, bütçe ve kaynak grubu
               : product-service yazıldı, Docker'da test edildi
               : ACR ve Container Apps, ilk canlı URL
               : cart ve payment servisleri canlıda
               : Service Bus kuyruğu kuruldu
    10 Aralık  : Kuyruk hatası teşhisi (yanlış sürüm) ve düzeltme
               : "Servis kapalıyken sipariş kaybolmaz" demosu
               : GitHub deposu, Cosmos DB ve kalıcılık testi
               : API Management ile tek giriş noktası
               : Kesintisiz güncelleme testi (1140/1140)
               : Kısıtlı anahtarlar ve anahtar yenileme
```

---

## 🖼️ Ekran görüntüleri

<table>
<tr>
<td width="50%" align="center"><img src="docs/images/kaynaklar.png" alt="Kaynaklar" width="100%"><br/><sub>Kaynak grubu</sub></td>
<td width="50%" align="center"><img src="docs/images/containerapps.png" alt="Container Apps" width="100%"><br/><sub>Container Apps uygulamaları</sub></td>
</tr>
<tr>
<td align="center"><img src="docs/images/acr.png" alt="ACR" width="100%"><br/><sub>ACR sürüm etiketleri</sub></td>
<td align="center"><img src="docs/images/apim.png" alt="API Management" width="100%"><br/><sub>API Management</sub></td>
</tr>
<tr>
<td align="center"><img src="docs/images/servicebus.png" alt="Service Bus" width="100%"><br/><sub>Service Bus kuyruğu</sub></td>
<td align="center"><img src="docs/images/servicebus-yetkiler.png" alt="Service Bus yetkiler" width="100%"><br/><sub>Kısıtlı erişim anahtarları</sub></td>
</tr>
<tr>
<td align="center"><img src="docs/images/cosmos.png" alt="Cosmos DB" width="100%"><br/><sub>Cosmos DB kayıtları</sub></td>
<td align="center"><img src="docs/images/maliyet.png" alt="Maliyet" width="100%"><br/><sub>Maliyet analizi</sub></td>
</tr>
</table>

---

<a id="yapay-zeka"></a>

## 🤖 12. Yapay zekâ kullanım beyanı

> [!CAUTION]
> **TODO:** Bu bölümü kendi deneyiminize göre gözden geçirip kendi cümlelerinizle düzenleyin.

Bu projede **Claude (Anthropic)** yapay zekâ asistanı kullanılmıştır. Kullanıldığı kısımlar:

- 🗺️ Proje yol haritasının ve mimarinin planlanması
- 💻 Servis kodlarının (FastAPI), Dockerfile'ların ve test betiğinin ilk taslakları
- ⌨️ Azure CLI komutlarının hazırlanması
- 🔍 Kurulum sırasında alınan hataların (bölge politikası, MFA, sağlayıcı kaydı, kapasite kısıtları, yanlış sürüm dağıtımı) teşhis edilmesi
- 📝 Bu README'nin taslağı, diyagramlar ve görseller

Azure hesabının ve kaynaklarının oluşturulması, komutların çalıştırılması, testlerin yürütülmesi, sonuçların doğrulanması, ekran görüntülerinin alınması ve kodun incelenmesi öğrenci tarafından yapılmıştır. Rapordaki tüm ölçüm sonuçları projenin kendi Azure ortamında alınmıştır.

---

<div align="center">

**☁️ Bulut Bilişim · Proje 6 · 2026**

<sub>Nisa Naz Korkmaz · 231118006 · Samsun Üniversitesi</sub>

</div>
