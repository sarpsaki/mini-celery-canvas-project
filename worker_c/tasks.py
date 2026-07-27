from celery import Celery
import time

app = Celery(
    "mini_project",
    broker="redis://redis:6379/0",
    backend="redis://redis:6379/1",
)

app.conf.task_routes = {
    "task_a": {"queue": "queue_a"},
    "task_a_fail": {"queue": "queue_a"},
    "error_handler": {"queue": "queue_a"},
    "task_b": {"queue": "queue_b"},
    "task_c": {"queue": "queue_c"},
    "order_validate": {"queue": "queue_a"},
    "order_error_handler": {"queue": "queue_a"},
    "order_payment": {"queue": "queue_b"},
    "order_ship": {"queue": "queue_c"},
}

@app.task(name="task_c")
def task_c(data=None):
    """Task C - 'c' yazdirir, gelen veriyi isler ve dondurur."""
    print("c")
    time.sleep(1)
    if isinstance(data, list):
        return {"from": "c", "received": data, "count": len(data)}
    elif isinstance(data, dict):
        return {"from": "c", "received": data, "keys": list(data.keys())}
    return {"from": "c", "received": data}

@app.task(name="order_ship")
def order_ship(data=None):
    """Kargo olusturma."""
    print(f"Creating shipment for: {data}")
    time.sleep(1)
    if not data or "payment" not in data:
        raise ValueError("Kargo olusturulamadi: odeme eksik")

    result = {
        **data,
        "shipment": "created",
        "tracking_number": f"TRK{abs(hash(str(data))) % 1000000:06d}",
    }
    print(f"Shipment created: {result}")
    return result