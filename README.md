# nombres-datosmx

Servicio FastAPI para separar nombres completos mexicanos y latinoamericanos en:

- nombre(s) de pila
- primer apellido
- segundo apellido

Construido con patrones del catálogo de nombres de DataMX/datos.gob.mx. Maneja
nombres compuestos devocionales como `María de la Luz`, `José de Jesús` y
`Juan de Dios`; apellidos con partículas como `de la Rosa`, `del Toro` y
`de los Santos`; y combinaciones complejas frecuentes en México.

Usa catálogos CSV locales de nombres y apellidos para resolver casos claros con
baja latencia. Cuando la separación es ambigua, usa el SDK `openai` apuntando a
NVIDIA NIM como fallback.

Los CSV viven en `resources/` y se cargan en memoria al arrancar el servicio; no
requieren conversión a binario para este tamaño de datos.

## Fuentes de datos

Los catálogos incluidos en `resources/` provienen de DataMX:

- [Nombres más comunes en México](https://datamx.io/dataset/nombres-mas-comunes-en-mexico)
- [Muestra de Nombres y Apellidos Comunes en México](https://datamx.io/dataset/muestra-de-nombres-y-apellidos-comunes-en-mexico)

Ambos datasets se publican en DataMX con licencia
[Creative Commons CCZero](https://www.opendefinition.org/licenses/cc-zero). La
fuente original indicada por DataMX es el Registro de Personal Federalizado de la
SEP. Los datos son muestras y pueden contener ruido, por lo que la separación se
expone con un valor de `confidence`.

## Instalacion

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edita `.env` y coloca tu `NVIDIA_API_KEY`. El archivo `.env` está ignorado por
git; para repositorios públicos solo debe subirse `.env.example`.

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
