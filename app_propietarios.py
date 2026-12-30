import streamlit as st
import json
import urllib.request
import urllib.parse
from datetime import datetime
from fpdf import FPDF

st.set_page_config(
    page_title="Mi Condominio - Propietarios",
    page_icon="🏢",
    layout="centered",
    initial_sidebar_state="collapsed"
)

SUPABASE_URL = "https://atlyxdywhmrvlaihjyfj.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImF0bHl4ZHl3aG1ydmxhaWhqeWZqIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTU5OTYxNzMsImV4cCI6MjExMTU3MjE3M30.680mx_Ki-3SkQfIr389V8PGO7-N1wHI7UivzV_leS2k"

st.markdown("""
<style>
    @import url('https://googleapis.com');
    html, body, [class*="css"] { font-family: 'Plus Jakarta Sans', sans-serif !important; }
    .stApp, [data-testid="stAppViewContainer"] {
        background: linear-gradient(180deg, #E0E7FF 0%, #F8FAFC 38%, #F1F5F9 100%) !important;
    }
    [data-testid="stHeader"] { background: transparent !important; }
    .block-container { max-width: 460px; padding-top: 1.8rem; padding-bottom: 3rem; }
    .header-box {
        background: linear-gradient(135deg, #0F172A 0%, #1D4ED8 50%, #06B6D4 100%);
        color: #FFFFFF !important; padding: 26px 20px; border-radius: 22px;
        text-align: center; margin-bottom: 20px;
        box-shadow: 0 12px 28px rgba(37, 99, 235, 0.28);
    }
    .header-box * { color: #FFFFFF !important; }
    [data-testid="stVerticalBlockBorderWrapper"] {
        background: #FFFFFF !important; border-radius: 22px !important;
        border: 1px solid #E2E8F0 !important; padding: 10px !important;
        box-shadow: 0 10px 25px rgba(15, 23, 42, 0.06) !important;
    }
    .card-saldo {
        background: linear-gradient(145deg, #FFFFFF 0%, #F8FAFC 100%);
        padding: 22px; border-radius: 20px; border: 1px solid #E2E8F0;
        box-shadow: 0 10px 25px rgba(15, 23, 42, 0.06); margin-bottom: 16px;
    }
    .card-item {
        background: #FFFFFF; padding: 15px; border-radius: 16px;
        border: 1px solid #E2E8F0;
        box-shadow: 0 4px 12px rgba(15, 23, 42, 0.04); margin-bottom: 10px;
    }
    .card-pm {
        background: linear-gradient(135deg, #EFF6FF 0%, #DBEAFE 100%);
        padding: 16px; border-radius: 16px;
        border-left: 5px solid #2563EB; margin-top: 14px;
    }
    .badge-solvente {
        background: #10B981; color: #FFFFFF !important; padding: 5px 14px;
        border-radius: 999px; font-size: 12px; font-weight: 700;
    }
    .badge-deuda {
        background: #EF4444; color: #FFFFFF !important; padding: 5px 14px;
        border-radius: 999px; font-size: 12px; font-weight: 700;
    }
    div.stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%) !important;
        color: #FFFFFF !important; border: none !important;
        border-radius: 14px !important; font-weight: 700 !important; height: 48px !important;
        box-shadow: 0 6px 16px rgba(37, 99, 235, 0.3) !important;
    }
    div.stButton > button[kind="primary"] * { color: #FFFFFF !important; }
    div.stButton > button[kind="secondary"] {
        background: #FFFFFF !important; color: #1E3A8A !important;
        border: 1px solid #CBD5E1 !important; border-radius: 14px !important; height: 44px !important;
    }
    [data-baseweb="input"] {
        border-radius: 12px !important; border: 1.5px solid #CBD5E1 !important;
        background-color: #F8FAFC !important;
    }
    [data-baseweb="input"] button {
        background-color: #E2E8F0 !important; border-radius: 0 10px 10px 0 !important;
    }
    [data-baseweb="input"] svg { fill: #1E293B !important; }
</style>
""", unsafe_allow_html=True)

def supa_request(endpoint, method="GET", data=None):
    url = f"{SUPABASE_URL}/rest/v1/{endpoint}"
    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json"
    }
    body = json.dumps(data).encode("utf-8") if data is not None else None
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=15) as resp:
        raw = resp.read().decode("utf-8")
        try:
            return json.loads(raw)
        except Exception:
            return []

