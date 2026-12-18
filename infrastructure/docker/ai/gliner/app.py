# infrastructure/docker/ai/gliner/app.py
import os
from typing import List, Dict, Any
from fastapi import FastAPI
from pydantic import BaseModel
from gliner import GLiNER

app = FastAPI(title="MARCUS GLiNER NER Service")

MODEL_ID = os.getenv("GLINER_MODEL_ID", "urchade/gliner_multi-v2.1")
MODEL_REVISION = os.getenv("GLINER_MODEL_REVISION", "main")
model = GLiNER.from_pretrained(MODEL_ID, revision=MODEL_REVISION)


class ExtractRequest(BaseModel):
    text: str
    labels: List[str]
    threshold: float = 0.35


@app.get("/health")
def health() -> Dict[str, str]:
    return {
        "status": "ok",
        "model": MODEL_ID,
        "revision": MODEL_REVISION,
    }


@app.post("/extract")
def extract_entities(payload: ExtractRequest) -> Dict[str, Any]:
    if not payload.text.strip() or not payload.labels:
        return {"entities": []}

    raw_entities = model.predict_entities(
        payload.text,
        payload.labels,
        threshold=payload.threshold,
    )
    entities = [
        {
            "text": ent["text"],
            "label": ent["label"],
            "score": round(float(ent["score"]), 4),
        }
        for ent in raw_entities
    ]
    return {"entities": entities}