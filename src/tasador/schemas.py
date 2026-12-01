"""Esquemas Pydantic de entrada y salida de la API de tasación."""

import re
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class PropertyInput(BaseModel):
    """Características tabulares de la vivienda introducidas por el usuario."""

    municipio: str = Field(
        default="Madrid",
        min_length=2,
        max_length=100,
        description="Municipio de la Comunidad de Madrid",
    )
    barrio: str = Field(..., min_length=2, max_length=100, description="Distrito o municipio")
    micro_barrio: str | None = Field(
        default=None,
        max_length=100,
        description="Barrio específico dentro de Madrid capital (ej. Recoletos, Goya)",
    )
    tipo_vivienda: Literal["Piso", "Ático", "Dúplex", "Casa o chalet"] = Field(
        default="Piso",
        description="Tipología del inmueble",
    )
    metros_cuadrados: float = Field(..., ge=15.0, le=1000.0, description="Superficie útil/construida en m²")
    habitaciones: int = Field(..., ge=0, le=15, description="Número de dormitorios (0 = estudio)")
    banos: int = Field(default=1, ge=1, le=10, description="Número de baños")
    planta: int = Field(default=1, ge=0, le=40, description="Planta (0 = bajo)")
    ascensor: bool = Field(default=True, description="Dispone de ascensor")
    exterior: bool = Field(default=True, description="Vivienda exterior")
    terraza: bool = Field(default=False, description="Dispone de terraza o balcón amplio")
    garaje: bool = Field(default=False, description="Incluye plaza de garaje")
    aire_acondicionado: bool = Field(default=False, description="Dispone de aire acondicionado")
    trastero: bool = Field(default=False, description="Incluye trastero")
    urbanizacion: bool = Field(
        default=False,
        description="Vivienda en urbanización cerrada con zonas comunes",
    )
    piscina: bool = Field(
        default=False,
        description="Dispone de piscina comunitaria o privada",
    )
    metros_parcela: float = Field(
        default=0.0,
        ge=0.0,
        le=10000.0,
        description="Superficie de parcela o jardín en m² (solo chalets)",
    )
    detalles_adicionales: str | None = Field(
        default=None,
        max_length=300,
        description="Notas adicionales libres sobre la vivienda (máx. 300 caracteres)",
    )

    @field_validator("detalles_adicionales")
    @classmethod
    def clean_detalles_adicionales(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = " ".join(str(value).strip().split())
        return cleaned or None

    @model_validator(mode="after")
    def enforce_property_type_rules(self) -> "PropertyInput":
        """Aplica reglas de coherencia por tipología (chalet vs pisos) y extras."""
        if self.tipo_vivienda == "Casa o chalet":
            self.planta = 0
            self.ascensor = False
            self.exterior = True
        else:
            self.metros_parcela = 0.0
            if not self.urbanizacion:
                self.piscina = False
        return self

    @field_validator("municipio")
    @classmethod
    def clean_municipio(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 2:
            raise ValueError("El nombre del municipio debe tener al menos 2 caracteres.")
        return cleaned

    @field_validator("barrio")
    @classmethod
    def clean_barrio(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 2:
            raise ValueError("El nombre del barrio debe tener al menos 2 caracteres.")
        return cleaned

    @field_validator("micro_barrio")
    @classmethod
    def clean_micro_barrio(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = " ".join(value.strip().split())
        if not cleaned or cleaned == "__distrito__":
            return None
        return cleaned


class TabularFactor(BaseModel):
    """Contribución local estimada de una variable sobre el precio base ML."""

    factor: str
    impacto_eur: int
    impacto_pct: float


class ComparableProperty(BaseModel):
    """Testigo real anonimizado procedente del dataset de mercado."""

    distrito: str
    micro_barrio: str | None = None
    tipo_vivienda: str
    metros_cuadrados: int
    habitaciones: int
    banos: int
    planta: int
    ascensor: bool
    exterior: bool
    estado: str = Field(
        default="Buen estado",
        description="Estado real del testigo en el dataset (Obra nueva, Buen estado o A reformar)",
    )
    precio_estimado: int
    precio_m2: int
    similitud_pct: int


class NeighborMunicipality(BaseModel):
    """Municipio vecino de referencia cuando el inmueble está fuera de Madrid capital."""

    municipio: str
    comarca: str
    mediana_m2: int
    distancia_km: float
    diferencia_pct: float


class VisionAssessment(BaseModel):
    """Resultado estructurado del análisis visual sobre las fotografías."""

    reforma: int = Field(..., ge=1, le=10, description="Estado de conservación y reforma (1-10)")
    luminosidad: int = Field(..., ge=1, le=10, description="Luminosidad natural percibida (1-10)")
    calidades: int = Field(..., ge=1, le=10, description="Calidad de acabados y materiales (1-10)")
    estado_general: str = Field(..., description="Etiqueta resumida del estado del inmueble")
    puntos_fuertes: list[str] = Field(default_factory=list)
    puntos_mejora: list[str] = Field(default_factory=list)
    justificacion: str = Field(..., description="Explicación breve del ajuste aplicado")
    mode: Literal["openrouter", "gemini", "openai", "anthropic", "demo"] = Field(
        ...,
        description="Motor utilizado para analizar las fotos",
    )
    model_used: str = Field(..., description="Identificador del modelo o heurística aplicada")
    warning: str | None = Field(default=None, description="Aviso si hubo degradación a modo demo")


class ValuationBreakdown(BaseModel):
    """Desglose transparente desde el precio base ML hasta el rango final."""

    precio_base: int
    precio_m2_base: int
    score_visual_ponderado: float
    ajuste_visual_pct: float
    ajuste_visual_eur: int
    precio_ajustado: int
    rango_min: int
    rango_max: int
    precio_m2_estimado: int
    precio_m2_rango_min: int
    precio_m2_rango_max: int
    banda_incertidumbre_pct: float
    mediana_barrio_m2: int | None = None
    comparativa_barrio_pct: float | None = None
    factor_actualizacion_mercado: float = 1.0
    nivel_confianza: Literal["alta", "media", "orientativa"] = "alta"
    modo_estimacion: Literal["modelo_directo", "hibrido_municipal"] = "modelo_directo"
    nota_cobertura: str | None = None
    factores_precio_base: list[TabularFactor] = Field(default_factory=list)


class AppraisalResponse(BaseModel):
    """Respuesta completa del endpoint de tasación multimodal."""

    propiedad: PropertyInput
    valoracion: ValuationBreakdown
    analisis_visual: VisionAssessment
    fotos_analizadas: int
    modelo_tabular: dict[str, Any]
    comparables: list[ComparableProperty] = Field(default_factory=list)
    municipios_vecinos: list[NeighborMunicipality] = Field(default_factory=list)


class EmailReportRequest(BaseModel):
    """Petición para enviar el informe de tasación por correo electrónico."""

    email: str = Field(..., min_length=5, max_length=254)
    nombre: str | None = Field(default=None, max_length=120)
    direccion: str | None = Field(default=None, max_length=200)
    appraisal: AppraisalResponse

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        cleaned = value.strip()
        if not _EMAIL_RE.match(cleaned):
            raise ValueError("Introduce un correo electrónico válido.")
        return cleaned

    @field_validator("nombre", "direccion")
    @classmethod
    def clean_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = " ".join(value.strip().split())
        return cleaned or None


class EmailReportResponse(BaseModel):
    """Respuesta tras enviar el informe de tasación por correo."""

    status: Literal["sent"] = "sent"
    provider: str
    recipient: str
