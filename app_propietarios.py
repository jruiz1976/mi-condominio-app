import streamlit as st
import json
import urllib.request
import urllib.parse
from datetime import datetime, timedelta
from fpdf import FPDF

st.set_page_config(
    page_title="Mi Condominio Digital",
    page_icon="🏙️",
    layout="centered",
    initial_sidebar_state="collapsed"
)

SUPABASE_URL = "https://" + "atlyxdywhmrvlaihjyfj" + ".supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImF0bHl4ZHl3aG1ydmxhaWhqeWZqIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTU5OTYxNzMsImV4cCI6MjExMTU3MjE3M30.680mx_Ki-3SkQfIr389V8PGO7-N1wHI7UivzV_leS2k"
CLAVE_PROVEEDOR_SAAS = "CONDOMINIO_VE_2026_JRUIZ"

st.markdown("""
<style>
    
    html, body, [class*="css"] { font-family: 'Plus Jakarta Sans', sans-serif !important; }
    .stApp, [data-testid="stAppViewContainer"] {
        background: linear-gradient(180deg, #E0E7FF 0%, #F8FAFC 38%, #F1F5F9 100%) !important;
    }
    [data-testid="stHeader"] { background: transparent !important; }
    .block-container { max-width: 560px; padding-top: 1.6rem; padding-bottom: 3rem; }
    .header-box {
        background: linear-gradient(135deg, #0F172A 0%, #1D4ED8 50%, #06B6D4 100%);
        color: #FFFFFF !important; padding: 22px 18px; border-radius: 22px;
        text-align: center; margin-bottom: 18px;
        box-shadow: 0 12px 28px rgba(29, 78, 216, 0.25);
    }
    .header-box * { color: #FFFFFF !important; }
    [data-testid="stVerticalBlockBorderWrapper"] {
        background: #FFFFFF !important; border-radius: 20px !important;
        border: 1px solid #E2E8F0 !important; padding: 10px !important;
        box-shadow: 0 8px 22px rgba(15, 23, 42, 0.05) !important;
    }
    .card-saldo {
        background: #FFFFFF; padding: 20px; border-radius: 18px;
        border: 1px solid #E2E8F0; box-shadow: 0 8px 20px rgba(15, 23, 42, 0.05); margin-bottom: 14px;
    }
    .card-item {
        background: #FFFFFF; padding: 14px; border-radius: 14px;
        border: 1px solid #E2E8F0; box-shadow: 0 4px 10px rgba(15, 23, 42, 0.04); margin-bottom: 10px;
    }
    .card-pm {
        background: linear-gradient(135deg, #EFF6FF 0%, #DBEAFE 100%);
        padding: 15px; border-radius: 14px; border-left: 5px solid #1D4ED8; margin-top: 12px;
    }
    .badge-solvente {
        background: #10B981; color: #FFFFFF !important; padding: 4px 12px;
        border-radius: 999px; font-size: 11px; font-weight: 700;
    }
    .badge-deuda {
        background: #EF4444; color: #FFFFFF !important; padding: 4px 12px;
        border-radius: 999px; font-size: 11px; font-weight: 700;
    }
    div.stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #1D4ED8 0%, #1E40AF 100%) !important;
        color: #FFFFFF !important; border: none !important;
        border-radius: 12px !important; font-weight: 700 !important; height: 46px !important;
    }
    div.stButton > button[kind="primary"] * { color: #FFFFFF !important; }
    div.stButton > button[kind="secondary"] {
        background: #FFFFFF !important; color: #1E3A8A !important;
        border: 1px solid #CBD5E1 !important; border-radius: 12px !important; height: 42px !important;
    }
</style>
""", unsafe_allow_html=True)

def supa_request(endpoint, method="GET", data=None, prefer=None):
    url = f"{SUPABASE_URL}/rest/v1/{endpoint}"
    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json"
    }
    if prefer:
        headers["Prefer"] = prefer
    body = json.dumps(data).encode("utf-8") if data is not None else None
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=15) as resp:
        raw = resp.read().decode("utf-8")
        try:
            return json.loads(raw) if raw else []
        except Exception:
            return []

def listar_condominios(solo_activos=True):
    q = "licencias_condominios?estado=eq.ACTIVO&order=nombre.asc" if solo_activos else "licencias_condominios?order=nombre.asc"
    return supa_request(q, "GET")

def referencia_ya_existe(rif, referencia):
    rif_q = urllib.parse.quote(rif.strip().upper())
    ref_q = urllib.parse.quote(referencia.strip())
    if supa_request(f"pagos_reportados_nube?rif=eq.{rif_q}&referencia=eq.{ref_q}&select=id", "GET"):
        return True
    if supa_request(f"movimientos_nube?rif=eq.{rif_q}&referencia=eq.{ref_q}&select=id", "GET"):
        return True
    return False

