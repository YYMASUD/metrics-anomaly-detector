import random
import time

from chaos import router as chaos_router
from fastapi import FastAPI
from prometheus_client import Counter, Gauge, Histogram, make_asgi_app

app = FastAPI(title="Demo App", version="1.0.0")
app.include_router(chaos_router)

# Prometheus metrics
http_requests_total = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["endpoint", "status", "service"],
)
http_request_latency_seconds = Histogram(
    "http_request_latency_seconds",
    "HTTP request latency in seconds",
    ["endpoint", "service"],
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
)
db_pool_in_use = Gauge("db_pool_in_use", "DB pool connections in use", ["service"])
db_pool_max = Gauge("db_pool_max", "DB pool max connections", ["service"])
queue_depth = Gauge("queue_depth", "Queue depth", ["service"])
orders_total = Counter("orders_total", "Total orders", ["service"])

# Logical services
SERVICES = ["auth", "catalog", "payment"]

# Initialize gauges
for svc in SERVICES:
    db_pool_max.labels(service=svc).set(20)
    db_pool_in_use.labels(service=svc).set(0)
    queue_depth.labels(service=svc).set(0)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/login")
async def login():
    service = "auth"
    start = time.time()
    latency = random.uniform(0.01, 0.05)
    time.sleep(latency)
    status = "200" if random.random() > 0.01 else "500"
    http_requests_total.labels(endpoint="/login", status=status, service=service).inc()
    http_request_latency_seconds.labels(endpoint="/login", service=service).observe(
        time.time() - start
    )
    return {"status": "ok"}


@app.get("/products")
async def products():
    service = "catalog"
    start = time.time()
    latency = random.uniform(0.02, 0.1)
    time.sleep(latency)
    status = "200" if random.random() > 0.005 else "500"
    http_requests_total.labels(endpoint="/products", status=status, service=service).inc()
    http_request_latency_seconds.labels(endpoint="/products", service=service).observe(
        time.time() - start
    )
    return {"products": []}


@app.get("/cart")
async def cart():
    service = "catalog"
    start = time.time()
    latency = random.uniform(0.01, 0.04)
    time.sleep(latency)
    status = "200" if random.random() > 0.005 else "500"
    http_requests_total.labels(endpoint="/cart", status=status, service=service).inc()
    http_request_latency_seconds.labels(endpoint="/cart", service=service).observe(
        time.time() - start
    )
    return {"cart": []}


@app.post("/checkout")
async def checkout():
    service = "payment"
    start = time.time()
    # latency_spike chaos adds extra latency via middleware (see __init__ below)
    extra = 0.0
    try:
        from chaos import scenarios as _scenarios

        if _scenarios["latency_spike"].active:
            extra = random.uniform(0.5, 2.0)
    except Exception:
        pass
    latency = random.uniform(0.05, 0.2) + extra
    time.sleep(latency)
    status = "200" if random.random() > 0.02 else "500"
    http_requests_total.labels(endpoint="/checkout", status=status, service=service).inc()
    http_request_latency_seconds.labels(endpoint="/checkout", service=service).observe(
        time.time() - start
    )
    if status == "200":
        orders_total.labels(service=service).inc()
    return {"order": "created"}


# Mount metrics at /metrics via prometheus_client ASGI app
metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)