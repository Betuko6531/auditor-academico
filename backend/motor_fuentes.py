from __future__ import annotations

import asyncio
import httpx

USER_AGENT = "AuditorAcademico/1.0 (mailto:auditor@example.org)"
MAILTO = "auditor@example.org"
TIMEOUT = httpx.Timeout(12.0, connect=5.0)


async def _get_json(url: str, params: dict) -> dict | None:
    headers = {"User-Agent": USER_AGENT}
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT, headers=headers) as client:
            r = await client.get(url, params=params)
            if r.status_code == 429:
                await asyncio.sleep(1.2)
                r = await client.get(url, params=params)
            r.raise_for_status()
            return r.json()
    except (httpx.HTTPError, ValueError):
        return None


async def verificar_cita_crossref(titulo_o_doi: str) -> dict | None:
    params = {"query.bibliographic": titulo_o_doi, "rows": 1, "mailto": MAILTO}
    data = await _get_json("https://api.crossref.org/works", params)
    if not data:
        return None
    items = data.get("message", {}).get("items", [])
    if not items:
        return None
    top = items[0]
    anio = None
    try:
        anio = (top.get("issued", {}).get("date-parts") or [[None]])[0][0]
    except (IndexError, TypeError):
        pass
    return {
        "titulo": (top.get("title") or [""])[0],
        "doi": top.get("DOI"),
        "url": top.get("URL"),
        "anio": anio,
    }


async def buscar_en_openalex(consulta: str) -> list[dict]:
    params = {"search": consulta, "per-page": 3, "mailto": MAILTO}
    data = await _get_json("https://api.openalex.org/works", params)
    if not data:
        return []
    return [
        {"titulo": w.get("title"), "anio": w.get("publication_year"), "doi": w.get("doi")}
        for w in data.get("results", [])
    ]