def obtener_datos_inmueble(rif_condo, codigo_inmueble):
    rif_q = urllib.parse.quote(rif_condo.strip().upper())
    lic = supa_request(f"licencias_condominios?rif=eq.{rif_q}", "GET")
    if not lic or lic[0].get("estado") != "ACTIVO":
        return {"existe": False, "suspendido": True}
    cod_q = urllib.parse.quote(codigo_inmueble.strip().upper())
    res_inm = supa_request(f"inmuebles_nube?rif=eq.{rif_q}&codigo=eq.{cod_q}", "GET")
    if not res_inm:
        return {"existe": False}
    inm = res_inm[0]
    cod_real = inm.get("codigo", codigo_inmueble.upper())

    lista_pagos = []
    for r in supa_request(f"pagos_reportados_nube?rif=eq.{rif_q}&inmueble=eq.{cod_q}&order=id.desc", "GET"):
        simb = "$" if "$" in (r.get("cuenta") or "") else "Bs."
        est = r.get("estado", "En Revision")
        if est != "Aprobado":
            lista_pagos.append({
                "fecha": r.get("fecha", "-"),
                "monto": f"{simb} {float(r.get('monto', 0)):,.2f}",
                "ref": r.get("referencia", "S/R"),
                "recibo": "Pendiente",
                "estado": est
            })

    for m in supa_request(f"movimientos_nube?rif=eq.{rif_q}&inmueble=eq.{cod_q}&tipo=eq.Ingreso&order=id.desc", "GET"):
        lista_pagos.append({
            "fecha": m.get("fecha", "-"),
            "monto": m.get("monto_txt", "Bs. 0,00"),
            "ref": m.get("referencia", "S/R"),
            "recibo": m.get("nro_recibo", "-"),
            "estado": "Aprobado"
        })

    lista_gastos = [{
        "fecha": g.get("fecha", "-"),
        "cat": g.get("categoria", "Gasto"),
        "desc": g.get("descripcion", ""),
        "monto": g.get("monto_txt", "Bs. 0,00")
    } for g in supa_request(f"movimientos_nube?rif=eq.{rif_q}&tipo=eq.Egreso&order=id.desc&limit=20", "GET")]

    lista_avisos = [{
        "fecha": a.get("fecha", "-"),
        "titulo": a.get("titulo", ""),
        "mensaje": a.get("mensaje", ""),
        "urgente": a.get("urgente", 0)
    } for a in supa_request(f"avisos_nube?rif=eq.{rif_q}&order=id.desc&limit=15", "GET")]

    return {
        "existe": True, "codigo": cod_real,
        "propietario": inm.get("propietario", "Propietario"),
        "condominio": inm.get("condominio", lic[0].get("nombre", "Mi Condominio")),
        "rif": inm.get("rif", rif_condo.upper()),
        "banco_pm": inm.get("banco_pm") or "Banco de Venezuela (0102)",
        "tel_pm": inm.get("tel_pm") or "0414-0000000",
        "pin": str(inm.get("pin") or "1234"),
        "tasa": float(inm.get("tasa_bcv", 45.0)),
        "deuda_usd": float(inm.get("deuda_usd", 0.0)),
        "deuda_bs": float(inm.get("deuda_bs", 0.0)),
        "pagos": lista_pagos, "gastos": lista_gastos, "avisos": lista_avisos
    }

def generar_pdf_solvencia(datos):
    condo = str(datos.get("condominio", "CONDOMINIO"))
    rif = str(datos.get("rif", ""))
    cod = str(datos.get("codigo", ""))
    prop = str(datos.get("propietario", ""))
    emision = datetime.now().strftime("%d/%m/%Y %H:%M")
    pdf = FPDF()
    pdf.add_page()
    pdf.set_fill_color(26, 35, 126)
    pdf.rect(0, 0, 210, 34, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 12, condo.encode("latin-1", "replace").decode("latin-1"), ln=True, align="C")
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 8, f"ID / RIF: {rif}  |  JUNTA DE CONDOMINIO", ln=True, align="C")
    pdf.ln(18)
    pdf.set_text_color(26, 35, 126)
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(0, 10, "CONSTANCIA DE SOLVENCIA ADMINISTRATIVA", ln=True, align="C")
    pdf.ln(10)
    pdf.set_text_color(30, 30, 30)
    pdf.set_font("Helvetica", "", 12)
    cuerpo = f"Por medio de la presente, la Administracion de {condo} ({rif}) hace constar que el inmueble {cod}, a nombre de {prop}, se encuentra a la fecha ({emision}) SOLVENTE en sus cuotas de condominio, con saldo $ 0,00 (Bs. 0,00)."
    pdf.multi_cell(0, 8, cuerpo.encode("latin-1", "replace").decode("latin-1"))
    pdf.ln(10)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(46, 125, 50)
    pdf.cell(0, 10, "ESTADO VERIFICADO: SOLVENTE", ln=True, align="C")
    raw = pdf.output()
    return bytes(raw) if isinstance(raw, (bytes, bytearray)) else raw.encode("latin-1")