def listar_condominios():
    rows = supa_request("licencias_condominios?estado=eq.ACTIVO&select=rif,nombre", "GET")
    return sorted(
        [(r["rif"].strip().upper(), r["nombre"].strip()) for r in rows if r.get("rif")],
        key=lambda x: x[1]
    )

def referencia_ya_existe(rif, referencia):
    rif_q = urllib.parse.quote(rif.strip().upper())
    ref_q = urllib.parse.quote(referencia.strip())
    rep = supa_request(f"pagos_reportados_nube?rif=eq.{rif_q}&referencia=eq.{ref_q}&select=id", "GET")
    if rep:
        return True
    mov = supa_request(f"movimientos_nube?rif=eq.{rif_q}&referencia=eq.{ref_q}&select=id", "GET")
    return bool(mov)

def registrar_pago_en_revision(rif, inmueble, cuenta, monto, referencia, fecha):
    supa_request("pagos_reportados_nube", "POST", {
        "rif": rif.upper(),
        "fecha": fecha,
        "inmueble": inmueble.upper(),
        "cuenta": cuenta,
        "monto": float(monto),
        "referencia": referencia,
        "estado": "En Revision"
    })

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
    rep = supa_request(f"pagos_reportados_nube?rif=eq.{rif_q}&inmueble=eq.{cod_q}&order=id.desc", "GET")
    for r in rep:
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

    movs_ing = supa_request(f"movimientos_nube?rif=eq.{rif_q}&inmueble=eq.{cod_q}&tipo=eq.Ingreso&order=id.desc", "GET")
    for m in movs_ing:
        lista_pagos.append({
            "fecha": m.get("fecha", "-"),
            "monto": m.get("monto_txt", "Bs. 0,00"),
            "ref": m.get("referencia", "S/R"),
            "recibo": m.get("nro_recibo", "-"),
            "estado": "Aprobado"
        })

    movs_egr = supa_request(f"movimientos_nube?rif=eq.{rif_q}&tipo=eq.Egreso&order=id.desc&limit=15", "GET")
    lista_gastos = [{
        "fecha": g.get("fecha", "-"),
        "cat": g.get("categoria", "Gasto"),
        "desc": g.get("descripcion", ""),
        "monto": g.get("monto_txt", "Bs. 0,00")
    } for g in movs_egr]

    avisos_db = supa_request(f"avisos_nube?rif=eq.{rif_q}&order=id.desc&limit=15", "GET")
    lista_avisos = [{
        "fecha": a.get("fecha", "-"),
        "titulo": a.get("titulo", ""),
        "mensaje": a.get("mensaje", ""),
        "urgente": a.get("urgente", 0)
    } for a in avisos_db]

    return {
        "existe": True,
        "codigo": cod_real,
        "propietario": inm.get("propietario", "Propietario"),
        "condominio": inm.get("condominio", "Mi Condominio"),
        "rif": inm.get("rif", "J-00000000-0"),
        "banco_pm": inm.get("banco_pm") or "Banco de Venezuela (0102)",
        "tel_pm": inm.get("tel_pm") or "0414-0000000",
        "pin": str(inm.get("pin") or "1234"),
        "tasa": float(inm.get("tasa_bcv", 45.0)),
        "deuda_usd": float(inm.get("deuda_usd", 0.0)),
        "deuda_bs": float(inm.get("deuda_bs", 0.0)),
        "pagos": lista_pagos,
        "gastos": lista_gastos,
        "avisos": lista_avisos
    }

