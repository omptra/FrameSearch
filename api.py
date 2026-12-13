"""Loopback-only demo. Request state stays on the client."""
import base64
from pathlib import Path
from typing import Annotated, Literal
from fastapi.middleware.cors import CORSMiddleware

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from catalogue import CSV
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from starlette.concurrency import run_in_threadpool

from engine import BY_ID, Mode, retrieve
from illustrations import illustration

app = FastAPI(title="FrameSearch")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5500", "http://localhost:5500"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
MAX_BYTES = 7_100_000


class SearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    turns: list[Annotated[str, Field(min_length=1, max_length=240)]] = Field(default_factory=list, max_length=12)
    mode: Mode = "auto"
    photo: str | None = None
    studio: bool = False
    shape: str = Field(default="", max_length=30)
    material: str = Field(default="", max_length=30)
    max_price: int | None = Field(default=None, ge=0, le=1000000)
    saved: list[Annotated[str, Field(max_length=64)]] | None = Field(default=None, max_length=10000)
    order: Literal["relevance", "low", "high", "light"] = "relevance"
    offset: int = Field(default=0, ge=0, le=10000)
    limit: int = Field(default=60, ge=1, le=100)


@app.post("/api/search")
async def search(request: Request):
    body = bytearray()
    async for block in request.stream():
        if len(body) + len(block) > MAX_BYTES:
            raise HTTPException(413, "Image too large. Choose a file under 5 MB.")
        body.extend(block)
    try:
        data = SearchRequest.model_validate_json(body)
        photo = base64.b64decode(data.photo, validate=True) if data.photo else None
        if photo and len(photo) > 5_000_000:
            raise HTTPException(413, "Choose a file under 5 MB.")
        result = await run_in_threadpool(retrieve, data.turns, data.mode, photo, data.studio)
        saved = set(data.saved) if data.saved is not None else None
        items = [p for p in result["items"]
                 if (not data.shape or p["shape"] == data.shape)
                 and (not data.material or p["material"] == data.material)
                 and (data.max_price is None or p["price_inr"] <= data.max_price)
                 and (saved is None or p["id"] in saved)]
        if data.order != "relevance":
            key = "weight_grams" if data.order == "light" else "price_inr"
            items.sort(key=lambda p: p[key], reverse=data.order == "high")
        result["total"] = len(items)
        result["items"] = items[data.offset:data.offset + data.limit]
        return result
    except ValidationError as error:
        raise HTTPException(422, "Check search mode and length. Reset after 12 turns.") from error
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    except (ImportError, FileNotFoundError) as error:
        raise HTTPException(503, "Install the optional models or select Keywords.") from error


@app.get("/studio.csv")
def download():
    return FileResponse(CSV, filename="framesearch-studio.csv", media_type="text/csv")


@app.get("/frames/{pid}.png")
def frame(pid: str):
    if pid not in BY_ID:
        raise HTTPException(404, "Unknown frame")
    return Response(illustration(BY_ID[pid]), media_type="image/png")


app.mount("/", StaticFiles(directory=Path(__file__).parent / "web", html=True))
