import streamlit as st
import json, urllib.request, urllib.parse
from datetime import datetime, timedelta
from fpdf import FPDF

st.set_page_config(page_title="Mi Condominio Digital", page_icon="🏙️", layout="centered")
SUPABASE_URL = "https://" + "atlyxdywhmrvlaihjyfj" + ".supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImF0bHl4ZHl3aG1ydmxhaWhqeWZqIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTU5OTYxNzMsImV4cCI6MjExMTU3MjE3M30.680mx_Ki-3SkQfIr389V8PGO7-N1wHI7UivzV_leS2k"
CLAVE_PROVEEDOR = "CONDOMINIO_VE_2026_JRUIZ"

def supa(ep, method="GET", data=None, prefer=None):
    url = f"{SUPABASE_URL}/rest/v1/{ep}"
    h = {"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}", "Content-Type": "application/json"}
    if prefer: h["Prefer"] = prefer
    req = urllib.request.Request(url, data=json.dumps(data).encode("utf-8") if data is not None else None, headers=h, method=method)
    with urllib.request.urlopen(req, timeout=15) as r:
        raw = r.read().decode("utf-8")
        return json.loads(raw) if raw else []

def pdf_solvencia(d):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(0, 12, str(d.get("condominio", "")).encode("latin-1", "replace").decode("latin-1"), ln=True, align="C")
    pdf.cell(0, 10, "CONSTANCIA DE SOLVENCIA", ln=True, align="C")
    pdf.ln(8)
    pdf.set_font("Helvetica", "", 12)
    txt = f"Se hace constar que el inmueble {d.get('codigo')} ({d.get('propietario')}) se encuentra SOLVENTE al {datetime.now().strftime('%d/%m/%Y')} con saldo $ 0,00."
    pdf.multi_cell(0, 8, txt.encode("latin-1", "replace").decode("latin-1"))
    out = pdf.output()
    return bytes(out) if isinstance(out, (bytes, bytearray)) else out.encode("latin-1")

def pdf_recibo(condo, rif, cod, prop, rec, fecha, ref, monto):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 12, f"{condo} ({rif})".encode("latin-1", "replace").decode("latin-1"), ln=True, align="C")
    pdf.set_font("Helvetica", "", 12)
    pdf.cell(0, 9, f"Recibo: {rec} | Fecha: {fecha} | Ref: {ref}", ln=True)
    pdf.cell(0, 9, f"Inmueble: {cod} | Propietario: {str(prop).encode('latin-1', 'replace').decode('latin-1')}", ln=True)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 12, f"MONTO PAGADO: {monto}", ln=True)
    out = pdf.output()
    return bytes(out) if isinstance(out, (bytes, bytearray)) else out.encode("latin-1")

for k in ("rol", "inm", "adm"):
    if k not in st.session_state: st.session_state[k] = None

st.title("🏙️ Mi Condominio Digital")
st.caption("Saldos, pagos, administración y solvencias en un clic")

if st.session_state.rol is None:
    rol = st.radio("Perfil de acceso:", ["🏠 Propietario", "🏢 Junta / Administración", "🛡️ Proveedor SaaS"], horizontal=True)
    condos = [c for c in supa("licencias_condominios?estado=eq.ACTIVO&order=nombre.asc") if c.get("rif")]
    if rol == "🏠 Propietario":
        opc = {f"{c['nombre']} ({c['rif']})": c['rif'] for c in condos}
        rif = opc[st.selectbox("Condominio", list(opc.keys()))] if opc else st.text_input("RIF / ID Condominio").strip().upper()
        cod = st.text_input("Código Inmueble (Ej: 24-B)").strip().upper()
        pin = st.text_input("PIN Personal", type="password").strip()
        if st.button("INGRESAR", type="primary", use_container_width=True):
            res = supa(f"inmuebles_nube?rif=eq.{urllib.parse.quote(rif)}&codigo=eq.{urllib.parse.quote(cod)}")
            if not res: st.error("Inmueble no encontrado.")
            elif pin != str(res[0].get("pin") or "1234"): st.error("PIN incorrecto.")
            else:
                st.session_state.inm = res[0]
                st.session_state.rol = "prop"
                st.rerun()
    elif rol == "🏢 Junta / Administración":
        opc = {f"{c['nombre']} ({c['rif']})": c for c in condos}
        sel = opc[st.selectbox("Condominio", list(opc.keys()))] if opc else None
        clv = st.text_input("Clave de Administración", type="password").strip()
        if st.button("ENTRAR COMO ADMINISTRACIÓN", type="primary", use_container_width=True):
            if sel and clv == str(sel.get("clave_admin") or "admin1234"):
                st.session_state.adm = sel
                st.session_state.rol = "admin"
                st.rerun()
            else: st.error("Clave incorrecta.")
    else:
        clv_p = st.text_input("Clave Maestra Proveedor SaaS", type="password").strip()
        if st.button("ENTRAR AL PANEL MAESTRO", type="primary", use_container_width=True):
            if clv_p == CLAVE_PROVEEDOR:
                st.session_state.rol = "prov"
                st.rerun()
            else: st.error("Clave maestra incorrecta.")
