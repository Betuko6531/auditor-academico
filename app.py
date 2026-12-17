from __future__ import annotations

import os
import sys
import threading
import time
import webbrowser
from pathlib import Path

import httpx
import uvicorn
import webview
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.modelos import SolicitudAuditoria, ReporteAuditoria
from backend.motor_auditoria import auditar


def _resource_path(relative: str) -> Path:
    if hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / relative
    return Path(__file__).resolve().parent / relative


UI_DIR = _resource_path("ui")
PORT = int(os.environ.get("AUDITOR_PORT", "8765"))

api = FastAPI(title="Auditor Académico Crítico", version="1.0.0")
api.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
)


@api.post("/api/auditar", response_model=ReporteAuditoria)
async def endpoint_auditar(solicitud: SolicitudAuditoria) -> ReporteAuditoria:
    try:
        return await auditar(solicitud)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"{type(e).__name__}: {e}")


@api.get("/api/salud")
async def salud():
    return {"ok": True, "version": "1.0.0"}


api.mount("/", StaticFiles(directory=str(UI_DIR), html=True), name="ui")


def _iniciar_servidor() -> None:
    try:
        uvicorn.run(api, host="127.0.0.1", port=PORT, log_level="warning")
    except OSError as e:
        print(f"Puerto {PORT} ocupado: {e}")


def _esperar_servidor(timeout: float = 15.0) -> bool:
    inicio = time.time()
    while time.time() - inicio < timeout:
        try:
            r = httpx.get(f"http://127.0.0.1:{PORT}/api/salud", timeout=1.0)
            if r.status_code == 200:
                return True
        except httpx.HTTPError:
            time.sleep(0.2)
    return False


def main() -> None:
    threading.Thread(target=_iniciar_servidor, daemon=True).start()
    url = f"http://127.0.0.1:{PORT}"
    if not _esperar_servidor():
        print("Servidor no respondio a tiempo.")
    try:
        webview.create_window(
            "Auditor Academico Critico", url, width=1200, height=820,
        )
        webview.start()
    except Exception as e:
        print(f"webview fallo ({e}). Abriendo en navegador.")
        webbrowser.open(url)
        try:
            input("Presiona Enter para salir... ")
        except EOFError:
            pass


if __name__ == "__main__":
    main()
    