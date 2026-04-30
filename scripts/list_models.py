import sys
from pathlib import Path

from openai import OpenAI

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import get_settings


def main() -> None:
    settings = get_settings()
    if not settings.nvidia_api_key:
        raise SystemExit("Missing NVIDIA_API_KEY environment variable.")

    client = OpenAI(
        base_url=settings.nvidia_base_url,
        api_key=settings.nvidia_api_key,
        timeout=settings.openai_timeout_seconds,
    )

    models = client.models.list()
    for model in models.data:
        print(model.id)


if __name__ == "__main__":
    main()