def generar_pdf_solvencia(datos):
    condominio = str(datos.get("condominio", "CONDOMINIO"))
    rif = str(datos.get("rif", ""))
    codigo = str(datos.get("codigo", ""))
    propietario = str(datos.get("propietario", ""))
    emision = datetime.now().strftime("%d/%m/%Y %H:%M")

    pdf = FPDF()
    pdf.add_page()
    pdf.set_fill_color(26, 35, 126)
    pdf.rect(0, 0, 210, 34, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 12, condominio.encode("latin-1", "replace").decode("latin-1"), ln=True, align="C")
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 8, f"RIF: {rif}  |  JUNTA DE CONDOMINIO", ln=True, align="C")
    pdf.ln(18)

    pdf.set_text_color(26, 35, 126)
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(0, 10, "CONSTANCIA DE SOLVENCIA ADMINISTRATIVA", ln=True, align="C")
    pdf.ln(10)

    pdf.set_text_color(30, 30, 30)
    pdf.set_font("Helvetica", "", 12)
    cuerpo = (
        f"Por medio de la presente, la Administracion de {condominio} (RIF: {rif}) hace constar que el inmueble "
        f"identificado con el codigo {codigo}, registrado a nombre de {propietario}, se encuentra a la fecha "
        f"({emision}) completamente SOLVENTE en el pago de sus cuotas ordinarias y extraordinarias de condominio, "
        f"presentando un saldo deudor de $ 0,00 (Bs. 0,00)."
    )
    pdf.multi_cell(0, 8, cuerpo.encode("latin-1", "replace").decode("latin-1"))
    pdf.ln(10)

    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(46, 125, 50)
    pdf.cell(0, 10, "ESTADO DE CUENTA VERIFICADO: SOLVENTE", ln=True, align="C")
    pdf.ln(16)

    pdf.set_draw_color(26, 35, 126)
    pdf.set_fill_color(244, 246, 249)
    y_pie = pdf.get_y()
    pdf.rect(10, y_pie, 190, 30, "DF")
    pdf.set_xy(14, y_pie + 4)
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(26, 35, 126)
    pdf.cell(0, 5, f"EMITIDO POR: {condominio.encode('latin-1', 'replace').decode('latin-1')}  (RIF: {rif})", ln=True)
    pdf.set_x(14)
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(60, 60, 60)
    pdf.cell(0, 5, f"Fecha y hora de emision digital: {emision}   |   Inmueble: {codigo}", ln=True)
    pdf.set_x(14)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(95, 95, 95)
    pdf.cell(0, 5, "Constancia validada electronicamente a traves del Sistema de Gestion y Mi Condominio Digital.", ln=True)

    raw_out = pdf.output()
    return bytes(raw_out) if isinstance(raw_out, (bytes, bytearray)) else raw_out.encode("latin-1")

def generar_pdf_recibo(condominio, rif, codigo, propietario, recibo, fecha, ref, monto, estado):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_fill_color(26, 35, 126)
    pdf.rect(0, 0, 210, 32, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 12, str(condominio).encode("latin-1", "replace").decode("latin-1"), ln=True, align="C")
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 8, f"RIF: {rif} | COMPROBANTE DE PAGO", ln=True, align="C")
    pdf.ln(14)
    pdf.set_text_color(30, 30, 30)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 9, f"Recibo Nro: {recibo}     |     Fecha: {fecha}", ln=True)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(4)
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 8, f"Inmueble: {codigo}", ln=True)
    pdf.cell(0, 8, f"Propietario: {str(propietario).encode('latin-1', 'replace').decode('latin-1')}", ln=True)
    pdf.cell(0, 8, f"Referencia Bancaria: {ref}", ln=True)
    pdf.cell(0, 8, f"Estado: {estado}", ln=True)
    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 14)
    pdf.set_text_color(46, 125, 50)
    pdf.cell(0, 12, f"MONTO PAGADO: {monto}", ln=True)
    pdf.ln(10)

    emision = datetime.now().strftime("%d/%m/%Y %H:%M")
    pdf.set_draw_color(26, 35, 126)
    pdf.set_fill_color(244, 246, 249)
    y_pie = pdf.get_y()
    pdf.rect(10, y_pie, 190, 30, "DF")
    pdf.set_xy(14, y_pie + 4)
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(26, 35, 126)
    pdf.cell(0, 5, f"EMITIDO POR: {str(condominio).encode('latin-1', 'replace').decode('latin-1')}  (RIF: {rif})", ln=True)
    pdf.set_x(14)
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(60, 60, 60)
    pdf.cell(0, 5, f"Administracion del Condominio   |   Descargado el: {emision}", ln=True)
    pdf.set_x(14)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(95, 95, 95)
    pdf.cell(0, 5, "Comprobante validado electronicamente a traves del Mi Condominio Digital.", ln=True)

    raw_out = pdf.output()
    return bytes(raw_out) if isinstance(raw_out, (bytes, bytearray)) else raw_out.encode("latin-1")

if "datos_inmueble" not in st.session_state:
    st.session_state.datos_inmueble = None

