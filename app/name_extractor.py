import json
import logging
import re
from dataclasses import dataclass

from fastapi import HTTPException, status
from openai import OpenAI, OpenAIError
from pydantic import ValidationError

from app.catalogs import get_name_catalog
from app.config import Settings
from app.schemas import ExtractedName


logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
Eres un extractor de nombres para nombres hispanos/latinoamericanos.
Recibes un nombre completo y debes separar:
- nombre: nombre o nombres de pila
- primer_apellido: primer apellido
- segundo_apellido: segundo apellido

Reglas:
- Responde exclusivamente JSON valido, sin markdown.
- Usa exactamente estas llaves: nombre, primer_apellido, segundo_apellido.
- Conserva acentos, mayusculas/minusculas y particulas como "de", "del", "de la".
- Si no puedes determinar un campo, usa cadena vacia.
- No inventes apellidos.
""".strip()


@dataclass(frozen=True)
class ExtractionOutcome:
    result: ExtractedName
    confidence: float | None
    source: str


class NameExtractor:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client: OpenAI | None = None

    def extract(self, full_name: str) -> ExtractionOutcome:
        if self._settings.use_local_catalog:
            candidate = get_name_catalog().extract(full_name)
            if candidate and candidate.confidence >= self._settings.local_catalog_min_confidence:
                return ExtractionOutcome(
                    result=candidate.result,
                    confidence=candidate.confidence,
                    source="catalog",
                )

        result = self._extract_with_model(full_name)
        return ExtractionOutcome(result=result, confidence=None, source="nvidia")

    def _extract_with_model(self, full_name: str) -> ExtractedName:
        if not self._settings.nvidia_api_key:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Missing NVIDIA_API_KEY environment variable.",
            )

        if self._client is None:
            self._client = OpenAI(
                base_url=self._settings.nvidia_base_url,
                api_key=self._settings.nvidia_api_key,
                timeout=self._settings.openai_timeout_seconds,
            )

        try:
            response = self._client.chat.completions.create(
                model=self._settings.nvidia_model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": full_name.strip()},
                ],
                temperature=0,
                max_tokens=256,
            )
        except OpenAIError as exc:
            logger.exception("NVIDIA/OpenAI API error")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=(
                    f"NVIDIA/OpenAI API error using model "
                    f"{self._settings.nvidia_model!r} at "
                    f"{self._settings.nvidia_base_url!r}: {exc}"
                ),
            ) from exc

        content = response.choices[0].message.content
        if not content:
            logger.error("NVIDIA/OpenAI API returned an empty response")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="NVIDIA/OpenAI API returned an empty response.",
            )

        try:
            payload = _loads_json_object(content)
            return ExtractedName.model_validate(payload)
        except (json.JSONDecodeError, ValidationError) as exc:
            logger.exception("Invalid model payload: %s", content)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Model returned an invalid name extraction payload: {content}",
            ) from exc


def _loads_json_object(content: str) -> dict:
    cleaned = content.strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    fenced_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if fenced_match:
        return json.loads(fenced_match.group(1))

    object_match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if object_match:
        return json.loads(object_match.group(0))

    return json.loads(cleaned)
