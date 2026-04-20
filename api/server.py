# api/server.py — LegalGuard AI REST API
#
# Run with:
#     uvicorn api.server:app --host 0.0.0.0 --port 8000
#
# Endpoints:
#     GET  /                    → API info
#     GET  /health              → health check
#     GET  /regions             → list supported regions
#     POST /audit               → run full audit on a URL
#     GET  /docs                → Swagger UI (auto-generated)

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
import time

from inference.pipeline import generate_health_report
from data.regional_logic import REGION_NAMES, list_available_regions


app = FastAPI(
    title="LegalGuard AI API",
    description="REST API for hybrid AI + rule-based Terms & Conditions auditing",
    version="1.0.0",
)

# Permissive CORS for demo purposes (student project)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ═══════════════════════════════════════════════════════════
# MODELS
# ═══════════════════════════════════════════════════════════
class AuditRequest(BaseModel):
    url:    str = Field(..., description="Website URL to audit", example="https://www.netflix.com")
    region: str = Field("EU", description="Jurisdiction", example="EU")


class ClauseOut(BaseModel):
    text:            str
    category:        str
    confidence_tab:  str
    ai_risk:         str
    ai_confidence:   float
    override_reason: str
    matched_phrases: List[str]
    regulation:      str
    explanation:     str


class AuditResponse(BaseModel):
    url:             str
    policy_url:      Optional[str]
    region:          str
    language:        str
    was_translated:  bool
    grade:           str
    score:           float
    description:     str
    summary:         Dict[str, int]
    total_clauses:   int
    keyword_triggered:    int
    confidence_triggered: int
    clauses:         List[ClauseOut]
    elapsed_seconds: float


# ═══════════════════════════════════════════════════════════
# ENDPOINTS
# ═══════════════════════════════════════════════════════════
@app.get("/")
def root():
    return {
        "name":    "LegalGuard AI API",
        "version": "1.0.0",
        "description": "Hybrid AI + rule-based T&C auditor",
        "endpoints": {
            "GET  /":        "This info",
            "GET  /health":  "Health check",
            "GET  /regions": "List supported jurisdictions",
            "POST /audit":   "Run full audit on a URL",
            "GET  /docs":    "Interactive Swagger UI",
        },
    }


@app.get("/health")
def health():
    return {"status": "ok", "service": "legalguard-ai"}


@app.get("/regions")
def regions():
    """List all supported regions."""
    return {
        code: REGION_NAMES[code]
        for code in list_available_regions()
    }


@app.post("/audit", response_model=AuditResponse)
def audit(req: AuditRequest):
    """
    Run a full LegalGuard audit on the given URL.

    - **url**: Website URL (will auto-discover privacy policy)
    - **region**: One of EU, USA, UK, Canada, Brazil, India

    Returns the complete classification with score, clauses, and legal citations.
    """
    # Validate region
    if req.region not in list_available_regions():
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported region '{req.region}'. Must be one of: {list_available_regions()}",
        )

    start = time.time()
    try:
        report = generate_health_report(req.url, req.region)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Audit failed: {str(e)}")

    if "error" in report:
        raise HTTPException(status_code=422, detail=report["error"])

    # Build lean clause output (remove internal fields)
    clauses = [
        ClauseOut(
            text=c["text"],
            category=c["category"],
            confidence_tab=c["confidence_tab"],
            ai_risk=c["ai_risk"],
            ai_confidence=c["ai_confidence"],
            override_reason=c["override_reason"],
            matched_phrases=c.get("matched_phrases", []),
            regulation=c.get("regulation", ""),
            explanation=c.get("explanation", ""),
        )
        for c in report["flagged"]
    ]

    return AuditResponse(
        url=req.url,
        policy_url=report["policy_url"],
        region=req.region,
        language=report["lang_name"],
        was_translated=report["was_translated"],
        grade=report["score"]["grade"],
        score=report["score"]["score"],
        description=report["score"]["description"],
        summary=report["summary"],
        total_clauses=report["total_clauses"],
        keyword_triggered=report["keyword_triggered"],
        confidence_triggered=report["confidence_triggered"],
        clauses=clauses,
        elapsed_seconds=round(time.time() - start, 2),
    )


# ═══════════════════════════════════════════════════════════
# STARTUP / SHUTDOWN
# ═══════════════════════════════════════════════════════════
@app.on_event("startup")
def on_startup():
    print("\n" + "="*60)
    print("  ⚖️  LegalGuard AI API — ready")
    print("="*60)
    print("  Docs:   http://localhost:8000/docs")
    print("  Health: http://localhost:8000/health")
    print("="*60 + "\n")