def recargar():
    d = st.session_state.datos_inmueble
    if d:
        st.session_state.datos_inmueble = obtener_datos_inmueble(d["rif"], d["codigo"])

if st.session_state.datos_inmueble is None:
    st.markdown('<div class="header-box"><div style="width:64px;height:64px;margin:0 auto 10px auto;background:rgba(255,255,255,0.2);border-radius:18px;display:flex;align-items:center;justify-content:center;font-size:32px;backdrop-filter:blur(6px);border:1px solid rgba(255,255,255,0.35);">🏙️</div><div style="font-size:22px; font-weight:bold;">Mi Condominio Digital</div><div style="font-size:13px; opacity:0.9;">Saldos, pagos y solvencias en un clic</div></div>', unsafe_allow_html=True)

    with st.container(border=True):
        try:
            condos = listar_condominios()
        except Exception:
            condos = []

        usar_rif_manual = st.checkbox("Escribir Código / RIF manualmente")
        if usar_rif_manual or not condos:
            rif_sel = st.text_input("Código, Cédula o RIF del Condominio").strip().upper()
        else:
            opciones = {f"{nm} ({rf})": rf for rf, nm in condos}
            sel_label = st.selectbox("Selecciona tu Condominio", list(opciones.keys()))
            rif_sel = opciones[sel_label]

        codigo_inm = st.text_input("Código de Inmueble (Ej: 24-B)").strip().upper()
        pin_inm = st.text_input("Clave / PIN de Acceso", type="password").strip()

        if st.button("INGRESAR", type="primary", use_container_width=True):
            if not rif_sel or not codigo_inm:
                st.error("Selecciona tu condominio e ingresa el código de inmueble.")
            else:
                try:
                    info = obtener_datos_inmueble(rif_sel, codigo_inm)
                    if info.get("suspendido"):
                        st.error("Servicio suspendido o licencia inactiva para este condominio.")
                    elif not info.get("existe"):
                        st.error(f"No se encontró el inmueble '{codigo_inm}' en la nube.")
                    elif pin_inm != info.get("pin"):
                        st.error("PIN incorrecto. Verifica tu clave de acceso.")
                    else:
                        st.session_state.datos_inmueble = info
                        st.rerun()
                except Exception as ex:
                    st.error(f"Error de conexión con la nube: {ex}")

