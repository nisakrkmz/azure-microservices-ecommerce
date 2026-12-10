import os
import json
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from azure.servicebus import ServiceBusClient, ServiceBusMessage

app = FastAPI(title="Cart Service", version="v2")

# Service Bus baglanti dizesi ortam degiskeninden okunur (kodda sir yok).
SERVICEBUS_CONNECTION = os.getenv("SERVICEBUS_CONNECTION", "")
QUEUE_NAME = "orders"

# Sepetleri bellekte tutuyoruz.
carts = {}


class CartItem(BaseModel):
    product_id: int
    quantity: int = 1


def send_order_to_queue(order: dict):
    # Siparisi Service Bus 'orders' kuyruguna birakir.
    if not SERVICEBUS_CONNECTION:
        # Baglanti yoksa (yerel test) sessizce gec.
        print("UYARI: SERVICEBUS_CONNECTION tanimli degil, mesaj gonderilmedi.")
        return
    with ServiceBusClient.from_connection_string(SERVICEBUS_CONNECTION) as client:
        sender = client.get_queue_sender(queue_name=QUEUE_NAME)
        with sender:
            message = ServiceBusMessage(json.dumps(order))
            sender.send_messages(message)


@app.get("/health")
def health():
    return {"status": "healthy", "service": "cart-service"}


@app.get("/")
def root():
    return {"message": "Cart Service calisiyor", "version": "v2"}


@app.get("/cart/{user_id}")
def get_cart(user_id: str):
    items = carts.get(user_id, [])
    return {"user_id": user_id, "items": items, "count": len(items)}


@app.post("/cart/{user_id}/items")
def add_item(user_id: str, item: CartItem):
    if user_id not in carts:
        carts[user_id] = []
    for existing in carts[user_id]:
        if existing["product_id"] == item.product_id:
            existing["quantity"] += item.quantity
            return {"message": "Urun adedi guncellendi", "cart": carts[user_id]}
    carts[user_id].append({"product_id": item.product_id, "quantity": item.quantity})
    return {"message": "Urun sepete eklendi", "cart": carts[user_id]}


@app.delete("/cart/{user_id}/items/{product_id}")
def remove_item(user_id: str, product_id: int):
    if user_id not in carts:
        raise HTTPException(status_code=404, detail="Sepet bulunamadi")
    carts[user_id] = [i for i in carts[user_id] if i["product_id"] != product_id]
    return {"message": "Urun sepetten cikarildi", "cart": carts[user_id]}


@app.post("/cart/{user_id}/checkout")
def checkout(user_id: str):
    # Sepeti onaylar ve siparisi KUYRUGA birakir.
    items = carts.get(user_id, [])
    if not items:
        raise HTTPException(status_code=400, detail="Sepet bos")
    order = {"user_id": user_id, "items": items}
    send_order_to_queue(order)   # <-- kuyruga mesaj gonderiliyor
    carts[user_id] = []          # sepeti bosalt
    return {"message": "Siparis alindi ve odeme kuyruguna gonderildi", "order": order}
