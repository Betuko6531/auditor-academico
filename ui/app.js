const $ = (id) => document.getElementById(id);

$("btn-auditar").addEventListener("click", async () => {
  const texto = $("texto").value.trim();
  if (texto.length < 50) { setEstado("El texto debe tener al menos 50 caracteres.", "err"); return; }
  const payload = {
    marco_rector: {
      carrera: $("carrera").value.trim() || "—",
      materia: $("materia").value.trim() || "—",
      titulo: $("titulo").value.trim() || "—",
      genero: $("genero").value,
      historial_previo: $("historial").value.trim() || null,
    },
    texto,
  };
  $("btn-auditar").disabled = true;
  setEstado("Auditando…", "");
  try {
    const res = await fetch("/api/auditar", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail || "Error desconocido");
    }
    renderReporte(await res.json());
    setEstado("Listo.", "");
  } catch (e) {
    setEstado(`Error: ${e.message}`, "err");
  } finally {
    $("btn-auditar").disabled = false;
  }
});

function setEstado(msg, cls) { const el = $("estado"); el.textContent = msg; el.className = cls; }

function renderReporte(r) {
  $("panel-resultado").hidden = false;
  const s = r.satisfaccion_academica;
  const clsf = (v) => (v >= 70 ? "ok" : v >= 40 ? "warn" : "err");
  const ver = r.detalle_factual.filter(h => h.estado === "verificada").length;
  const dud = r.detalle_factual.filter(h => h.estado === "dudosa").length;
  const alu = r.detalle_factual.filter(h => h.estado === "alucinacion").length;

  let html = `<div>
    <span class="metrica ${ver ? "ok" : ""}">✓ ${ver} verificadas</span>
    <span class="metrica ${dud ? "warn" : ""}">? ${dud} dudosas</span>
    <span class="metrica ${alu ? "err" : ""}">✗ ${alu} alucinaciones</span>
    <span class="metrica">🤖 ${escapeHtml(r.porcentaje_ia_orientativo)}</span>
  </div><div class="barras">`;
  for (const [k, v] of Object.entries(s)) {
    html += `<div class="barra">
      <span>${k.replace("_", " ")}</span>
      <div class="track"><div class="fill" style="width:${v}%;background:var(--${clsf(v)})"></div></div>
      <span>${v}</span>
    </div>`;
  }
  html += `</div>`;
  if (r.detalle_factual.length) {
    html += `<h3>Citas (${r.detalle_factual.length})</h3>`;
    for (const h of r.detalle_factual) {
      html += `<div class="hallazgo ${h.estado}">
        <div class="cita">${escapeHtml(h.texto)}</div>
        <div class="motivo"><strong>${h.estado}</strong> · ${escapeHtml(h.motivo)}${h.fuente_real ? ` · fuente: ${escapeHtml(h.fuente_real)}` : ""}</div>
      </div>`;
    }
  } else {
    html += `<p>No se encontraron citas verificables (DOI, URLs o autor-año).</p>`;
  }
  if (r.sesgos_detectados.length) {
    html += `<h3>Sesgos detectados</h3>`;
    for (const b of r.sesgos_detectados) {
      html += `<div class="hallazgo dudosa">
        <div><strong>${escapeHtml(b.tipo)}</strong> · ${escapeHtml(b.evidencia)}</div>
        <div class="motivo">${escapeHtml(b.sugerencia)}</div>
      </div>`;
    }
  }
  html += `<h3>Explicación mecánica</h3><p>${escapeHtml(r.explicacion_mecanica)}</p>`;
  html += `<h3>Acciones antes de entregar</h3><ul>`;
  for (const a of r.acciones_antes_de_entregar) html += `<li>${escapeHtml(a)}</li>`;
  html += `</ul>`;
  $("reporte").innerHTML = html;
}

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, (m) => ({ "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;" }[m]));
}