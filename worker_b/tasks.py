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
@app.task(name="task_b")
def task_b(data=None):
    """Task B - 'b' yazdirir, gelen veriyi isler ve dondurur."""
    print("b")
    time.sleep(1)
    if isinstance(data, list):
        return {"from": "b", "received": data, "count": len(data)}
    elif isinstance(data, dict):
        return {"from": "b", "received": data, "keys": list(data.keys())}
    return {"from": "b", "received": data}

@app.task(name="order_payment")
def order_payment(data=None):
    """Odeme isleme."""
    print(f"Processing payment for: {data}")
    time.sleep(1)
    if not data or "validation" not in data:
        raise ValueError("Odeme alinamadi: validasyon eksik")

    result = {
        **data,
        "payment": "completed",
        "amount": sum(item.get("price", 0) * item.get("quantity", 1) for item in data.get("items", [])),
    }
    print(f"Payment processed: {result}")
    return result