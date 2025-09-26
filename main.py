import logging
import time
from typing import Any, Dict, Optional

from fastapi import FastAPI, Request, HTTPException
from pydantic import BaseModel

# -----------------------------
# ЛОГИРОВАНИЕ В КОНСОЛЬ
# -----------------------------
logger = logging.getLogger("app")
logger.setLevel(logging.INFO)

_console = logging.StreamHandler()
_console.setLevel(logging.INFO)
_console.setFormatter(logging.Formatter(
    "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
))
logger.addHandler(_console)

# Снижаем трескотню uvicorn.access, чтобы не дублить наши логи
logging.getLogger("uvicorn.access").setLevel(logging.WARNING)

app = FastAPI(title="Logs Mini Backend", version="1.0.0")


# -----------------------------
# МИДДЛВАР ДЛЯ ЛОГОВ ЗАПРОС/ОТВЕТ
# -----------------------------
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()

    # читаем тело запроса (безопасно для FastAPI)
    try:
        raw_body = await request.body()
        body_preview = raw_body.decode("utf-8", errors="ignore")[:500] if raw_body else ""
    except Exception:
        body_preview = "<failed to read body>"

    logger.info(
        "REQ %s %s | query=%s | body=%s",
        request.method,
        request.url.path,
        dict(request.query_params),
        body_preview
    )

    try:
        response = await call_next(request)
    except Exception:
        # Протоколируем стек
        logger.exception("Unhandled error while processing request")
        raise

    duration_ms = (time.perf_counter() - start) * 1000.0
    logger.info(
        "RES %s %s | status=%s | duration_ms=%.2f",
        request.method,
        request.url.path,
        response.status_code,
        duration_ms
    )
    return response


# -----------------------------
# СХЕМЫ ДАННЫХ
# -----------------------------
class EchoIn(BaseModel):
    payload: Optional[Dict[str, Any]] = None


class ProcessIn(BaseModel):
    # размерность для демонстрации вложенных циклов
    n: int = 10_000
    # можно выключить медленную версию, если n очень большой
    run_naive: bool = True


# -----------------------------
# ЭНДПОИНТЫ
# -----------------------------

@app.get("/fail")
def fail():
    return 1 / 0

@app.get("/ping")
def ping():
    logger.info("Ping endpoint called")
    return {"status": "ok"}

@app.post("/echo")
def echo(data: EchoIn):
    logger.info("Echo endpoint received payload keys=%s",
                list((data.payload or {}).keys()))
    return {"received": data.payload}

@app.post("/process")
def process(data: ProcessIn):
    """
    Мини-проект: сравниваем наивный O(n^2) подсчёт суммы i*j и оптимизированный вариант.

    Наивно: sum_{i=0..n-1} sum_{j=0..n-1} i*j
    Оптимизация: (sum_i i) * (sum_j j) = S^2, где S = n(n-1)/2
    """
    n = data.n
    if n < 0:
        raise HTTPException(status_code=400, detail="n must be >= 0")

    logger.info("Process started | n=%s | run_naive=%s", n, data.run_naive)

    # Оптимизированная формула
    t0 = time.perf_counter()
    S = n * (n - 1) // 2
    optimized = S * S
    t_opt = (time.perf_counter() - t0) * 1000.0
    logger.info("Optimized computed | result=%s | time_ms=%.2f", optimized, t_opt)

    # Наивный подсчёт (для демонстрации вложенных циклов)
    naive = None
    t_naive = None
    if data.run_naive:
        # чтобы случайно не уронить машину,
        # ограничим наивный подход разумным порогом
        if n > 20_000:
            logger.warning("n=%s слишком велик для наивного O(n^2). Пропускаем.", n)
        else:
            t1 = time.perf_counter()
            total = 0
            # намеренно два вложенных цикла
            for i in range(n):
                # мини-оптимизация: вынесем i за внутренний цикл
                ii = i
                for j in range(n):
                    total += ii * j
            naive = total
            t_naive = (time.perf_counter() - t1) * 1000.0
            logger.info("Naive computed | result=%s | time_ms=%.2f", naive, t_naive)

            # проверим корректность
            if naive != optimized:
                logger.error("Mismatch! naive=%s optimized=%s", naive, optimized)
                raise HTTPException(status_code=500, detail="Results mismatch")

    logger.info("Process finished | n=%s", n)
    return {
        "n": n,
        "optimized_result": optimized,
        "optimized_time_ms": round(t_opt, 2),
        "naive_result": naive,
        "naive_time_ms": round(t_naive, 2) if t_naive is not None else None,
    }
