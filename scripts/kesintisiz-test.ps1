# Kesintisiz guncelleme testi
# Gateway uzerinden uc servise surekli istek atar; basarili/hatali istekleri sayar
# ve product-service'in surumu degistigi ani ekrana yazar.
# Calistirma: powershell -ExecutionPolicy Bypass -File .\scripts\kesintisiz-test.ps1

param(
    [string]$Gw = "https://apim-231118006-austriaeast.azure-api.net",
    [int]$Sure = 240
)

$bitis = (Get-Date).AddSeconds($Sure)
$sayac = @{ product = @{ ok = 0; hata = 0 }; cart = @{ ok = 0; hata = 0 }; payment = @{ ok = 0; hata = 0 } }
$sonSurum = ""

Write-Host "Test basladi: $Sure saniye boyunca istek atilacak. Bu sirada product-service'i guncelleyin." -ForegroundColor Cyan

while ((Get-Date) -lt $bitis) {
    $saat = Get-Date -Format "HH:mm:ss"

    try {
        $r = Invoke-RestMethod "$Gw/product/products" -TimeoutSec 10
        $sayac.product.ok++
        $surum = if ($r.version) { $r.version } else { "v1" }
        if ($surum -ne $sonSurum) {
            Write-Host "$saat  product-service artik $surum cevap veriyor ($($r.count) urun)" -ForegroundColor Green
            $sonSurum = $surum
        }
    } catch {
        $sayac.product.hata++
        Write-Host "$saat  product HATA: $($_.Exception.Message)" -ForegroundColor Red
    }

    foreach ($s in "cart", "payment") {
        try {
            Invoke-RestMethod "$Gw/$s/health" -TimeoutSec 10 | Out-Null
            $sayac[$s].ok++
        } catch {
            $sayac[$s].hata++
            Write-Host "$saat  $s HATA: $($_.Exception.Message)" -ForegroundColor Red
        }
    }

    Start-Sleep -Milliseconds 300
}

Write-Host ""
Write-Host "===== SONUC =====" -ForegroundColor Cyan
foreach ($s in "product", "cart", "payment") {
    $t = $sayac[$s].ok + $sayac[$s].hata
    Write-Host ("{0,-8} toplam: {1,4}  basarili: {2,4}  hatali: {3,3}" -f $s, $t, $sayac[$s].ok, $sayac[$s].hata)
}
