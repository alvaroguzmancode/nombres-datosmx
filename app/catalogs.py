import csv
import math
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.schemas import ExtractedName


RESOURCES_DIR = Path(__file__).resolve().parents[1] / "resources"


@dataclass(frozen=True)
class CatalogEntry:
    value: str
    frequency: int


@dataclass(frozen=True)
class CatalogCandidate:
    result: ExtractedName
    confidence: float
    score: float


class NameCatalog:
    def __init__(self) -> None:
        self.names = _load_names()
        self.last_names = _load_last_names()
        self.max_name_weight = max((entry.frequency for entry in self.names.values()), default=1)
        self.max_last_name_weight = max(
            (entry.frequency for entry in self.last_names.values()),
            default=1,
        )

    def extract(self, full_name: str) -> CatalogCandidate | None:
        tokens = _split_name(full_name)
        if len(tokens) < 2:
            return None

        candidates: list[CatalogCandidate] = []
        for name_end in range(1, len(tokens)):
            for first_last_name_end in range(name_end + 1, len(tokens) + 1):
                name_tokens = tokens[:name_end]
                first_last_name_tokens = tokens[name_end:first_last_name_end]
                second_last_name_tokens = tokens[first_last_name_end:]

                if not first_last_name_tokens:
                    continue

                name_score = self._score_name(name_tokens)
                first_last_name_score = self._score_last_name(first_last_name_tokens)
                second_last_name_score = self._score_second_last_name(second_last_name_tokens)

                if name_score <= 0 or first_last_name_score <= 0 or second_last_name_score < 0:
                    continue

                score = name_score + first_last_name_score + second_last_name_score
                if second_last_name_tokens:
                    score += 0.4
                if _join_normalized(name_tokens) in self.names:
                    score += 0.5

                candidates.append(
                    CatalogCandidate(
                        result=ExtractedName(
                            nombre=" ".join(name_tokens),
                            primer_apellido=" ".join(first_last_name_tokens),
                            segundo_apellido=" ".join(second_last_name_tokens),
                        ),
                        confidence=self._confidence(score, bool(second_last_name_tokens)),
                        score=score,
                    )
                )

        if not candidates:
            return None

        candidates.sort(key=lambda candidate: candidate.score, reverse=True)
        best = candidates[0]
        if len(candidates) == 1:
            return best

        runner_up = candidates[1]
        margin = best.score - runner_up.score
        confidence = min(0.99, best.confidence + max(0.0, min(0.08, margin / 20)))
        return CatalogCandidate(result=best.result, confidence=confidence, score=best.score)

    def _score_name(self, tokens: list[str]) -> float:
        normalized = _join_normalized(tokens)
        exact = self.names.get(normalized)
        if exact:
            return 3.5 + _log_weight(exact.frequency, self.max_name_weight)

        token_scores = []
        for token in tokens:
            entry = self.names.get(_normalize(token))
            if not entry:
                return 0.0
            token_scores.append(1.4 + _log_weight(entry.frequency, self.max_name_weight))

        return sum(token_scores) / len(token_scores)

    def _score_last_name(self, tokens: list[str]) -> float:
        entry = self.last_names.get(_join_normalized(tokens))
        if not entry:
            return 0.0
        return 4.0 + _log_weight(entry.frequency, self.max_last_name_weight)

    def _score_second_last_name(self, tokens: list[str]) -> float:
        if not tokens:
            return 0.4
        return self._score_last_name(tokens)

    @staticmethod
    def _confidence(score: float, has_second_last_name: bool) -> float:
        baseline = 7.8 if has_second_last_name else 5.1
        confidence = 1 / (1 + math.exp(-(score - baseline) / 1.7))
        return round(max(0.0, min(0.99, confidence)), 4)


@lru_cache
def get_name_catalog() -> NameCatalog:
    return NameCatalog()


def _load_names() -> dict[str, CatalogEntry]:
    names: dict[str, CatalogEntry] = {}
    for file_name in ("hombres.csv", "mujeres.csv", "nombreshombre3.csv", "nombresmujer3.csv"):
        path = RESOURCES_DIR / file_name
        with path.open(newline="", encoding="latin-1") as csv_file:
            reader = csv.DictReader(csv_file)
            for row in reader:
                value = row.get("nombre") or row.get("NOMBRE")
                frequency = row.get("frec") or row.get("OCURRE") or "0"
                if not value:
                    continue
                _upsert_entry(names, value, int(float(frequency)))
    return names


def _load_last_names() -> dict[str, CatalogEntry]:
    last_names: dict[str, CatalogEntry] = {}
    path = RESOURCES_DIR / "apellidos.csv"
    with path.open(newline="", encoding="latin-1") as csv_file:
        reader = csv.DictReader(csv_file)
        for row in reader:
            value = row.get("apellido")
            if not value:
                continue
            frequency = int(float(row.get("frec_pri") or 0)) + int(float(row.get("frec_seg") or 0))
            _upsert_entry(last_names, value, frequency)
    return last_names


def _upsert_entry(entries: dict[str, CatalogEntry], value: str, frequency: int) -> None:
    normalized = _normalize(value)
    existing = entries.get(normalized)
    if existing:
        entries[normalized] = CatalogEntry(value=existing.value, frequency=existing.frequency + frequency)
        return
    entries[normalized] = CatalogEntry(value=value.strip(), frequency=frequency)


def _split_name(full_name: str) -> list[str]:
    return [token for token in full_name.strip().split() if token]


def _join_normalized(tokens: list[str]) -> str:
    return _normalize(" ".join(tokens))


def _normalize(value: str) -> str:
    without_accents = "".join(
        char
        for char in unicodedata.normalize("NFKD", value)
        if not unicodedata.combining(char)
    )
    return " ".join(without_accents.upper().strip().split())


def _log_weight(frequency: int, max_frequency: int) -> float:
    if frequency <= 0 or max_frequency <= 0:
        return 0.0
    return math.log1p(frequency) / math.log1p(max_frequency)