def generar_pdf_recibo(condo, rif, cod, prop, recibo, fecha, ref, monto, estado):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_fill_color(26, 35, 126)
    pdf.rect(0, 0, 210, 32, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 12, str(condo).encode("latin-1", "replace").decode("latin-1"), ln=True, align="C")
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 8, f"ID / RIF: {rif} | COMPROBANTE DE PAGO", ln=True, align="C")
    pdf.ln(14)
    pdf.set_text_color(30, 30, 30)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 9, f"Recibo Nro: {recibo}   |   Fecha: {fecha}", ln=True)
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 8, f"Inmueble: {cod}", ln=True)
    pdf.cell(0, 8, f"Propietario: {str(prop).encode('latin-1', 'replace').decode('latin-1')}", ln=True)
    pdf.cell(0, 8, f"Referencia: {ref}   |   Estado: {estado}", ln=True)
    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 14)
    pdf.set_text_color(46, 125, 50)
    pdf.cell(0, 12, f"MONTO PAGADO: {monto}", ln=True)
    raw = pdf.output()
    return bytes(raw) if isinstance(raw, (bytes, bytearray)) else raw.encode("latin-1")

for k, v in [("rol_activo", None), ("datos_inmueble", None), ("admin_condo", None)]:
    if k not in st.session_state:
        st.session_state[k] = v

def recargar_prop():
    d = st.session_state.datos_inmueble
    if d:
        st.session_state.datos_inmueble = obtener_datos_inmueble(d["rif"], d["codigo"])

if st.session_state.rol_activo is None:
    st.title("🏙️ Mi Condominio Digital")
    st.caption("Saldos, pagos, administración y solvencias en un clic")

    with st.container(border=True):
        rol_sel = st.radio(
            "Selecciona tu perfil de acceso:",
            ["🏠 Propietario", "🏢 Junta / Administración", "🛡️ Proveedor SaaS"],
            horizontal=True
        )
        st.divider()

        try:
            condos_act = listar_condominios(solo_activos=True)
        except Exception:
            condos_act = []

        if rol_sel == "🏠 Propietario":
            manual = st.checkbox("Escribir Código / RIF manualmente", key="chk_prop")
            if manual or not condos_act:
                rif_p = st.text_input("Código, Cédula o RIF del Condominio").strip().upper()
            else:
                opc = {f"{c['nombre']} ({c['rif']})": c['rif'] for c in condos_act if c.get('rif')}
                rif_p = opc[st.selectbox("Selecciona tu Condominio", list(opc.keys()))]
            cod_p = st.text_input("Código de Inmueble (Ej: 24-B)").strip().upper()
            pin_p = st.text_input("Clave / PIN Personal", type="password").strip()
            if st.button("INGRESAR COMO PROPIETARIO", type="primary", use_container_width=True):
                if not rif_p or not cod_p:
                    st.error("Completa el condominio y el código de inmueble.")
                else:
                    info = obtener_datos_inmueble(rif_p, cod_p)
                    if info.get("suspendido"):
                        st.error("Servicio suspendido o licencia inactiva para este condominio.")
                    elif not info.get("existe"):
                        st.error(f"No se encontró el inmueble '{cod_p}'.")
                    elif pin_p != info.get("pin"):
                        st.error("PIN incorrecto.")
                    else:
                        st.session_state.datos_inmueble = info
                        st.session_state.rol_activo = "propietario"
                        st.rerun()

        elif rol_sel == "🏢 Junta / Administración":
            manual_a = st.checkbox("Escribir Código / RIF manualmente", key="chk_adm")
            if manual_a or not condos_act:
                rif_a = st.text_input("Código, Cédula o RIF del Condominio", key="rif_adm").strip().upper()
            else:
                opc_a = {f"{c['nombre']} ({c['rif']})": c['rif'] for c in condos_act if c.get('rif')}
                rif_a = opc_a[st.selectbox("Condominio a Administrar", list(opc_a.keys()), key="sel_adm")]
            clave_a = st.text_input("Clave de Administración", type="password", key="clv_adm").strip()
            st.caption("Clave inicial por defecto: admin1234")
            if st.button("ENTRAR AL PANEL ADMINISTRATIVO", type="primary", use_container_width=True):
                if not rif_a or not clave_a:
                    st.error("Ingresa el condominio y la clave de administración.")
                else:
                    lic = supa_request(f"licencias_condominios?rif=eq.{urllib.parse.quote(rif_a)}", "GET")
                    if not lic or lic[0].get("estado") != "ACTIVO":
                        st.error("Licencia suspendida o condominio no encontrado.")
                    else:
                        clv_db = str(lic[0].get("clave_admin") or "admin1234")
                        if clave_a != clv_db:
                            st.error("Clave de administración incorrecta.")
                        else:
                            st.session_state.admin_condo = lic[0]
                            st.session_state.rol_activo = "admin"
                            st.rerun()

        else:
            clv_prov = st.text_input("Clave Maestra de Proveedor SaaS", type="password").strip()
            if st.button("ACCEDER AL PANEL MAESTRO", type="primary", use_container_width=True):
                if clv_prov == CLAVE_PROVEEDOR_SAAS:
                    st.session_state.rol_activo = "proveedor"
                    st.rerun()
                else:
                    st.error("Clave maestra incorrecta.")


