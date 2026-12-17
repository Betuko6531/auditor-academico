from __future__ import annotations

import re
import asyncio
from typing import List, Tuple

from backend.modelos import (
    SolicitudAuditoria, ReporteAuditoria, HallazgoFactual, EstadoHallazgo,
)
from backend.motor_fuentes import verificar_cita_crossref, buscar_en_openalex

RE_DOI = re.compile(r"10\.\d{4,9}/[-._;()/:A-Za-z0-9]+")
RE_URL = re.compile(r"https?://[^\s\)\]>\"]+")
RE_AUTOR_ANIO = re.compile(
    r"\(([A-ZÁÉÍÓÚÑ][A-Za-záéíóúñ\-]+"
    r"(?:\s+(?:et\s+al\.|y\s+[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+))?,\s*(?:19|20)\d{2}[a-z]?)\)"
)
RE_ORACION = re.compile(r"[^.!?]+[.!?]")
RE_NUM_LISTA = re.compile(r"^\s*\d+[\.\)]\s", re.MULTILINE)

PLANTILLAS_IA = [
    "en conclusión", "es importante destacar", "por otro lado", "en resumen",
    "cabe mencionar", "cabe destacar", "es fundamental", "es crucial",
    "en la actualidad", "hoy en día", "sin duda", "en definitiva",
    "vale la pena", "resulta pertinente", "es menester",
]
ABSOLUTOS = [
    "siempre", "nunca", "todos", "ninguno", "ninguna", "obviamente",
    "evidentemente", "sin lugar a dudas", "indudablemente", "por supuesto",
]


def extraer_referencias(texto: str) -> List[Tuple[str, str]]:
    hallazgos, vistos = [], set()
    for m in RE_DOI.finditer(texto):
        doi = m.group(0).rstrip(".,;)")
        if doi not in vistos:
            vistos.add(doi)
            hallazgos.append(("DOI", doi))
    for m in RE_URL.finditer(texto):
        url = m.group(0).rstrip(".,;)>")
        if "doi.org" in url or url in vistos:
            continue
        vistos.add(url)
        hallazgos.append(("URL", url))
    for m in RE_AUTOR_ANIO.finditer(texto):
        cita = m.group(1)
        if cita not in vistos:
            vistos.add(cita)
            hallazgos.append(("cita autor-año", cita))
    return hallazgos


async def _verificar(tipo: str, cita: str) -> HallazgoFactual:
    try:
        if tipo == "DOI":
            res = await verificar_cita_crossref(cita)
            if res and res.get("doi"):
                return HallazgoFactual(
                    ubicacion="cuerpo del texto", texto=cita,
                    estado=EstadoHallazgo.VERIFICADA, fuente_real=res.get("titulo"),
                    motivo=f"DOI confirmado en CrossRef ({res.get('anio') or 's/f'}): {res.get('url')}",
                )
            return HallazgoFactual(
                ubicacion="cuerpo del texto", texto=cita,
                estado=EstadoHallazgo.ALUCINACION, fuente_real=None,
                motivo="DOI no encontrado en CrossRef. Posible referencia fabricada.",
            )
        if tipo == "URL":
            return HallazgoFactual(
                ubicacion="cuerpo del texto", texto=cita,
                estado=EstadoHallazgo.DUDOSA, fuente_real=None,
                motivo="URL no verificada automáticamente. Revisar manualmente.",
            )
        res = await buscar_en_openalex(cita)
        if res:
            top = res[0]
            return HallazgoFactual(
                ubicacion="cuerpo del texto", texto=cita,
                estado=EstadoHallazgo.VERIFICADA, fuente_real=top.get("titulo"),
                motivo=f"Coincidencia en OpenAlex: {top.get('doi') or 'sin DOI'}",
            )
        return HallazgoFactual(
            ubicacion="cuerpo del texto", texto=cita,
            estado=EstadoHallazgo.DUDOSA, fuente_real=None,
            motivo="Sin coincidencia clara en OpenAlex. Puede ser real (mal citada) o inventada.",
        )
    except Exception as e:
        return HallazgoFactual(
            ubicacion="cuerpo del texto", texto=cita,
            estado=EstadoHallazgo.DUDOSA, fuente_real=None,
            motivo=f"Error de verificación: {type(e).__name__}",
        )