else:
    datos = st.session_state.datos_inmueble
    solvente = datos["deuda_usd"] <= 0.01

    st.markdown(f'<div class="header-box" style="padding:14px;"><div style="font-size:18px; font-weight:bold;">{datos["condominio"]}</div><div style="font-size:12px; opacity:0.9;">RIF: {datos["rif"]} • Inmueble: <b>{datos["codigo"]}</b></div></div>', unsafe_allow_html=True)

    col_top1, col_top2 = st.columns(2)
    with col_top1:
        if st.button("🔄 Actualizar", use_container_width=True):
            recargar()
            st.toast("Datos actualizados al día")
            st.rerun()
    with col_top2:
        if st.button("🚪 Salir", use_container_width=True):
            st.session_state.datos_inmueble = None
            st.rerun()

    tab_saldo, tab_pagos, tab_gastos, tab_avisos, tab_pin = st.tabs([
        "💰 Mi Saldo", "🧾 Mis Pagos", "📊 Gastos", "📢 Avisos", "🔐 PIN"
    ])

    with tab_saldo:
        st.markdown(f"##### Hola, {datos['propietario']}")
        badge = '<span class="badge-solvente">SOLVENTE</span>' if solvente else '<span class="badge-deuda">SALDO PENDIENTE</span>'
        color_monto = "#2E7D32" if solvente else "#D9534F"

        st.markdown(f'<div class="card-saldo"><div style="display:flex; justify-content:space-between; align-items:center;"><span style="color:#666; font-size:14px;">Estado de Cuenta</span>{badge}</div><div style="font-size:34px; font-weight:bold; color:{color_monto}; margin:8px 0 4px 0;">$ {datos["deuda_usd"]:,.2f}</div><div style="font-size:16px; font-weight:600; color:#333;">Equivalente: Bs. {datos["deuda_bs"]:,.2f}</div><hr style="margin:12px 0; border:0; border-top:1px solid #eee;"><div style="display:flex; justify-content:space-between; font-size:12px; color:#666;"><span>Tasa BCV: <b>Bs. {datos["tasa"]:,.2f}</b></span><span style="color:#1A237E;">Inmueble: <b>{datos["codigo"]}</b></span></div></div>', unsafe_allow_html=True)

        if solvente:
            safe_rif = "".join(ch for ch in str(datos.get("rif", "0")) if ch.isalnum()) or "0"
            pdf_sol = generar_pdf_solvencia(datos)
            st.download_button(
                label="✅ DESCARGAR CONSTANCIA DE SOLVENCIA (PDF)",
                data=pdf_sol,
                file_name=f"Solvencia_{safe_rif}_{datos['codigo']}.pdf",
                mime="application/pdf",
                type="primary",
                use_container_width=True
            )

        with st.expander("💳 REPORTAR UN PAGO", expanded=not solvente):
            with st.form("form_reporte_pago", clear_on_submit=True):
                cuenta_sel = st.selectbox("¿A qué cuenta pagaste?", [
                    "Banco Condominio (Bs.)",
                    "Caja Chica (Bs.)",
                    "Caja / Cuenta Divisas ($)"
                ])
                monto_rep = st.number_input("Monto Pagado", min_value=0.01, step=1.0, format="%.2f")
                ref_rep = st.text_input("Nro. de Referencia").strip()
                fecha_rep = st.text_input("Fecha del Pago", value=datetime.now().strftime("%d/%m/%Y")).strip()
                enviado = st.form_submit_button("Enviar Reporte a la Junta", type="primary", use_container_width=True)

                if enviado:
                    if not ref_rep:
                        st.error("Ingresa el número de referencia bancaria.")
                    elif referencia_ya_existe(datos["rif"], ref_rep):
                        st.error("⚠️ Esa referencia ya fue reportada o registrada anteriormente.")
                    else:
                        registrar_pago_en_revision(datos["rif"], datos["codigo"], cuenta_sel, monto_rep, ref_rep, fecha_rep)
                        recargar()
                        st.success("✅ ¡Pago enviado a la nube en revisión!")
                        st.rerun()

        bco_cod = "".join(ch for ch in str(datos.get("banco_pm", "0102")) if ch.isdigit())[:4] or datos.get("banco_pm", "")
        rif_limpio = str(datos.get("rif", "")).replace("-", "").strip().upper()
        tel_limpio = "".join(ch for ch in str(datos.get("tel_pm", "")) if ch.isdigit())

        st.markdown(f'<div class="card-pm"><div style="font-weight:bold; color:#1A237E; font-size:14px; margin-bottom:6px;">📲 Datos para Pago Móvil:</div><div style="font-size:13px; color:#333;"><b>Banco:</b> {datos["banco_pm"]}</div><div style="font-size:13px; color:#333;"><b>C.I. / RIF:</b> {datos["rif"]}</div><div style="font-size:13px; color:#333;"><b>Teléfono:</b> {datos["tel_pm"]}</div></div>', unsafe_allow_html=True)
        st.caption("Copia rápida para pegar en tu app bancaria:")
        st.code(f"{bco_cod}\n{rif_limpio}\n{tel_limpio}", language=None)

        tel_wa = "58" + tel_limpio.lstrip("0") if tel_limpio else ""
        if len(tel_wa) >= 11:
            msg_wa = urllib.parse.quote(f"Hola, soy {datos['propietario']} del inmueble {datos['codigo']} ({datos['condominio']}). Quisiera hacer una consulta sobre mi estado de cuenta.")
            st.markdown(f'<a href="https://wa.me{tel_wa}?text={msg_wa}" target="_blank" style="display:block; text-align:center; background:#10B981; color:#FFFFFF !important; font-weight:700; padding:13px; border-radius:14px; text-decoration:none; margin-top:14px; box-shadow:0 6px 16px rgba(16,185,129,0.28);">💬 Consultar con la Junta por WhatsApp</a>', unsafe_allow_html=True)

    with tab_pagos:
        st.markdown("##### Historial de Mis Pagos")
        if not datos["pagos"]:
            st.info("No hay pagos registrados aún.")
        else:
            for idx, p in enumerate(datos["pagos"]):
                es_aprobado = p["estado"] == "Aprobado"
                color_st = "#2E7D32" if es_aprobado else "#EF6C00"
                titulo = f"Recibo #{p['recibo']} • {p['fecha']}" if es_aprobado else f"Reporte • {p['fecha']}"

                st.markdown(f'<div class="card-item" style="display:flex; justify-content:space-between; align-items:center;"><div><div style="font-weight:bold; font-size:14px; color:#222;">{titulo}</div><div style="font-size:12px; color:#666;">Ref: {p["ref"]}</div></div><div style="text-align:right;"><div style="font-weight:bold; font-size:15px; color:{color_st};">{p["monto"]}</div><span style="background:{color_st}; color:white; padding:2px 8px; border-radius:10px; font-size:10px; font-weight:bold;">{p["estado"]}</span></div></div>', unsafe_allow_html=True)

                if es_aprobado:
                    pdf_rec = generar_pdf_recibo(
                        datos["condominio"], datos["rif"], datos["codigo"],
                        datos["propietario"], p["recibo"], p["fecha"],
                        p["ref"], p["monto"], p["estado"]
                    )
                    safe_ref = "".join(c for c in str(p.get("ref", "0")) if c.isalnum()) or str(idx)
                    st.download_button(
                        label=f"📄 Descargar Recibo PDF (Ref: {p['ref']})",
                        data=pdf_rec,
                        file_name=f"Recibo_{datos['codigo']}_{safe_ref}.pdf",
                        mime="application/pdf",
                        key=f"dl_rec_{idx}_{safe_ref}",
                        use_container_width=True
                    )

    with tab_gastos:
        st.markdown("##### Gastos del Condominio")
        st.caption("Transparencia de egresos recientes de la administración")
        if not datos["gastos"]:
            st.info("No hay gastos cargados este mes.")
        else:
            for g in datos["gastos"]:
                st.markdown(f'<div class="card-item" style="display:flex; justify-content:space-between; align-items:center;"><div><div style="font-weight:bold; font-size:14px; color:#1A237E;">{g["cat"]}</div><div style="font-size:12px; color:#444;">{g["desc"]}</div><div style="font-size:11px; color:#888;">{g["fecha"]}</div></div><div style="font-weight:bold; font-size:14px; color:#D9534F;">{g["monto"]}</div></div>', unsafe_allow_html=True)

    with tab_avisos:
        st.markdown("##### Avisos de la Administración")
        if not datos["avisos"]:
            st.info("No hay comunicados recientes.")
        else:
            for av in datos["avisos"]:
                es_urg = av["urgente"] == 1
                borde = "#D9534F" if es_urg else "#1A237E"
                etiqueta = "IMPORTANTE" if es_urg else "COMUNICADO"
                st.markdown(f"""
                <div class="card-item" style="border-left: 4px solid {borde};">
                    <div style="display:flex; justify-content:space-between; margin-bottom:4px;">
                        <span style="background:{borde}; color:white; padding:2px 8px; border-radius:8px; font-size:10px; font-weight:bold;">{etiqueta}</span>
                        <span style="font-size:11px; color:#888;">{av['fecha']}</span>
                    </div>
                    <div style="font-weight:bold; font-size:14px; color:#222;">{av['titulo']}</div>
                    <div style="font-size:13px; color:#444; margin-top:4px;">{av['mensaje']}</div>
                </div>
                """, unsafe_allow_html=True)

    with tab_pin:
        st.markdown("##### Cambiar mi PIN Personal")
        with st.form("form_cambiar_pin", clear_on_submit=True):
            pin_act = st.text_input("PIN Actual", type="password").strip()
            pin_nvo = st.text_input("Nuevo PIN (4 a 6 dígitos)", type="password").strip()
            guardar = st.form_submit_button("Guardar Nuevo PIN", type="primary", use_container_width=True)
            if guardar:
                if pin_act != datos.get("pin"):
                    st.error("El PIN actual no coincide.")
                elif len(pin_nvo) < 4:
                    st.error("El nuevo PIN debe tener al menos 4 caracteres.")
                else:
                    cod_q = urllib.parse.quote(datos["codigo"])
                    rif_q = urllib.parse.quote(datos["rif"])
                    supa_request(f"inmuebles_nube?rif=eq.{rif_q}&codigo=eq.{cod_q}", "PATCH", {"pin": pin_nvo})
                    st.session_state.datos_inmueble["pin"] = pin_nvo
                    st.success("✅ ¡Tu PIN personal fue actualizado con éxito!")











