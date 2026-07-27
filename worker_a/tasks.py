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

@app.task(name="task_a")
def task_a(data=None):
    """Task A - 'a' yazdirir, gelen veriyi isler ve dondurur."""
    print("a")
    time.sleep(1)
    if isinstance(data, list):
        return {"from": "a", "received": data, "count": len(data)}
    elif isinstance(data, dict):
        return {"from": "a", "received": data, "keys": list(data.keys())}
    return {"from": "a", "received": data}

@app.task(name="task_a_fail")
def task_a_fail(data=None):
    """Bilerek hata firlatir - error callback testi icin."""
    print("a (will fail!)")
    raise ValueError("Task A intentionally failed!")

@app.task(name="error_handler")
def error_handler(request, exc, traceback):
    """Error callback - bir task fail olursa cagrilir."""
    print(f"Error caught: {exc}")
    return {"error": str(exc), "failed_task_id": getattr(request, "id", "unknown")}

@app.task(name="order_validate")
def order_validate(order_data=None):
    """Siparis validasyon - stok kontrolu vs."""
    print(f"Validating order: {order_data}")
    time.sleep(1)
    if not order_data or "items" not in order_data:
        raise ValueError("Siparis gecersiz: 'items' alani gerekli")

    validated = {
        **order_data,
        "validation": "approved",
        "item_count": len(order_data["items"]),
    }
    print(f"Order validated: {validated}")
    return validated

@app.task(name="order_error_handler")
def order_error_handler(request, exc, traceback):
    """Siparis akisinda hata olursa devreye girer."""
    print(f"Order error caught: {exc}")
    return {"error": str(exc), "failed_task_id": getattr(request, "id", "unknown")}