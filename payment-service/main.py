import os
import json
import threading
import time
import uuid
from datetime import datetime
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from azure.servicebus import ServiceBusClient

app = FastAPI(title="Payment Service", version="v2")

SERVICEBUS_CONNECTION = os.getenv("SERVICEBUS_CONNECTION", "")
QUEUE_NAME = "orders"

# Odeme kayitlarini bellekte tutuyoruz.
payments = []


class PaymentRequest(BaseModel):
    user_id: str
    amount: float


def process_order(order: dict):
    # Kuyruktan gelen bir siparisi odemeye donusturur (simule).
    # Basit bir tutar hesabi: her urun 100 TL varsayalim.
    total = sum(item.get("quantity", 1) * 100 for item in order.get("items", []))
    record = {
        "payment_id": str(uuid.uuid4()),
        "user_id": order.get("user_id"),
        "amount": total,
        "status": "completed",
        "source": "queue",
        "timestamp": datetime.utcnow().isoformat(),
    }
    payments.append(record)
    print(f"ODEME ISLENDI: {record}")


def queue_listener():
    # Arka planda surekli kuyrugu dinler. Mesaj gelince process_order cagirir.
    if not SERVICEBUS_CONNECTION:
        print("UYARI: SERVICEBUS_CONNECTION tanimli degil, dinleyici baslatilmadi.")
        return
    while True:
        try:
            with ServiceBusClient.from_connection_string(SERVICEBUS_CONNECTION) as client:
                receiver = client.get_queue_receiver(queue_name=QUEUE_NAME, max_wait_time=5)
                with receiver:
                    for msg in receiver:
                        try:
                            order = json.loads(str(msg))
                            process_order(order)
                            receiver.complete_message(msg)  # mesaji kuyruktan sil
                        except Exception as e:
                            print(f"Mesaj islenirken hata: {e}")
                            receiver.abandon_message(msg)    # tekrar denensin
        except Exception as e:
            print(f"Dinleyici hatasi, 5 sn sonra tekrar: {e}")
            time.sleep(5)


@app.on_event("startup")
def start_listener():
    # Uygulama acilinca dinleyiciyi arka planda (ayri thread) baslat.
    t = threading.Thread(target=queue_listener, daemon=True)
    t.start()


@app.get("/health")
def health():
    return {"status": "healthy", "service": "payment-service"}


@app.get("/")
def root():
    return {"message": "Payment Service calisiyor", "version": "v2"}


@app.post("/payments")
def create_payment(payment: PaymentRequest):
    # Manuel odeme (test icin).
    if payment.amount <= 0:
        raise HTTPException(status_code=400, detail="Tutar sifirdan buyuk olmali")
    record = {
        "payment_id": str(uuid.uuid4()),
        "user_id": payment.user_id,
        "amount": payment.amount,
        "status": "completed",
        "source": "manual",
        "timestamp": datetime.utcnow().isoformat(),
    }
    payments.append(record)
    return {"message": "Odeme alindi", "payment": record}


@app.get("/payments")
def list_payments():
    # Tum odemeleri dondurur. Kuyruktan gelenleri burada gorecegiz.
    return {"payments": payments, "count": len(payments)}


@app.get("/payments/{user_id}")
def get_user_payments(user_id: str):
    user_payments = [p for p in payments if p["user_id"] == user_id]
    return {"user_id": user_id, "payments": user_payments, "count": len(user_payments)}
