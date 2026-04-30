# Name Extractor Microservice

Servicio FastAPI que recibe un nombre completo y lo separa en:

- `nombre`
- `primer_apellido`
- `segundo_apellido`

Usa el SDK `openai` apuntando a NVIDIA NIM.

Antes de llamar a NVIDIA, el servicio intenta resolver el nombre con los CSV en
`resources/`. Si encuentra una separacion con confianza suficiente, responde
localmente con `source: "catalog"`. Si el caso es ambiguo, usa NVIDIA como
fallback.

## Instalacion

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edita `.env` y coloca tu `NVIDIA_API_KEY`.

Variables utiles:

```bash
NVIDIA_MODEL=meta/llama-3.3-70b-instruct
USE_LOCAL_CATALOG=true
LOCAL_CATALOG_MIN_CONFIDENCE=0.82
```

## Ejecutar

```bash
./run.sh
```

## Revisar modelos disponibles en NVIDIA

Si NVIDIA responde `404 page not found`, normalmente el modelo configurado en `NVIDIA_MODEL`
no esta disponible para tu API key o no existe en `integrate.api.nvidia.com`.

```bash
./.venv/bin/python scripts/list_models.py
```

## Probar

```bash
curl -X POST http://localhost:8000/extract-name \
  -H "Content-Type: application/json" \
  -d '{"full_name":"Juan Carlos Perez Lopez"}'
```

Respuesta esperada:

```json
{
  "full_name": "Juan Carlos Perez Lopez",
  "result": {
    "nombre": "Juan Carlos",
    "primer_apellido": "Perez",
    "segundo_apellido": "Lopez"
  },
  "confidence": 0.99,
  "source": "catalog"
}
```

Documentacion interactiva:

```text
http://localhost:8000/docs
```
