from pydantic import BaseModel, Field


class ExtractNameRequest(BaseModel):
    full_name: str = Field(..., min_length=1, examples=["Juan Carlos Perez Lopez"])


class ExtractedName(BaseModel):
    nombre: str = Field(..., description="Nombre o nombres de pila")
    primer_apellido: str = Field(..., description="Primer apellido")
    segundo_apellido: str = Field(..., description="Segundo apellido")


class ExtractNameResponse(BaseModel):
    full_name: str
    result: ExtractedName
    confidence: float | None = Field(
        default=None,
        ge=0,
        le=1,
        description="Confianza estimada de la extraccion",
    )
    source: str = Field(
        default="nvidia",
        description="Origen de la extraccion: catalog, nvidia o catalog_low_confidence",
    )
