from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

import joblib
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field

from routing_model import predict_record


ROOT = Path(__file__).resolve().parent
MODEL_PATH = ROOT / "artifacts" / "routing-model.joblib"
INDEX_PATH = ROOT / "static" / "index.html"

model_bundle = None


@asynccontextmanager
async def lifespan(_: FastAPI):
    global model_bundle
    if MODEL_PATH.is_file():
        model_bundle = joblib.load(MODEL_PATH)
    yield


app = FastAPI(
    title="Kestrel Service Routing",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
    lifespan=lifespan,
)


class ServiceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    request_id: str | None = None
    created_at_ist: str | None = None
    channel: Literal["ivr", "chat", "whatsapp", "email"]
    product_family: str = Field(min_length=1, max_length=100)
    warranty_status: Literal["in_warranty", "shield", "out_of_warranty"]
    request_text: str = Field(min_length=1, max_length=5_000)
    source: Literal["crm", "legacy_zoho"] = "crm"


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(INDEX_PATH)


@app.post("/api/predict")
def predict(request: ServiceRequest) -> dict:
    if model_bundle is None:
        raise HTTPException(
            status_code=503,
            detail="Routing model is not trained. Run `python train_model.py` and restart the service.",
        )
    result = predict_record(
        model_bundle,
        request.model_dump(),
        model_bundle.get("team_handles", {}),
    )
    result["request_id"] = request.request_id
    return result


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=False)