elif st.session_state.rol == "prop":
    d = st.session_state.inm
    rif_q = urllib.parse.quote(d["rif"])
    cod_q = urllib.parse.quote(d["codigo"])
    if st.button("🚪 Cerrar Sesión", use_container_width=True):
        st.session_state.rol = None
        st.rerun()
    st.subheader(f"🏠 {d.get('condominio')} - Inmueble {d.get('codigo')}")
    t1, t2, t3, t4, t5 = st.tabs(["💰 Saldo", "🧾 Pagos", "📊 Gastos", "📢 Avisos", "🔐 PIN"])
    with t1:
        st.metric("Deuda Actual ($)", f"$ {float(d.get('deuda_usd', 0)):,.2f}", f"Bs. {float(d.get('deuda_bs', 0)):,.2f}")
        if float(d.get("deuda_usd", 0)) <= 0.01:
            st.success("✅ INMUEBLE SOLVENTE")
            st.download_button("📄 Descargar Constancia de Solvencia (PDF)", data=pdf_solvencia(d), file_name=f"Solvencia_{d['codigo']}.pdf", mime="application/pdf", type="primary", use_container_width=True)
        with st.form("f_rep", clear_on_submit=True):
            cta = st.selectbox("Cuenta", ["Banco Condominio (Bs.)", "Caja Chica (Bs.)", "Divisas ($)"])
            mto = st.number_input("Monto", min_value=0.01, step=1.0)
            ref = st.text_input("Referencia").strip()
            if st.form_submit_button("Reportar Pago", type="primary", use_container_width=True) and ref:
                supa("pagos_reportados_nube", "POST", {"rif": d["rif"], "fecha": datetime.now().strftime("%d/%m/%Y"), "inmueble": d["codigo"], "cuenta": cta, "monto": mto, "referencia": ref, "estado": "En Revision"})
                st.success("✅ Reporte enviado a revisión.")
    with t2:
        for i, m in enumerate(supa(f"movimientos_nube?rif=eq.{rif_q}&inmueble=eq.{cod_q}&tipo=eq.Ingreso&order=id.desc")):
            st.write(f"Recibo **{m.get('nro_recibo')}** | {m.get('fecha')} | Ref: `{m.get('referencia')}` | **{m.get('monto_txt')}**")
            st.download_button(f"Descargar PDF #{m.get('nro_recibo')}", data=pdf_recibo(d.get("condominio"), d.get("rif"), d.get("codigo"), d.get("propietario"), m.get("nro_recibo"), m.get("fecha"), m.get("referencia"), m.get("monto_txt")), file_name=f"Recibo_{i}.pdf", mime="application/pdf", key=f"p_{i}")
    with t3:
        for g in supa(f"movimientos_nube?rif=eq.{rif_q}&tipo=eq.Egreso&order=id.desc&limit=20"):
            st.write(f"**{g.get('categoria')}** — {g.get('descripcion')} ({g.get('fecha')}) | **{g.get('monto_txt')}**")
    with t4:
        for a in supa(f"avisos_nube?rif=eq.{rif_q}&order=id.desc&limit=15"):
            st.info(f"**{a.get('titulo')}** ({a.get('fecha')})\n\n{a.get('mensaje')}")
    with t5:
        with st.form("f_pn", clear_on_submit=True):
            np = st.text_input("Nuevo PIN", type="password").strip()
            if st.form_submit_button("Guardar PIN", type="primary") and len(np) >= 4:
                supa(f"inmuebles_nube?rif=eq.{rif_q}&codigo=eq.{cod_q}", "PATCH", {"pin": np})
                st.success("✅ PIN actualizado.")

