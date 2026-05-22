from datetime import UTC, datetime, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy import case, desc, func
from sqlalchemy.orm import Session

from app import models
from app.db import get_db
from app.schemas import MetricsSummary

router = APIRouter(prefix="/api/metrics", tags=["metrics"])


@router.get("/summary", response_model=MetricsSummary)
def summary(db: Session = Depends(get_db)):
    now = datetime.now(UTC)
    rows = db.query(models.InferenceLog).all()
    latencies = sorted([row.latency_ms for row in rows if row.latency_ms is not None])
    p95 = None
    if latencies:
        idx = max(0, min(len(latencies) - 1, int(len(latencies) * 0.95) - 1))
        p95 = float(latencies[idx])
    return MetricsSummary(
        total_requests=len(rows),
        successes=sum(1 for row in rows if row.status == "success"),
        errors=sum(1 for row in rows if row.status == "error"),
        cancelled=sum(1 for row in rows if row.status == "cancelled"),
        average_latency_ms=float(sum(latencies) / len(latencies)) if latencies else None,
        p95_latency_ms=p95,
        total_tokens=sum(row.total_tokens or 0 for row in rows),
        requests_last_hour=sum(1 for row in rows if row.created_at and row.created_at >= now - timedelta(hours=1)),
    )


@router.get("/timeseries")
def timeseries(db: Session = Depends(get_db)):
    bucket = func.date_trunc("minute", models.InferenceLog.created_at).label("bucket")
    rows = (
        db.query(
            bucket,
            func.count(models.InferenceLog.id).label("requests"),
            func.avg(models.InferenceLog.latency_ms).label("avg_latency_ms"),
            func.sum(case((models.InferenceLog.status == "error", 1), else_=0)).label("errors"),
            func.sum(func.coalesce(models.InferenceLog.total_tokens, 0)).label("tokens"),
        )
        .group_by(bucket)
        .order_by(desc(bucket))
        .limit(120)
        .all()
    )
    return [
        {
            "bucket": row.bucket.isoformat() if row.bucket else None,
            "requests": row.requests,
            "avg_latency_ms": float(row.avg_latency_ms or 0),
            "errors": int(row.errors or 0),
            "tokens": int(row.tokens or 0),
        }
        for row in reversed(rows)
    ]


@router.get("/models")
def models_breakdown(db: Session = Depends(get_db)):
    rows = (
        db.query(
            models.InferenceLog.provider,
            models.InferenceLog.model,
            func.count(models.InferenceLog.id).label("requests"),
            func.avg(models.InferenceLog.latency_ms).label("avg_latency_ms"),
            func.sum(case((models.InferenceLog.status == "error", 1), else_=0)).label("errors"),
        )
        .group_by(models.InferenceLog.provider, models.InferenceLog.model)
        .order_by(desc("requests"))
        .all()
    )
    return [
        {
            "provider": row.provider,
            "model": row.model,
            "requests": row.requests,
            "avg_latency_ms": float(row.avg_latency_ms or 0),
            "errors": int(row.errors or 0),
        }
        for row in rows
    ]
