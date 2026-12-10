import os
import json
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from azure.servicebus import ServiceBusClient, ServiceBusMessage
from azure.cosmos import CosmosClient
from azure.cosmos.exceptions import CosmosResourceNotFoundError

app = FastAPI(title="Cart Service", version="v3")

SERVICEBUS_CONNECTION = os.getenv("SERVICEBUS_CONNECTION", "")
COSMOS_CONNECTION = os.getenv("COSMOS_CONNECTION", "")
QUEUE_NAME = "orders"

# Cosmos DB baglantisi: sepetler artik bellekte degil, veritabaninda tutuluyor.
container = None
if COSMOS_CONNECTION:
    cosmos = CosmosClient.from_connection_string(COSMOS_CONNECTION)
    container = cosmos.get_database_client("ecommerce").get_container_client("carts")
else:
    print("UYARI: COSMOS_CONNECTION tanimli degil, sepetler bellekte tutulacak.")

memory_carts = {}  # Sadece yerel testte (Cosmos yokken) kullanilir.


class CartItem(BaseModel):
    product_id: int
    quantity: int = 1


def load_items(user_id: str) -> list:
    # Kullanicinin sepetindeki urunleri getirir.
    if container:
        try:
            doc = container.read_item(item=user_id, partition_key=user_id)
            return doc.get("items", [])
        except CosmosResourceNotFoundError:
            return []
    return memory_carts.get(user_id, [])


def save_items(user_id: str, items: list):
    # Sepeti kaydeder. Her kullanicinin sepeti tek bir dokumandir (id = user_id).
    if container:
        container.upsert_item({"id": user_id, "user_id": user_id, "items": items})
    else:
        memory_carts[user_id] = items


def send_order_to_queue(order: dict):
    # Siparisi Service Bus 'orders' kuyruguna birakir.
    if not SERVICEBUS_CONNECTION:
        print("UYARI: SERVICEBUS_CONNECTION tanimli degil, mesaj gonderilmedi.")
        return
    with ServiceBusClient.from_connection_string(SERVICEBUS_CONNECTION) as client:
        sender = client.get_queue_sender(queue_name=QUEUE_NAME)
        with sender:
            sender.send_messages(ServiceBusMessage(json.dumps(order)))
    print(f"SIPARIS KUYRUGA GONDERILDI: {order['user_id']}")


@app.get("/health")
def health():
    return {"status": "healthy", "service": "cart-service"}


@app.get("/")
def root():
    return {"message": "Cart Service calisiyor", "version": "v3",
            "storage": "cosmos" if container else "memory"}


@app.get("/cart/{user_id}")
def get_cart(user_id: str):
    items = load_items(user_id)
    return {"user_id": user_id, "items": items, "count": len(items)}


@app.post("/cart/{user_id}/items")
def add_item(user_id: str, item: CartItem):
    items = load_items(user_id)
    for existing in items:
        if existing["product_id"] == item.product_id:
            existing["quantity"] += item.quantity
            save_items(user_id, items)
            return {"message": "Urun adedi guncellendi", "cart": items}
    items.append({"product_id": item.product_id, "quantity": item.quantity})
    save_items(user_id, items)
    return {"message": "Urun sepete eklendi", "cart": items}


@app.delete("/cart/{user_id}/items/{product_id}")
def remove_item(user_id: str, product_id: int):
    items = load_items(user_id)
    if not items:
        raise HTTPException(status_code=404, detail="Sepet bulunamadi")
    items = [i for i in items if i["product_id"] != product_id]
    save_items(user_id, items)
    return {"message": "Urun sepetten cikarildi", "cart": items}


@app.post("/cart/{user_id}/checkout")
def checkout(user_id: str):
    # Sepeti onaylar, siparisi kuyruga birakir ve sepeti bosaltir.
    items = load_items(user_id)
    if not items:
        raise HTTPException(status_code=400, detail="Sepet bos")
    order = {"user_id": user_id, "items": items}
    send_order_to_queue(order)
    save_items(user_id, [])
    return {"message": "Siparis alindi ve odeme kuyruguna gonderildi", "order": order}
