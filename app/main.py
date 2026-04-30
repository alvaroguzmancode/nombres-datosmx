from fastapi import Depends, FastAPI

from app.config import Settings, get_settings
from app.name_extractor import NameExtractor
from app.schemas import ExtractNameRequest, ExtractNameResponse

app = FastAPI(
    title="Name Extractor Microservice",
    version="0.1.0",
    description="Separates a full name into first name, first last name, and second last name.",
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/extract-name", response_model=ExtractNameResponse)
def extract_name(
    request: ExtractNameRequest,
    settings: Settings = Depends(get_settings),
) -> ExtractNameResponse:
    extractor = NameExtractor(settings)
    outcome = extractor.extract(request.full_name)
    return ExtractNameResponse(
        full_name=request.full_name,
        result=outcome.result,
        confidence=outcome.confidence,
        source=outcome.source,
    )
