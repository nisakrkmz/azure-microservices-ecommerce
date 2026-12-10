from fastapi import FastAPI, HTTPException

app = FastAPI(title="Product Service", version="v2")

# v2 degisikligi: katalog'a yeni bir urun (Web Kamerasi) eklendi.
# Kesintisiz guncelleme demosunda bu fark, yeni surumun yayina girdigini gosterir.
products = [
    {"id": 1, "name": "Kablosuz Kulaklik", "price": 799.90, "stock": 25},
    {"id": 2, "name": "Mekanik Klavye",   "price": 1249.00, "stock": 12},
    {"id": 3, "name": "Gaming Mouse",      "price": 549.50, "stock": 40},
    {"id": 4, "name": "USB-C Hub",         "price": 329.00, "stock": 8},
    {"id": 5, "name": "Web Kamerasi",      "price": 899.00, "stock": 15},
]


@app.get("/health")
def health():
    # Container Apps'in servisin ayakta olup olmadigini kontrol etmesi icin.
    return {"status": "healthy", "service": "product-service"}


@app.get("/products")
def list_products():
    # Tum urunleri dondurur. 'version' alani hangi surumun cevap verdigini gosterir.
    return {"version": "v2", "products": products, "count": len(products)}


@app.get("/products/{product_id}")
def get_product(product_id: int):
    for p in products:
        if p["id"] == product_id:
            return p
    raise HTTPException(status_code=404, detail="Urun bulunamadi")


@app.get("/")
def root():
    return {"message": "Product Service calisiyor", "version": "v2"}