elif st.session_state.rol == "admin":
    adm = st.session_state.adm
    rif_a = adm["rif"]
    rif_q = urllib.parse.quote(rif_a)
    if st.button("🚪 Salir de Administración", use_container_width=True):
        st.session_state.rol = None
        st.rerun()
    st.subheader(f"🏢 Junta: {adm.get('nombre')} ({rif_a})")
    a1, a2, a3, a4 = st.tabs(["✅ Pagos Web", "🏘️ Inmuebles", "💸 Gastos", "📢 Avisos"])
    with a1:
        reps = supa(f"pagos_reportados_nube?rif=eq.{rif_q}&estado=eq.En%20Revision&order=id.desc")
        if not reps: st.info("No hay pagos pendientes.")
        for r in reps:
            with st.container(border=True):
                st.write(f"Inmueble **{r.get('inmueble')}** | Monto: **{r.get('monto')}** | Ref: `{r.get('referencia')}`")
                if st.button("✅ Aprobar Pago", key=f"ok_{r['id']}", type="primary"):
                    supa(f"pagos_reportados_nube?id=eq.{r['id']}", "PATCH", {"estado": "Aprobado"})
                    st.success("Aprobado.")
                    st.rerun()
    with a2:
        with st.form("f_inm", clear_on_submit=True):
            ci = st.text_input("Código Inmueble").strip().upper()
            pi = st.text_input("Propietario").strip()
            du = st.number_input("Deuda ($)", min_value=0.0, step=1.0)
            tb = st.number_input("Tasa BCV", min_value=1.0, value=930.0)
            if st.form_submit_button("Guardar Inmueble", type="primary") and ci and pi:
                supa("inmuebles_nube", "POST", [{"rif": rif_a, "condominio": adm.get("nombre"), "codigo": ci, "propietario": pi, "deuda_usd": du, "deuda_bs": round(du*tb, 2), "tasa_bcv": tb, "pin": "1234"}], prefer="resolution=merge-duplicates")
                st.success("Guardado.")
                st.rerun()
        for it in supa(f"inmuebles_nube?rif=eq.{rif_q}&order=codigo.asc"):
            st.write(f"**{it.get('codigo')}** — {it.get('propietario')} | Debe: **$ {float(it.get('deuda_usd', 0)):,.2f}**")
    with a3:
        with st.form("f_gs", clear_on_submit=True):
            ct = st.text_input("Categoría").strip()
            ds = st.text_input("Descripción").strip()
            mt = st.text_input("Monto (Ej: Bs. 5.000,00)").strip()
            if st.form_submit_button("Publicar Gasto", type="primary") and ct and mt:
                supa("movimientos_nube", "POST", {"rif": rif_a, "fecha": datetime.now().strftime("%d/%m/%Y"), "tipo": "Egreso", "categoria": ct, "descripcion": ds, "monto_txt": mt, "referencia": "S/R", "inmueble": "GENERAL", "nro_recibo": "-"})
                st.success("Publicado.")
    with a4:
        with st.form("f_av", clear_on_submit=True):
            tt = st.text_input("Título").strip()
            ms = st.text_area("Mensaje").strip()
            if st.form_submit_button("Enviar Aviso", type="primary") and tt and ms:
                supa("avisos_nube", "POST", {"rif": rif_a, "fecha": datetime.now().strftime("%d/%m/%Y"), "titulo": tt, "mensaje": ms, "urgente": 0})
                st.success("Enviado.")

elif st.session_state.rol == "prov":
    if st.button("🚪 Salir del Panel Maestro", use_container_width=True):
        st.session_state.rol = None
        st.rerun()
    st.subheader("🛡️ Panel Maestro Proveedor SaaS")
    with st.form("f_prv", clear_on_submit=True):
        nr = st.text_input("RIF, Cédula o Código").strip().upper()
        nn = st.text_input("Nombre del Condominio").strip()
        nv = st.text_input("Vence", value=(datetime.now() + timedelta(days=365)).strftime("%d/%m/%Y")).strip()
        nc = st.text_input("Clave Junta", value="admin1234").strip()
        if st.form_submit_button("Crear / Activar Condominio", type="primary") and nr and nn:
            supa("licencias_condominios", "POST", [{"rif": nr, "nombre": nn, "estado": "ACTIVO", "vence": nv, "clave_admin": nc}], prefer="resolution=merge-duplicates")
            st.success("Condominio creado.")
            st.rerun()
    if "msg_prov" in st.session_state and st.session_state.msg_prov:
        st.warning(st.session_state.msg_prov)
        st.session_state.msg_prov = None

    for c in supa("licencias_condominios?order=nombre.asc"):
        rf = c.get("rif", "")
        nm = c.get("nombre", "")
        st.write(f"**{nm}** (`{rf}`) — **{c.get('estado')}** (Vence: {c.get('vence')})")
        c1, c2 = st.columns(2)
        if c1.button("✅ Activar", key=f"a_{rf}", use_container_width=True):
            supa(f"licencias_condominios?rif=eq.{urllib.parse.quote(rf)}", "PATCH", {"estado": "ACTIVO"})
            st.session_state.msg_prov = f"✅ El condominio {nm} ({rf}) fue ACTIVADO."
            st.rerun()
        if c2.button("⛔ Pausar Servicio", key=f"s_{rf}", use_container_width=True):
            supa(f"licencias_condominios?rif=eq.{urllib.parse.quote(rf)}", "PATCH", {"estado": "SUSPENDIDO"})
            st.session_state.msg_prov = f"⛔ El condominio {nm} ({rf}) fue SUSPENDIDO."
            st.rerun()