def detectar_sesgos(texto: str) -> list[dict]:
    sesgos, tl = [], texto.lower()
    for termino in ABSOLUTOS:
        if re.search(rf"\b{termino}\b", tl):
            sesgos.append({
                "tipo": "lenguaje absoluto", "evidencia": termino,
                "sugerencia": f"Reemplaza '{termino}' por una formulación graduada.",
            })
            break
    if tl.count("pero") + tl.count("sin embargo") + tl.count("no obstante") < 1 and len(texto) > 800:
        sesgos.append({
            "tipo": "argumento unilateral",
            "evidencia": "texto sin concesiones ni contraargumentos",
            "sugerencia": "Añade al menos una objeción o límite a tu tesis principal.",
        })
    autores = set(re.findall(r"([A-ZÁÉÍÓÚÑ][a-záéíóúñ]+),\s*(?:19|20)\d{2}", texto))
    if len(autores) == 1 and texto.count("(") > 3:
        sesgos.append({
            "tipo": "fuente única",
            "evidencia": f"todas las citas apuntan a {next(iter(autores))}",
            "sugerencia": "Diversifica las fuentes.",
        })
    if texto.count("!") >= 3:
        sesgos.append({
            "tipo": "carga emocional", "evidencia": f"{texto.count('!')} exclamaciones",
            "sugerencia": "Reduce las exclamaciones; el registro académico tiende a la sobriedad.",
        })
    return sesgos


def estimar_ia(texto: str) -> Tuple[float, List[str]]:
    señales, tl = [], texto.lower()
    oraciones = [o for o in RE_ORACION.findall(texto) if o.strip()]
    plantillas_hits = sum(1 for p in PLANTILLAS_IA if p in tl)
    if plantillas_hits >= 3:
        señales.append(f"{plantillas_hits} frases plantilla típicas de IA")
    if oraciones:
        longitudes = [len(o.split()) for o in oraciones]
        promedio = sum(longitudes) / len(longitudes)
        varianza = sum((l - promedio) ** 2 for l in longitudes) / len(longitudes)
        if varianza < 6 and promedio > 12:
            señales.append(f"oraciones muy uniformes (varianza {varianza:.1f})")
    if texto.count("—") >= 3:
        señales.append(f"{texto.count('—')} guiones largos, rasgo frecuente en salida de modelos")
    if len(RE_NUM_LISTA.findall(texto)) >= 5:
        señales.append("abuso de listas numeradas")
    conectores = len(re.findall(
        r"\b(?:adicionalmente|asimismo|en consecuencia|por consiguiente|en tal sentido)\b", tl
    ))
    if conectores >= 4:
        señales.append(f"{conectores} conectores formales repetidos")
    score = min(100.0, plantillas_hits * 8 + len(señales) * 12)
    return score, señales


def calcular_satisfaccion(texto, ver, dud, alu, total) -> dict:
    tl = texto.lower()
    puntos = 0
    if any(k in tl for k in ["introducción", "introduccion"]):
        puntos += 30
    if any(k in tl for k in ["conclusión", "conclusiones"]):
        puntos += 30
    if any(k in tl for k in ["metodología", "metodologia", "método", "metodo", "desarrollo"]):
        puntos += 20
    if len(texto) > 1500:
        puntos += 20
    estructura = min(100.0, float(puntos))
    respaldo = (ver / total * 100) if total else 0.0
    ia_score, _ = estimar_ia(texto)
    originalidad = max(0.0, 100.0 - ia_score)
    oraciones = [o for o in RE_ORACION.findall(texto) if o.strip()]
    if oraciones:
        prom = sum(len(o.split()) for o in oraciones) / len(oraciones)
        claridad = 85.0 if 10 <= prom <= 25 else (60.0 if prom < 10 else 55.0)
    else:
        claridad = 0.0
    return {
        "estructura": round(estructura, 1),
        "respaldo_factual": round(respaldo, 1),
        "originalidad": round(originalidad, 1),
        "claridad": round(claridad, 1),
        "global": round((estructura + respaldo + originalidad + claridad) / 4, 1),
    }


