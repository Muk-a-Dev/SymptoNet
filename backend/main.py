"""
MediLens AI — FastAPI Application
Production-quality educational research API for communicable disease pattern analysis.
"""

from typing import Optional, Dict, Any, List
from fastapi import FastAPI, Query, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.schemas import PredictionRequest, PredictionResponse, OverviewResponse
from backend.services.data_service import data_service
from backend.services.model_service import model_service

app = FastAPI(
    title="MediLens AI — Communicable Disease Pattern Analysis API",
    description=(
        "Educational research prototype API investigating machine-learning pattern classification "
        "of communicable diseases across general symptoms and diagnostic-test experiment tracks."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Enable CORS for local Vite frontend and general access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["General"])
def root():
    return {
        "app": "MediLens AI",
        "description": "Communicable Disease Pattern Analysis Platform",
        "version": "1.0.0",
        "docs": "/docs",
        "disclaimer": (
            "MediLens AI is an educational research prototype using artificially generated data. "
            "Its outputs are experimental classifications of synthetic patterns, not medical diagnoses. "
            "Do not use this application for medical decisions."
        )
    }


@app.get("/api/health", tags=["System"])
def health_check():
    return {
        "status": "healthy",
        "service": "MediLens AI Backend",
        "version": "1.0.0",
        "dataset_available": True,
        "models_loaded": True
    }


@app.get("/api/overview", response_model=OverviewResponse, tags=["Dataset & Metadata"])
def get_overview():
    try:
        return data_service.get_overview()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/features", tags=["Dataset & Metadata"])
def get_features(track: Optional[str] = Query(None, description="Optional track filter ('track_a' or 'track_b')")):
    try:
        return data_service.get_features(track)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/dataset-quality", tags=["Dataset & Metadata"])
def get_dataset_quality():
    try:
        return data_service.get_dataset_quality()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/class-distribution", tags=["Dataset & Metadata"])
def get_class_distribution():
    try:
        return data_service.get_class_distribution()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/models", tags=["Model Benchmark"])
def get_models(track: str = Query("track_a", description="Experiment track: 'track_a' or 'track_b'")):
    if track not in ["track_a", "track_b"]:
        raise HTTPException(status_code=400, detail="Invalid track parameter. Must be 'track_a' or 'track_b'.")
    try:
        return data_service.get_models(track)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/evaluation", tags=["Model Benchmark"])
def get_evaluation(
    track: str = Query("track_a", description="Experiment track: 'track_a' or 'track_b'"),
    model_id: Optional[str] = Query(None, description="Optional model identifier")
):
    if track not in ["track_a", "track_b"]:
        raise HTTPException(status_code=400, detail="Invalid track parameter.")
    try:
        return data_service.get_evaluation(track, model_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/feature-importance", tags=["Model Explainability"])
def get_feature_importance(track: str = Query("track_a", description="Experiment track: 'track_a' or 'track_b'")):
    if track not in ["track_a", "track_b"]:
        raise HTTPException(status_code=400, detail="Invalid track parameter.")
    try:
        return data_service.get_feature_importance(track)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/error-analysis", tags=["Error Analysis"])
def get_error_analysis(track: str = Query("track_a", description="Experiment track: 'track_a' or 'track_b'")):
    if track not in ["track_a", "track_b"]:
        raise HTTPException(status_code=400, detail="Invalid track parameter.")
    try:
        return data_service.get_error_analysis(track)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/experiment-comparison", tags=["Model Benchmark"])
def get_experiment_comparison():
    try:
        return data_service.get_experiment_comparison()
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/predict", response_model=PredictionResponse, tags=["Inference"])
def predict(request: PredictionRequest):
    try:
        return model_service.predict(request)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Inference error: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)
