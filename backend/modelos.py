from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum


class Genero(str, Enum):
    AUTOEVALUACION = "autoevaluacion"
    ENSAYO = "ensayo"
    INVESTIGACION = "investigacion"
    PROYECTO = "proyecto"


class EstadoHallazgo(str, Enum):
    VERIFICADA = "verificada"
    DUDOSA = "dudosa"
    ALUCINACION = "alucinacion"


class MarcoRector(BaseModel):
    carrera: str
    materia: str
    titulo: str
    genero: Genero
    historial_previo: Optional[str] = None


class SolicitudAuditoria(BaseModel):
    marco_rector: MarcoRector
    texto: str = Field(..., min_length=50)


class HallazgoFactual(BaseModel):
    ubicacion: str
    texto: str
    estado: EstadoHallazgo
    fuente_real: Optional[str] = None
    motivo: str


class ReporteAuditoria(BaseModel):
    marco_rector: MarcoRector
    satisfaccion_academica: dict
    porcentaje_alucinacion: Optional[float]
    porcentaje_ia_orientativo: str
    detalle_factual: list[HallazgoFactual]
    sesgos_detectados: list[dict]
    explicacion_mecanica: str
    acciones_antes_de_entregar: list[str]