def construir_explicacion(pct_aluc, pct_ia, señales, ver, dud, alu, total, tiene_historial) -> str:
    partes = []
    if total == 0:
        partes.append("El texto no contiene citas reconocibles (DOI, URL o formato autor-año). "
                      "Esto no es concluyente sobre fabricación, pero limita la verificación.")
    else:
        pct = f"{pct_aluc:.1f}%" if pct_aluc is not None else "n/d"
        partes.append(
            f"Se extrajeron {total} referencias: {ver} verificadas en CrossRef/OpenAlex, "
            f"{dud} dudosas y {alu} con indicios de fabricación. Porcentaje de alucinación: {pct}."
        )
    if señales:
        partes.append(f"Señales estilísticas compatibles con IA ({pct_ia:.0f}%): "
                      + "; ".join(señales) + ". Es orientativo, no veredicto.")
    else:
        partes.append(f"No se detectaron señales estilísticas fuertes de IA ({pct_ia:.0f}%).")
    if not tiene_historial:
        partes.append("No se proporcionó historial previo, por lo que no se comparó consistencia de voz.")
    return " ".join(partes)


def generar_acciones(hallazgos, sesgos, pct_ia, marco) -> list[str]:
    acciones = []
    alu = [h for h in hallazgos if h.estado == EstadoHallazgo.ALUCINACION]
    dud = [h for h in hallazgos if h.estado == EstadoHallazgo.DUDOSA]
    if alu:
        acciones.append(f"Elimina o reemplaza {len(alu)} referencia(s) con DOI no verificable en CrossRef.")
    if dud:
        acciones.append(f"Revisa manualmente {len(dud)} cita(s) marcadas como dudosas.")
    if sesgos:
        acciones.append("Revisa los sesgos señalados y añade matices o contraargumentos.")
    if pct_ia >= 40:
        acciones.append("Reescribe secciones con lenguaje plantilla; añade ejemplos concretos y voz propia.")
    if marco.genero == "investigacion":
        acciones.append("Verifica que existan secciones de metodología, resultados y discusión.")
    elif marco.genero == "ensayo":
        acciones.append("Verifica que exista una tesis clara y al menos un contraargumento atendido.")
    elif marco.genero == "autoevaluacion":
        acciones.append("Verifica que haya evidencias concretas de aprendizaje, no solo afirmaciones.")
    acciones.append("Comprueba que cada cita del cuerpo aparezca en la lista de referencias y viceversa.")
    return acciones


async def auditar(solicitud: SolicitudAuditoria) -> ReporteAuditoria:
    texto = solicitud.texto
    marco = solicitud.marco_rector
    candidatos = extraer_referencias(texto)[:15]
    hallazgos = await asyncio.gather(*[_verificar(t, c) for t, c in candidatos]) if candidatos else []

    ver = sum(1 for h in hallazgos if h.estado == EstadoHallazgo.VERIFICADA)
    dud = sum(1 for h in hallazgos if h.estado == EstadoHallazgo.DUDOSA)
    alu = sum(1 for h in hallazgos if h.estado == EstadoHallazgo.ALUCINACION)
    total = len(hallazgos)
    pct_aluc = (alu / total * 100) if total else None

    sesgos = detectar_sesgos(texto)
    pct_ia, señales = estimar_ia(texto)
    satisfaccion = calcular_satisfaccion(texto, ver, dud, alu, total)
    explicacion = construir_explicacion(
        pct_aluc, pct_ia, señales, ver, dud, alu, total,
        bool(marco.historial_previo and marco.historial_previo.strip()),
    )
    acciones = generar_acciones(hallazgos, sesgos, pct_ia, marco)

    return ReporteAuditoria(
        marco_rector=marco,
        satisfaccion_academica=satisfaccion,
        porcentaje_alucinacion=round(pct_aluc, 1) if pct_aluc is not None else None,
        porcentaje_ia_orientativo=f"{pct_ia:.0f}% (heurística estilística, no es veredicto)",
        detalle_factual=hallazgos,
        sesgos_detectados=sesgos,
        explicacion_mecanica=explicacion,
        acciones_antes_de_entregar=acciones,
    )