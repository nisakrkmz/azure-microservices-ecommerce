import os
import json
import threading
import time
import uuid
from datetime import datetime
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from azure.servicebus import ServiceBusClient
from azure.cosmos import CosmosClient

app = FastAPI(title="Payment Service", version="v3")

SERVICEBUS_CONNECTION = os.getenv("SERVICEBUS_CONNECTION", "")
COSMOS_CONNECTION = os.getenv("COSMOS_CONNECTION", "")
QUEUE_NAME = "orders"

# Cosmos DB baglantisi: odemeler artik bellekte degil, veritabaninda tutuluyor.
# Servis yeniden baslasa bile veriler kaybolmaz.
container = None
if COSMOS_CONNECTION:
    cosmos = CosmosClient.from_connection_string(COSMOS_CONNECTION)
    container = cosmos.get_database_client("ecommerce").get_container_client("payments")
else:
    print("UYARI: COSMOS_CONNECTION tanimli degil, odemeler bellekte tutulacak.")

memory_payments = []  # Sadece yerel testte (Cosmos yokken) kullanilir.


class PaymentRequest(BaseModel):
    user_id: str
    amount: float


def clean(doc: dict) -> dict:
    # Cosmos'un ekledigi sistem alanlarini (_rid, _ts vb.) cevaptan cikarir.
    return {k: v for k, v in doc.items() if not k.startswith("_")}


def save_payment(record: dict):
    if container:
        container.create_item(record)
    else:
        memory_payments.append(record)


def all_payments():
    if container:
        items = container.query_items("SELECT * FROM c", enable_cross_partition_query=True)
        return [clean(i) for i in items]
    return memory_payments


def process_order(order: dict):
    # Kuyruktan gelen siparisi odemeye donusturur (simule). Her urun 100 TL varsayildi.
    total = sum(item.get("quantity", 1) * 100 for item in order.get("items", []))
    pid = str(uuid.uuid4())
    record = {
        "id": pid,
        "payment_id": pid,
        "user_id": order.get("user_id"),
        "amount": total,
        "status": "completed",
        "source": "queue",
        "timestamp": datetime.utcnow().isoformat(),
    }
    save_payment(record)
    print(f"ODEME ISLENDI: {record['user_id']} - {total} TL")


def queue_listener():
    # Arka planda surekli kuyrugu dinler.
    if not SERVICEBUS_CONNECTION:
        print("UYARI: SERVICEBUS_CONNECTION tanimli degil, dinleyici baslatilmadi.")
        return
    print("Kuyruk dinleyicisi basladi.")
    while True:
        try:
            with ServiceBusClient.from_connection_string(SERVICEBUS_CONNECTION) as client:
                receiver = client.get_queue_receiver(queue_name=QUEUE_NAME, max_wait_time=5)
                with receiver:
                    for msg in receiver:
                        try:
                            order = json.loads(str(msg))
                            process_order(order)
                            receiver.complete_message(msg)  # basariliysa kuyruktan sil
                        except Exception as e:
                            print(f"Mesaj islenirken hata: {e}")
                            receiver.abandon_message(msg)    # tekrar denensin
        except Exception as e:
            print(f"Dinleyici hatasi, 5 sn sonra tekrar: {e}")
            time.sleep(5)


@app.on_event("startup")
def start_listener():
    t = threading.Thread(target=queue_listener, daemon=True)
    t.start()


@app.get("/health")
def health():
    return {"status": "healthy", "service": "payment-service"}


@app.get("/")
def root():
    return {"message": "Payment Service calisiyor", "version": "v3",
            "storage": "cosmos" if container else "memory"}


@app.post("/payments")
def create_payment(payment: PaymentRequest):
    # Manuel odeme (test icin).
    if payment.amount <= 0:
        raise HTTPException(status_code=400, detail="Tutar sifirdan buyuk olmali")
    pid = str(uuid.uuid4())
    record = {
        "id": pid,
        "payment_id": pid,
        "user_id": payment.user_id,
        "amount": payment.amount,
        "status": "completed",
        "source": "manual",
        "timestamp": datetime.utcnow().isoformat(),
    }
    save_payment(record)
    return {"message": "Odeme alindi", "payment": clean(record)}


@app.get("/payments")
def list_payments():
    payments = all_payments()
    return {"payments": payments, "count": len(payments)}


@app.get("/payments/{user_id}")
def get_user_payments(user_id: str):
    user_payments = [p for p in all_payments() if p["user_id"] == user_id]
    return {"user_id": user_id, "payments": user_payments, "count": len(user_payments)}
