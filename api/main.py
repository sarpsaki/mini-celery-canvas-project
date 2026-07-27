from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from celery import Celery, chain, group, chord
from celery.result import AsyncResult
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ── Celery app ──────────────────────────────────────────────
app = Celery("mini_project")

app.conf.broker_url = "redis://redis:6379/0"
app.conf.result_backend = "redis://redis:6379/1"

app.conf.broker_connection_retry_on_startup = True
app.conf.broker_connection_retry = True
app.conf.result_extended = True

app.conf.task_routes = {
    "task_a": {"queue": "queue_a"},
    "task_a_fail": {"queue": "queue_a"},
    "error_handler": {"queue": "queue_a"},
    "task_b": {"queue": "queue_b"},
    "task_c": {"queue": "queue_c"},
    "order_validate": {"queue": "queue_a"},
    "order_payment": {"queue": "queue_b"},
    "order_ship": {"queue": "queue_c"},
    "order_error_handler": {"queue": "queue_a"},
}

# ── FastAPI app ────────────────────────────────────────────
fastapi_app = FastAPI(title="Mini Celery Canvas API")

# ── Pydantic models ─────────────────────────────────────────
class OrderItem(BaseModel):
    name: str
    price: float
    quantity: int

class OrderRequest(BaseModel):
    customer_id: str
    items: list[OrderItem]

# ── Demo Endpoints (mevcut) ─────────────────────────────────
@fastapi_app.get("/health")
def health():
    return {"status": "ok"}

@fastapi_app.get("/send/{task_name}")
def send_task(task_name: str, data: str = None):
    """Tek bir task gonder."""
    try:
        sig = app.signature(task_name)
        if data is not None:
            sig = sig.clone(kwargs={"data": data})
        r = sig.apply_async()
        return {"task_id": r.id, "task_name": task_name, "status": "sent"}
    except Exception as e:
        logger.error(f"send_task error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@fastapi_app.get("/chain")
def run_chain():
    """chain(task_a -> task_b -> task_c)"""
    try:
        workflow = chain(
            app.signature("task_a"),
            app.signature("task_b"),
            app.signature("task_c"),
        )
        r = workflow.apply_async()
        return {"task_id": r.id, "canvas": "chain(a -> b -> c)", "status": "sent"}
    except Exception as e:
        logger.error(f"chain error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@fastapi_app.get("/group")
def run_group():
    """group(task_a, task_b, task_c) paralel"""
    try:
        workflow = group(
            app.signature("task_a"),
            app.signature("task_b"),
            app.signature("task_c"),
        )
        r = workflow.apply_async()
        return {"task_id": r.id, "canvas": "group(a, b, c)", "status": "sent"}
    except Exception as e:
        logger.error(f"group error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@fastapi_app.get("/chord")
def run_chord():
    """chord(group(task_a, task_b), task_c)"""
    try:
        workflow = chord(
            group(
                app.signature("task_a"),
                app.signature("task_b"),
            ),
            app.signature("task_c"),
        )
        r = workflow.apply_async()
        return {"task_id": r.id, "canvas": "chord(group(a, b) -> c)", "status": "sent"}
    except Exception as e:
        logger.error(f"chord error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@fastapi_app.get("/chain-error")
def run_chain_with_error():
    """chain(task_a_fail -> task_b) - error callback testi"""
    try:
        workflow = chain(
            app.signature("task_a_fail"),
            app.signature("task_b"),
        )
        r = workflow.apply_async(link_error=app.signature("error_handler"))
        return {"task_id": r.id, "canvas": "chain(a_fail -> b) + error_handler", "status": "sent"}
    except Exception as e:
        logger.error(f"chain-error error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@fastapi_app.get("/task/{task_id}")
def get_task_result(task_id: str):
    """Task sonucunu sorgula."""
    try:
        result = AsyncResult(task_id, app=app)
        response = {
            "task_id": task_id,
            "status": result.status,
            "ready": result.ready(),
            "successful": result.successful() if result.ready() else None,
        }
        if result.ready():
            if result.successful():
                response["result"] = result.result
            else:
                response["error"] = str(result.result)
        return response
    except Exception as e:
        logger.error(f"get_task_result error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ── Order Endpoints (yeni) ───────────────────────────────────
@fastapi_app.post("/order")
def create_order(order: OrderRequest):
    """Siparis olustur - chain(validate -> payment -> ship) + error handler"""
    try:
        order_data = order.model_dump()

        workflow = chain(
            app.signature("order_validate", kwargs={"order_data": order_data}),
            app.signature("order_payment"),
            app.signature("order_ship"),
        )
        r = workflow.apply_async(link_error=app.signature("order_error_handler"))

        return {
            "order_id": r.id,
            "customer_id": order.customer_id,
            "status": "processing",
            "message": "Siparis alindi, isleniyor...",
        }
    except Exception as e:
        logger.error(f"order error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@fastapi_app.get("/order/{order_id}")
def get_order_status(order_id: str):
    """Siparis durumunu sorgula."""
    try:
        result = AsyncResult(order_id, app=app)
        response = {
            "order_id": order_id,
            "status": result.status,
            "ready": result.ready(),
        }
        if result.ready():
            if result.successful():
                response["result"] = result.result
                response["message"] = "Siparis tamamlandi"
            else:
                response["error"] = str(result.result)
                response["message"] = "Siparis basarisiz"
        return response
    except Exception as e:
        logger.error(f"get_order_status error: {e}")
        raise HTTPException(status_code=500, detail=str(e))