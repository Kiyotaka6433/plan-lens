from __future__ import annotations
from fastapi import APIRouter, HTTPException
from app.models import ExplainRequest, ExplainAnalysisResult
from app.services.parser import ExplainParserService

router = APIRouter(prefix="/api/v1", tags=["EXPLAIN Engine"])
parser_service = ExplainParserService()

@router.get("/health")
def health_check():
    return {"status": "healthy", "service": "PlanLens Diagnostic Engine", "version": "1.0.0"}

@router.post("/explain", response_model=ExplainAnalysisResult)
def analyze_explain_plan(payload: ExplainRequest):
    """
    Parse PostgreSQL EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) output.
    Returns normalized DAG nodes/edges, row skew metrics, and index recommendations.
    """
    try:
        result = parser_service.parse(payload.explain_json, raw_sql=payload.sql_query or "")
        return result
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to parse EXPLAIN payload: {str(exc)}")
