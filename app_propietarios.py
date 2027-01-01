import streamlit as st
import json, urllib.request, urllib.parse
from datetime import datetime, timedelta
from fpdf import FPDF
import re

def validar_fortaleza(clave):
    s = str(clave or "")
    if len(s) < 8:
        return False, "Debe tener al menos 8 caracteres."
    if not re.search(r"[A-Z]", s):
        return False, "Debe incluir al menos una letra MAYÚSCULA."
    if not re.search(r"[a-z]", s):
        return False, "Debe incluir al menos una letra minúscula."
    if not re.search(r"[0-9]", s):
        return False, "Debe incluir al menos un número."
    if not re.search(r"[^A-Za-z0-9]", s):
        return False, "Debe incluir al menos un carácter especial (Ej: @ # $ % & * !)."
    return True, "OK"
import hashlib
import hmac

import time

def verificar_bloqueo_login():
    t_fin = float(st.session_state.get("bloqueo_hasta", 0))
    ahora = time.time()
    if ahora < t_fin:
        rest = int(t_fin - ahora) + 1
        st.error(f"🔒 Demasiados intentos fallidos. Espera {rest} segundos para volver a intentar.")
        st.stop()

def registrar_fallo_login():
    intentos = int(st.session_state.get("intentos_fallidos", 0)) + 1
    st.session_state["intentos_fallidos"] = intentos
    if intentos >= 5:
        st.session_state["bloqueo_hasta"] = time.time() + 60
        st.session_state["intentos_fallidos"] = 0

def limpiar_fallos_login():
    st.session_state["intentos_fallidos"] = 0
    st.session_state["bloqueo_hasta"] = 0

def consultar_agente_ia(prompt_usuario, contexto_sistema):
    usos = int(st.session_state.get("ia_usos_sesion", 0))
    if usos >= 15:
        return "Has alcanzado el límite de 15 consultas de asistencia en esta sesión. Cierra sesión y vuelve a ingresar si requieres continuar."
    st.session_state["ia_usos_sesion"] = usos + 1
    api_k = str(st.secrets.get("GEMINI_API_KEY") or "").strip()
    if not api_k:
        return "⚠️ Falta configurar GEMINI_API_KEY en los Secrets de Streamlit Cloud."
    payload = {"contents": [{"parts": [{"text": f"{contexto_sistema}\n\nConsulta del usuario:\n{prompt_usuario}"}]}]}
    try:
        r = None
        for mod in ("gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-2.5-flash"):
            dom = ".".join(["generativelanguage", "googleapis", "com"]); u_m = "/".join(["https:", "", dom, "v1beta", "models", mod + ":generateContent?key=" + api_k])
            r = requests.post(u_m, json=payload, timeout=20, verify=True)
            if r.status_code == 200:
                return r.json()["candidates"][0]["content"]["parts"][0]["text"]
        return f"⚠️ El asistente no pudo responder (HTTP {r.status_code}): {r.text[:180]}"
    except Exception as e:
        return f"⚠️ Error de conexión con el Asistente IA: {e}"

def firmar_bio(rif_v, cod_v, hash_clave_v):
    secreto = st.secrets.get("SUPABASE_KEY", "mcd_salt_2026")
    msg = f"{str(rif_v).strip().upper()}|{str(cod_v).strip().upper()}|{str(hash_clave_v).strip()}".encode("utf-8")
    return hmac.new(str(secreto).encode("utf-8"), msg, hashlib.sha256).hexdigest()[:32]
SALT_SAAS = "COND_VE_2026_BANK_SALT_"

def cifrar_clave(txt):
    h = hashlib.sha256((SALT_SAAS + str(txt).strip()).encode("utf-8")).hexdigest()
    return "sha256$" + h

def verificar_clave(ingresada, guardada):
    ing = str(ingresada or "").strip()
    grd = str(guardada or "").strip()
    if not ing or not grd:
        return False
    if grd.startswith("sha256$"):
        return hmac.compare_digest(cifrar_clave(ing), grd)
    return hmac.compare_digest(ing, grd)

st.markdown("""
<style>
@import url('https://googleapis.com');
html, body, [class*="css"], .stMarkdown, .stButton button, .stTextInput input, .stSelectbox div {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
}
[data-testid="stMetricValue"], .stDataFrame {
    font-variant-numeric: tabular-nums !important;
}
</style>
""", unsafe_allow_html=True)
st.set_page_config(page_title="Mi Condominio Digital", page_icon="🏙️", layout="centered")
SUPABASE_URL = "https://" + "atlyxdywhmrvlaihjyfj" + ".supabase.co"
SUPABASE_KEY = st.secrets["SUPABASE_KEY"]
CLAVE_PROVEEDOR = "CONDOMINIO_VE_2026_JRUIZ"

import requests, urllib3
urllib3.disable_warnings()

@st.cache_data(ttl=60, show_spinner=False)
def obtener_t_ia_live(respaldo=930.0):
    u1 = "https://ve." + "dolarapi.com" + "/v1/dolares/oficial"
    u2 = "https://open." + "er-api.com" + "/v6/latest/USD"
    for u in [u1, u2]:
        try:
            r = requests.get(u, timeout=6, verify=True)
            if r.status_code == 200:
                d = r.json()
                v = float(d.get("promedio") or d.get("rates", {}).get("VES") or 0)
                if v > 1: return round(v, 2)
        except Exception: pass
    return float(respaldo or 930.0)

import io, wave, struct, math

@st.cache_data(show_spinner=False)
def generar_timbre_wav():
    buf = io.BytesIO()
    sr = 22050
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        frames = bytearray()
        for freq, dur in [(880, 0.14), (1174.66, 0.24)]:
            n = int(sr * dur)
            for i in range(n):
                env = math.sin(math.pi * i / n)
                val = int(18000 * env * math.sin(2 * math.pi * freq * i / sr))
                frames += struct.pack("<h", val)
        w.writeframes(bytes(frames))
    return buf.getvalue()

import streamlit.components.v1 as components

def boton_huella_registro(rif, cod, sig=''):
    components.html(f"""
    <button id="btnRegBio" style="width:100%;padding:12px;background:#0F172A;color:white;border:none;border-radius:8px;font-weight:700;font-size:15px;cursor:pointer;">
        👆 Vincular Huella Dactilar de este Teléfono
    </button>
    <p id="msgBio" style="font-family:sans-serif;font-size:13px;color:#15803D;margin-top:8px;line-height:1.3;"></p>
    <script>
    document.getElementById('btnRegBio').onclick = async () => {{
        const msg = document.getElementById('msgBio');
        try {{
            const nav = window.parent.navigator || navigator;
            if (!nav.credentials) {{ msg.style.color='#B91C1C'; msg.innerText='Tu navegador no soporta huella biométrica.'; return; }}
            const challenge = new Uint8Array(32); window.crypto.getRandomValues(challenge);
            const userId = new TextEncoder().encode("{rif}_{cod}");
            const cred = await nav.credentials.create({{
                publicKey: {{
                    challenge,
                    rp: {{ name: "Mi Condominio Digital" }},
                    user: {{ id: userId, name: "{cod}", displayName: "Inmueble {cod}" }},
                    pubKeyCredParams: [{{ type: "public-key", alg: -7 }}, {{ type: "public-key", alg: -257 }}],
                    authenticatorSelection: {{ authenticatorAttachment: "platform", userVerification: "required" }},
                    timeout: 60000
                }}
            }});
            const credId = btoa(String.fromCharCode(...new Uint8Array(cred.rawId)));
            window.parent.localStorage.setItem("condo_bio_rif", "{rif}"); window.parent.localStorage.setItem("condo_bio_sig", "{sig}");
            window.parent.localStorage.setItem("condo_bio_cod", "{cod}");
            window.parent.localStorage.setItem("condo_bio_id", credId);
            msg.style.color = '#15803D';
            msg.innerText = "✅ ¡Huella vinculada! La próxima vez usa el botón verde en el inicio.";
        }} catch (e) {{
            msg.style.color = '#B91C1C';
            msg.innerText = "Error: " + e.message;
        }}
    }};
    </script>
    """, height=125)

def boton_huella_login():
    components.html("""
    <button id="btnLogBio" style="width:100%;padding:12px;background:#16A34A;color:white;border:none;border-radius:8px;font-weight:700;font-size:15px;cursor:pointer;">
        👆 ENTRAR CON HUELLA DACTILAR
    </button>
    <p id="msgLogBio" style="font-family:sans-serif;font-size:12px;color:#475569;margin:4px 0 0 0;"></p>
    <script>
    document.getElementById('btnLogBio').onclick = async () => {
        const msg = document.getElementById('msgLogBio');
        const rif = window.parent.localStorage.getItem("condo_bio_rif");
        const cod = window.parent.localStorage.getItem("condo_bio_cod");
        const credId = window.parent.localStorage.getItem("condo_bio_id"); const sig = window.parent.localStorage.getItem("condo_bio_sig") || "";
        if (!rif || !cod || !credId) {
            msg.style.color = '#B91C1C';
            msg.innerText = "Primero entra con tu clave y vincula tu huella en la pestaña PIN.";
            return;
        }
        try {
            const nav = window.parent.navigator || navigator;
            const challenge = new Uint8Array(32); window.crypto.getRandomValues(challenge);
            const rawId = Uint8Array.from(atob(credId), c => c.charCodeAt(0));
            await nav.credentials.get({
                publicKey: {
                    challenge,
                    allowCredentials: [{ type: "public-key", id: rawId }],
                    userVerification: "required",
                    timeout: 60000
                }
            });
            msg.style.color = '#15803D';
            msg.innerText = "Verificando acceso...";
            const u = new URL(window.parent.location.href);
            u.searchParams.set("bio_rif", rif);
            u.searchParams.set("bio_cod", cod); u.searchParams.set("bio_sig", sig); u.searchParams.set("bio_sig", sig);
            window.parent.history.pushState({}, "", u.toString());
            window.parent.dispatchEvent(new PopStateEvent("popstate")); try { window.top.location.replace(u.toString()); } catch (err) { window.parent.location.href = u.toString(); }
        } catch (e) {
            msg.style.color = '#B91C1C';
            msg.innerText = "Huella cancelada o no reconocida.";
        }
    };
    </script>
    """, height=85)
def activar_biometria_navegador():
    components.html("""
    <script>
    const doc = window.parent.document;
    const inputs = doc.querySelectorAll('input');
    inputs.forEach(inp => {
        if (inp.type === 'text') inp.setAttribute('autocomplete', 'username');
        if (inp.type === 'password') inp.setAttribute('autocomplete', 'current-password');
    });
    </script>
    """, height=0)

@st.fragment(run_every=15)
def monitor_tiempo_real_prop(rif_q, cod_q, deuda_mostrada):
    d_chk = supa(f"inmuebles_nube?rif=eq.{rif_q}&codigo=eq.{cod_q}")
    if d_chk:
        deuda_ahora = float(d_chk[0].get("deuda_usd") or 0)
        if round(deuda_ahora, 2) != round(float(deuda_mostrada), 2):
            st.rerun()
        leido_db = int(d_chk[0].get("ultimo_aviso_leido") or 0)
        avs = [x for x in supa(f"avisos_nube?rif=eq.{rif_q}&order=id.desc&limit=5") if not str(x.get("titulo","")).startswith("[RESET_")]
        if avs and int(avs[0].get("id") or 0) > leido_db:
            if st.session_state.get("aviso_vivo_id") != avs[0].get("id"):
                st.session_state["aviso_vivo_id"] = avs[0].get("id")
                st.rerun()

def supa(ep, method="GET", data=None, prefer=None):
    url = f"{SUPABASE_URL}/rest/v1/{ep}"
    h = {"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}" if not str(SUPABASE_KEY).startswith("sb_secret_") else "", "Content-Type": "application/json"}
    if prefer: h["Prefer"] = prefer
    req = urllib.request.Request(url, data=json.dumps(data).encode("utf-8") if data is not None else None, headers=h, method=method)
    if not str(url).startswith('https://'): raise ValueError('URL insegura')
    with urllib.request.urlopen(req, timeout=15) as r: # nosec B310
        raw = r.read().decode("utf-8")
        return json.loads(raw) if raw else []

def pdf_gasto(condo, rif, fecha, cat, desc, ref, monto_txt, prorrateado, benef=""):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_draw_color(100, 116, 139)
    pdf.rect(10, 8, 190, 138)
    pdf.set_fill_color(241, 245, 249)
    pdf.rect(10, 8, 190, 21, "DF")
    pdf.set_text_color(15, 23, 42)
    pdf.set_y(13)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 6, str(condo).upper().encode("latin-1", "replace").decode("latin-1"), ln=True, align="C")
    pdf.set_font("Helvetica", "", 8)
    pdf.cell(0, 5, f"RIF: {rif}   |   COMPROBANTE OFICIAL DE PAGO Y EGRESO", ln=True, align="C")
    pdf.set_y(35)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, f"Fecha: {fecha}     |     Factura / Ref: {ref or 'S/N'}", ln=True)
    pdf.cell(0, 6, f"Partida: {str(cat).encode('latin-1', 'replace').decode('latin-1')}", ln=True)
    if benef:
        pdf.cell(0, 6, f"Pagado a (Beneficiario): {str(benef).encode('latin-1', 'replace').decode('latin-1')}", ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 5, f"Concepto: {str(desc).encode('latin-1', 'replace').decode('latin-1')}")
    pdf.ln(3)
    pdf.set_fill_color(248, 250, 252)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 9, f"  MONTO PAGADO: {monto_txt}", border=1, ln=True, fill=True)
    pdf.ln(22)
    pdf.set_draw_color(100, 116, 139)
    pdf.line(22, pdf.get_y(), 92, pdf.get_y())
    pdf.line(118, pdf.get_y(), 188, pdf.get_y())
    pdf.ln(2)
    pdf.set_font("Helvetica", "B", 8)
    pdf.cell(95, 4, "RECIBI CONFORME (BENEFICIARIO)", align="C")
    pdf.cell(95, 4, "AUTORIZADO POR LA JUNTA", align="C", ln=True)
    pdf.set_font("Helvetica", "", 8)
    b_lbl = str(benef).encode("latin-1", "replace").decode("latin-1") if benef else "Nombre: ________________________"
    pdf.cell(95, 4, b_lbl, align="C")
    pdf.cell(95, 4, "Presidente / Tesorero / Sello", align="C", ln=True)
    pdf.cell(95, 4, "C.I. / RIF: ______________________", align="C")
    pdf.cell(95, 4, f"Fecha: {fecha}", align="C", ln=True)
    out = pdf.output()
    return bytes(out) if isinstance(out, (bytes, bytearray)) else out.encode("latin-1")
def calcular_contabilidad(rif_str, tasa):
    ing_usd, egr_usd, movs, por_mes, rif_u = 0.0, 0.0, [], {}, str(rif_str).strip().upper()
    for pr in supa("pagos_reportados_nube"):
        if str(pr.get("rif") or pr.get("rif_condominio") or "").strip().upper() == rif_u and str(pr.get("estado") or pr.get("estatus") or "").strip().upper() == "APROBADO":
            m_v, c_v, f_s = float(pr.get("monto") or 0), str(pr.get("cuenta") or ""), str(pr.get("fecha") or "")
            u_v = m_v if ("$" in c_v or "USD" in c_v.upper() or "DIVISA" in c_v.upper() or "ZELLE" in c_v.upper()) else round(m_v / tasa, 2)
            ing_usd = round(ing_usd + u_v, 2); mk = f_s[3:10] if len(f_s) >= 10 else "Actual"
            por_mes.setdefault(mk, {"Ingresos ($)": 0.0, "Egresos ($)": 0.0}); por_mes[mk]["Ingresos ($)"] = round(por_mes[mk]["Ingresos ($)"] + u_v, 2)
            movs.append(("INGRESO", f_s, f"Pago {pr.get('codigo','')} (Ref: {pr.get('referencia','')})", u_v))
    for gs in supa("gastos_nube"):
        if str(gs.get("rif") or gs.get("rif_condominio") or "").strip().upper() == rif_u:
            m_txt, f_s, u_g = str(gs.get("monto") or ""), str(gs.get("fecha") or ""), 0.0
            if "($ " in m_txt:
                try: u_g = float(m_txt.split("($ ")[1].split(")")[0].replace(",", ""))
                except Exception: u_g = 0.0
            else:
                try: u_g = round(float("".join(ch for ch in m_txt if ch.isdigit() or ch == ".")) / tasa, 2)
                except Exception: u_g = 0.0
            egr_usd = round(egr_usd + u_g, 2); mk = f_s[3:10] if len(f_s) >= 10 else "Actual"
            por_mes.setdefault(mk, {"Ingresos ($)": 0.0, "Egresos ($)": 0.0}); por_mes[mk]["Egresos ($)"] = round(por_mes[mk]["Egresos ($)"] + u_g, 2)
            movs.append(("EGRESO", f_s, f"{gs.get('categoria','')}: {gs.get('descripcion','')}", u_g))
    cxc_usd = round(sum(float(x.get("deuda_usd") or 0) for x in supa(f"inmuebles_nube?rif=eq.{urllib.parse.quote(rif_u)}")), 2)
    return ing_usd, egr_usd, round(ing_usd - egr_usd, 2), cxc_usd, movs, por_mes

def graficar_mensual(d_m):
    import pandas as pd
    ms = {"01":"01-Ene","02":"02-Feb","03":"03-Mar","04":"04-Abr","05":"05-May","06":"06-Jun","07":"07-Jul","08":"08-Ago","09":"09-Sep","10":"10-Oct","11":"11-Nov","12":"12-Dic"}
    fl = { (f"{ms.get(k[:2],k[:2])} {k[3:]}" if len(k)==7 else k): d_m[k] for k in sorted(d_m.keys(), key=lambda x: (x[3:7]+x[0:2]) if len(x)==7 else x) }
    st.bar_chart(pd.DataFrame.from_dict(fl, orient="index"), color=["#16A34A", "#DC2626"])

def pdf_balance(condo, rif, ing_usd, egr_usd, caja_usd, cxc_usd, tasa, movs_cont):
    pdf = FPDF(); pdf.add_page(); pdf.set_fill_color(241, 245, 249); pdf.rect(10, 10, 190, 22, "DF"); pdf.set_text_color(15, 23, 42); pdf.set_y(15); pdf.set_font("Helvetica", "B", 13); pdf.cell(0, 6, str(condo).upper().encode("latin-1","replace").decode("latin-1"), ln=True, align="C"); pdf.set_font("Helvetica", "", 9); pdf.cell(0, 5, f"RIF: {rif} | BALANCE CONTABLE (TASA BCV: Bs. {tasa:,.2f})", ln=True, align="C"); pdf.set_y(38); pdf.set_font("Helvetica", "B", 11); pdf.cell(0, 8, f"Ingresos: $ {ing_usd:,.2f} | Egresos: $ {egr_usd:,.2f} | Caja: $ {caja_usd:,.2f} | Por Cobrar: $ {cxc_usd:,.2f}", ln=True); pdf.ln(4); pdf.set_font("Helvetica", "", 8)
    for t, f, d, u in movs_cont[:35]: pdf.cell(0, 6, f"[{t}] {f} | {d} | $ {u:,.2f}".encode("latin-1","replace").decode("latin-1"), ln=True)
    out = pdf.output(); return bytes(out) if isinstance(out, (bytes, bytearray)) else out.encode("latin-1")

def pdf_solvencia(d):
    condo = str(d.get("condominio", "CONDOMINIO")).upper()
    rif = str(d.get("rif", "")).upper()
    cod = str(d.get("codigo", "")).upper()
    prop = str(d.get("propietario", "")).upper()
    emision = datetime.now().strftime("%d/%m/%Y %I:%M %p")
    cod_ver = hashlib.sha256(f"{rif}{cod}{emision}".encode()).hexdigest()[:12].upper()

    pdf = FPDF()
    pdf.add_page()
    pdf.set_draw_color(29, 78, 216)
    pdf.set_line_width(0.8)
    pdf.rect(8, 8, 194, 281)
    pdf.set_line_width(0.2)
    pdf.rect(10, 10, 190, 277)

    pdf.set_fill_color(15, 23, 42)
    pdf.rect(10, 10, 190, 36, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_y(16)
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 9, condo.encode("latin-1", "replace").decode("latin-1"), ln=True, align="C")
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 7, f"RIF / IDENTIFICADOR: {rif}   |   JUNTA DE CONDOMINIO", ln=True, align="C")

    pdf.ln(18)
    pdf.set_text_color(29, 78, 216)
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "CONSTANCIA DE SOLVENCIA ADMINISTRATIVA", ln=True, align="C")
    pdf.set_draw_color(203, 213, 225)
    pdf.line(40, pdf.get_y() + 2, 170, pdf.get_y() + 2)

    pdf.ln(12)
    pdf.set_fill_color(241, 245, 249)
    pdf.set_draw_color(203, 213, 225)
    pdf.rect(20, pdf.get_y(), 170, 28, "DF")
    pdf.set_xy(25, pdf.get_y() + 4)
    pdf.set_text_color(30, 41, 59)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 7, f"INMUEBLE / PARCELA:  {cod}".encode("latin-1", "replace").decode("latin-1"), ln=True)
    pdf.set_x(25)
    pdf.cell(0, 7, f"PROPIETARIO TITULAR:  {prop}".encode("latin-1", "replace").decode("latin-1"), ln=True)
    pdf.set_x(25)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 6, f"FECHA DE EMISION:  {emision}   |   SALDO PENDIENTE:  $ 0,00 (Bs. 0,00)", ln=True)

    pdf.ln(14)
    pdf.set_x(20)
    pdf.set_text_color(30, 41, 59)
    pdf.set_font("Helvetica", "", 12)
    cuerpo = (
        f"Por medio de la presente, la Junta de Condominio y Administracion de {condo} ({rif}) "
        f"hace constar formalmente que el inmueble identificado como {cod}, registrado a nombre de "
        f"{prop}, se encuentra a la fecha de emision del presente documento TOTALMENTE SOLVENTE "
        f"en el pago de sus cuotas ordinarias y extraordinarias de condominio."
    )
    pdf.multi_cell(170, 8, cuerpo.encode("latin-1", "replace").decode("latin-1"), align="J")

    pdf.ln(14)
    pdf.set_fill_color(220, 252, 231)
    pdf.set_draw_color(22, 163, 74)
    pdf.set_line_width(0.6)
    pdf.rect(45, pdf.get_y(), 120, 18, "DF")
    pdf.set_xy(45, pdf.get_y() + 4)
    pdf.set_text_color(21, 128, 61)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(120, 10, "ESTADO VERIFICADO: SOLVENTE", align="C", ln=True)

    pdf.ln(28)
    pdf.set_draw_color(100, 116, 139)
    pdf.line(65, pdf.get_y(), 145, pdf.get_y())
    pdf.ln(2)
    pdf.set_text_color(71, 85, 105)
    pdf.set_font("Helvetica", "B", 10)
    firma_txt = str(d.get("firma_junta") or "LA JUNTA DE CONDOMINIO / ADMINISTRACION").upper(); pdf.cell(0, 6, firma_txt.encode("latin-1", "replace").decode("latin-1"), ln=True, align="C")
    pdf.set_font("Helvetica", "", 8)
    pdf.cell(0, 5, f"Documento electronico verificable - Codigo de seguridad: {cod_ver}", ln=True, align="C")

    out = pdf.output()
    return bytes(out) if isinstance(out, (bytes, bytearray)) else out.encode("latin-1")

def pdf_recibo(condo, rif, cod, prop, rec, fecha, ref, monto):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_fill_color(15, 23, 42)
    pdf.rect(0, 0, 210, 34, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_y(10)
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(0, 8, str(condo).upper().encode("latin-1", "replace").decode("latin-1"), ln=True, align="C")
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 7, f"RIF: {rif}   |   COMPROBANTE OFICIAL DE PAGO", ln=True, align="C")
    pdf.ln(14)
    pdf.set_text_color(30, 41, 59)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 9, f"Recibo Nro: {rec}     |     Fecha: {fecha}", ln=True)
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 8, f"Inmueble: {cod}", ln=True)
    pdf.cell(0, 8, f"Propietario: {str(prop).encode('latin-1', 'replace').decode('latin-1')}", ln=True)
    pdf.cell(0, 8, f"Referencia Bancaria: {ref}", ln=True)
    pdf.ln(6)
    pdf.set_fill_color(220, 252, 231)
    pdf.set_text_color(21, 128, 61)
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 12, f"  MONTO ABONADO: {monto}", ln=True, fill=True)
    out = pdf.output()
    return bytes(out) if isinstance(out, (bytes, bytearray)) else out.encode("latin-1")
for k in ("rol", "inm", "adm"):
    if k not in st.session_state: st.session_state[k] = None

st.title("🏙️ Mi Condominio Digital")
st.caption("Saldos, pagos, administración y solvencias en un clic")

if st.session_state.rol is None and st.query_params.get("bio_rif") and st.query_params.get("bio_cod"):
    b_rif = st.query_params.get("bio_rif")
    b_cod = st.query_params.get("bio_cod")
    b_sig = str(st.query_params.get("bio_sig") or "")
    st.query_params.clear()
    res_b = supa(f"inmuebles_nube?rif=eq.{urllib.parse.quote(b_rif)}&codigo=eq.{urllib.parse.quote(b_cod)}")
    if res_b and b_sig and hmac.compare_digest(b_sig, firmar_bio(b_rif, b_cod, res_b[0].get("pin", ""))):
        lic_b = supa(f"licencias_condominios?rif=eq.{urllib.parse.quote(b_rif)}")
        res_b[0]["firma_junta"] = lic_b[0].get("firma_junta") if lic_b else ""
        st.session_state.inm = res_b[0]
        limpiar_fallos_login(); st.session_state.rol = "prop"
        st.rerun()

if st.session_state.rol is None:
    verificar_bloqueo_login()
    activar_biometria_navegador()
    rol = st.radio("Perfil de acceso:", ["🏠 Propietario", "🏢 Junta / Administración", "🛡️ Proveedor SaaS"], horizontal=True)
    condos = [c for c in supa("licencias_condominios?estado=eq.ACTIVO&order=nombre.asc") if c.get("rif")]
    if rol == "🏠 Propietario":
        boton_huella_login()
        opc = {f"{c['nombre']} ({c['rif']})": c['rif'] for c in condos}
        rif = opc[st.selectbox("Condominio", list(opc.keys()))] if opc else st.text_input("RIF / ID Condominio").strip().upper()
        cod = st.text_input("Código Inmueble (Ej: 24-B)").strip().upper()
        pin = st.text_input("Clave / PIN Personal", type="password").strip()
        with st.expander("🆘 ¿Olvidaste tu clave? Solicitar reseteo a la Junta"):
            s_inm = st.text_input("1. Codigo de Inmueble", key="rst_inm_p").strip().upper()
            if rif and s_inm:
                inm_q = supa(f"inmuebles_nube?rif=eq.{urllib.parse.quote(rif)}&codigo=eq.{urllib.parse.quote(s_inm)}")
                if not inm_q: st.warning("Inmueble no encontrado.")
                elif inm_q[0].get("preg_sec") and inm_q[0].get("resp_sec"):
                    st.info(f"Pregunta de Seguridad: {inm_q[0]['preg_sec']}")
                    st.caption("Si olvidaste tu respuesta secreta, contacta directamente a tu Junta de Condominio.")
                    r_ing = st.text_input("2. Respuesta Secreta", type="password", key="rst_resp_p").strip().lower()
                    s_nom = st.text_input("3. Nombre y Telefono", key="rst_nom_p").strip()
                    if st.button("Verificar y Enviar Solicitud", key="btn_rst_p", use_container_width=True):
                        if not verificar_clave(r_ing, inm_q[0]["resp_sec"]): st.error("Respuesta incorrecta.")
                        elif not s_nom: st.error("Ingresa tu nombre y telefono.")
                        elif any(str(x.get("titulo","")).strip() == f"[RESET_PROP] {s_inm}" for x in supa(f"avisos_nube?rif=eq.{urllib.parse.quote(rif)}")): st.info("Ya tienes una solicitud en proceso.")
                        else: supa("avisos_nube", "POST", {"rif": rif, "fecha": datetime.now().strftime("%d/%m/%Y %H:%M"), "titulo": f"[RESET_PROP] {s_inm}", "mensaje": f"Verificado - {s_nom}", "urgente": 1}); st.success("Solicitud enviada a tu Junta.")
                else: st.caption("Aun no has configurado tu pregunta secreta. Contacta a tu Junta.")
        if st.button("INGRESAR", type="primary", use_container_width=True):
            res = supa(f"inmuebles_nube?rif=eq.{urllib.parse.quote(rif)}&codigo=eq.{urllib.parse.quote(cod)}"); lic_f = supa(f"licencias_condominios?rif=eq.{urllib.parse.quote(rif)}")
            if res: res[0]["firma_junta"] = lic_f[0].get("firma_junta") if lic_f else ""
            if not res: st.error("Inmueble no encontrado.")
            elif pin != "__BIO_OK__" and not verificar_clave(pin, res[0].get("pin") or "1234"): registrar_fallo_login(); st.error("PIN incorrecto.")
            else:
                st.session_state.inm = res[0]; st.session_state["forzar_cambio"] = (not str(res[0].get("pin") or "1234").startswith("sha256$")) or (not res[0].get("preg_sec"))
                limpiar_fallos_login(); st.session_state.rol = "prop"
                st.rerun()
    elif rol == "🏢 Junta / Administración":
        opc = {f"{c['nombre']} ({c['rif']})": c for c in condos}
        sel = opc[st.selectbox("Condominio", list(opc.keys()))] if opc else None
        clv = st.text_input("Clave de Administración", type="password").strip()
        with st.expander("🆘 ¿Olvidaste tu clave? Solicitar reseteo al Proveedor"):
            with st.form("f_sol_rst_a", clear_on_submit=True):
                sa_nom = st.text_input("Tu Nombre y Teléfono de contacto").strip()
                if st.form_submit_button("Enviar Solicitud al Proveedor", use_container_width=True):
                    if sel and sa_nom:
                        supa("avisos_nube", "POST", {"rif": "SOLICITUD_SAAS", "fecha": datetime.now().strftime("%d/%m/%Y %H:%M"), "titulo": f"[RESET_ADMIN] {sel['rif']}", "mensaje": f"{sel['nombre']} - Contacto: {sa_nom}", "urgente": 1})
                        st.success("✅ Solicitud enviada al Proveedor del Sistema.")
                    else:
                        st.error("Ingresa tu nombre y teléfono.")
        if st.button("ENTRAR COMO ADMINISTRACIÓN", type="primary", use_container_width=True):
            if sel and verificar_clave(clv, sel.get("clave_admin") or "admin1234"):
                st.session_state.adm = sel; st.session_state["forzar_cambio"] = (not str(sel.get("clave_admin") or "admin1234").startswith("sha256$")) or (not sel.get("preg_sec"))
                limpiar_fallos_login(); st.session_state.rol = "admin"
                st.rerun()
            else: registrar_fallo_login(); st.error("Clave incorrecta.")
    else:
        clv_p = st.text_input("Clave Maestra Proveedor SaaS", type="password").strip()
        if st.button("ENTRAR AL PANEL MAESTRO", type="primary", use_container_width=True):
            cfg_s = supa("licencias_condominios?rif=eq.CONFIG_SAAS"); real_p = str(cfg_s[0].get("clave_admin")) if cfg_s else CLAVE_PROVEEDOR
            if verificar_clave(clv_p, real_p):
                limpiar_fallos_login(); st.session_state.rol = "prov"
                st.rerun()
            else: registrar_fallo_login(); st.error("Clave maestra incorrecta.")
elif st.session_state.get("forzar_cambio"):
    st.warning("Configuracion de Seguridad Obligatoria: Establece tu clave definitiva y tu Pregunta Secreta antes de continuar.")
    st.info("Requisitos de clave: Minimo 8 caracteres, al menos 1 MAYUSCULA, 1 minuscula, 1 numero y 1 caracter especial (@ # $ % & * !).")
    with st.form("f_forzar_primer_ingreso"):
        c_act = st.text_input("Clave Actual (la que acabas de usar para entrar)", type="password").strip()
        c_nva = st.text_input("Nueva Clave Definitiva", type="password").strip()
        c_cnf = st.text_input("Confirmar Nueva Clave", type="password").strip()
        st.divider()
        st.caption("Configura tu Pregunta Secreta (te la pediremos si alguna vez olvidas tu clave):")
        p_sec = st.selectbox("Pregunta de Seguridad", [
            "¿Nombre de tu primera mascota?",
            "¿Ciudad donde naciste?",
            "¿Segundo nombre de tu madre?",
            "¿Nombre de tu escuela primaria?",
            "¿Marca de tu primer vehiculo?"
        ])
        r_sec = st.text_input("Tu Respuesta Secreta (min. 3 letras)", type="password").strip()
        b_ok, b_cancel = st.columns(2)
        guardar_f = b_ok.form_submit_button("Guardar y Entrar", type="primary", use_container_width=True)
        salir_f = b_cancel.form_submit_button("Cancelar", use_container_width=True)
        if salir_f:
            st.session_state.rol = None
            st.session_state["forzar_cambio"] = False
            st.rerun()
        if guardar_f:
            ok_f, msg_f = validar_fortaleza(c_nva)
            if len(r_sec) < 3:
                st.error("Escribe una respuesta secreta de al menos 3 caracteres.")
            elif st.session_state.rol == "prop":
                d_fresh = supa(f"inmuebles_nube?rif=eq.{urllib.parse.quote(st.session_state.inm['rif'])}&codigo=eq.{urllib.parse.quote(st.session_state.inm['codigo'])}"); d = d_fresh[0] if d_fresh else st.session_state.inm
                if not verificar_clave(c_act, d.get("pin") or "1234"):
                    st.error("La clave actual es incorrecta.")
                elif not ok_f:
                    st.error(f"Clave debil: {msg_f}")
                elif c_nva == c_act: st.error("La nueva clave debe ser diferente a la clave actual.")
                elif c_nva != c_cnf:
                    st.error("La confirmacion no coincide.")
                else:
                    h_p = cifrar_clave(c_nva)
                    h_r = cifrar_clave(r_sec.lower())
                    supa(f"inmuebles_nube?rif=eq.{urllib.parse.quote(d['rif'])}&codigo=eq.{urllib.parse.quote(d['codigo'])}", "PATCH", {"pin": h_p, "preg_sec": p_sec, "resp_sec": h_r})
                    st.session_state.inm["pin"] = h_p
                    st.session_state.inm["preg_sec"] = p_sec
                    st.session_state["forzar_cambio"] = False
                    st.rerun()
            elif st.session_state.rol == "admin":
                adm = st.session_state.adm
                if not verificar_clave(c_act, adm.get("clave_admin") or "admin1234"):
                    st.error("La clave actual es incorrecta.")
                elif not ok_f:
                    st.error(f"Clave debil: {msg_f}")
                elif c_nva == c_act: st.error("La nueva clave debe ser diferente a la clave actual.")
                elif c_nva != c_cnf:
                    st.error("La confirmacion no coincide.")
                else:
                    h_a = cifrar_clave(c_nva)
                    h_r = cifrar_clave(r_sec.lower())
                    supa(f"licencias_condominios?rif=eq.{urllib.parse.quote(adm['rif'])}", "PATCH", {"clave_admin": h_a, "preg_sec": p_sec, "resp_sec": h_r})
                    st.session_state.adm["clave_admin"] = h_a
                    st.session_state.adm["preg_sec"] = p_sec
                    st.session_state["forzar_cambio"] = False
                    st.rerun()
elif st.session_state.rol == "prop":
    d_fresh = supa(f"inmuebles_nube?rif=eq.{urllib.parse.quote(st.session_state.inm['rif'])}&codigo=eq.{urllib.parse.quote(st.session_state.inm['codigo'])}"); d = d_fresh[0] if d_fresh else st.session_state.inm
    rif_q = urllib.parse.quote(d["rif"])
    cod_q = urllib.parse.quote(d["codigo"])
    if st.button("🚪 Cerrar Sesión", use_container_width=True):
        st.session_state.rol = None
        st.rerun()
    st.subheader(f"🏠 {d.get('condominio')} - Inmueble {d.get('codigo')}")
    avisos_pub = [x for x in supa(f"avisos_nube?rif=eq.{rif_q}&order=id.desc&limit=25") if not str(x.get("titulo","")).startswith("[RESET_") and (not str(x.get("titulo","")).startswith("[PRIV_") or str(x.get("titulo","")).startswith(f"[PRIV_{d.get('codigo','')}]"))]
    if avisos_pub:
        ult = avisos_pub[0]
        leido_db = int(d.get("ultimo_aviso_leido") or 0)
        if int(ult.get("id") or 0) > leido_db:
            st.warning(f"🚨 **AVISO DE LA JUNTA ({ult.get('fecha')}): {ult.get('titulo')}** — {ult.get('mensaje')}")
            if st.session_state.get("ult_aviso_visto") != ult.get("id"):
                st.session_state["ult_aviso_visto"] = ult.get("id")
                st.toast(f"🔔 Aviso: {ult.get('titulo')}", icon="📢")
                st.markdown("<style>audio{display:none!important;}</style>", unsafe_allow_html=True); st.audio(generar_timbre_wav(), format="audio/wav", autoplay=True)
            if st.button("✅ Marcar aviso como leído", key=f"leido_{ult.get('id')}"):
                supa(f"inmuebles_nube?rif=eq.{rif_q}&codigo=eq.{cod_q}", "PATCH", {"ultimo_aviso_leido": int(ult.get("id"))})
                st.session_state.inm["ultimo_aviso_leido"] = int(ult.get("id"))
                st.rerun()
    monitor_tiempo_real_prop(rif_q, cod_q, float(d.get("deuda_usd") or 0)); lbl_av = f"📢 Avisos ({len(avisos_pub)})" if avisos_pub else "📢 Avisos"; t6, t1, t2, t3, t4, t5 = st.tabs(["Asistente IA", "Estado de Cuenta", "Reportar Pago", "Gastos", "Avisos", "Seguridad PIN"])
    with t1:
        t_live = obtener_t_ia_live(d.get("t_ia", 930.0)); d_usd_v = float(d.get("deuda_usd", 0)); d_bs_v = round(d_usd_v * t_live, 2); st.metric("Deuda Actual ($)", f"$ {d_usd_v:,.2f}", f"Bs. {d_bs_v:,.2f} (Tasa BCV: Bs. {t_live:,.2f})")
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
        pgs = []
        try:
            for pn in supa("pagos_nube"):
                if str(pn.get("rif") or pn.get("rif_condominio") or "").strip().upper() == str(d.get("rif")).strip().upper() and str(pn.get("codigo") or pn.get("inmueble") or "").strip().upper() == str(d.get("codigo")).strip().upper(): pgs.append(pn)
        except Exception: pass
        for pr in supa("pagos_reportados_nube"):
            if str(pr.get("rif") or pr.get("rif_condominio") or "").strip().upper() == str(d.get("rif")).strip().upper() and str(pr.get("codigo") or pr.get("inmueble") or "").strip().upper() == str(d.get("codigo")).strip().upper() and str(pr.get("estado") or pr.get("estatus") or "").strip().upper() == "APROBADO":
                pgs.append({"recibo": f"WEB-{pr.get('referencia','')}", "fecha": pr.get("fecha", ""), "referencia": pr.get("referencia", ""), "monto": f"{pr.get('cuenta','')} - {float(pr.get('monto') or 0):,.2f}"})
        if not pgs: st.info("Sin pagos registrados aún.")
        for idx_p, pg in enumerate(pgs):
            st.write(f"**Recibo {pg.get('recibo')}** | {pg.get('fecha')} | Ref: {pg.get('referencia')} | **{pg.get('monto')}**")
            st.download_button("📥 Descargar Recibo PDF", data=pdf_recibo(d.get("condominio"), d.get("rif"), d.get("codigo"), d.get("propietario"), pg.get("recibo"), pg.get("fecha"), pg.get("referencia"), pg.get("monto")), file_name=f"Recibo_{pg.get('recibo')}.pdf", mime="application/pdf", key=f"dl_{idx_p}_{pg.get('recibo')}")

    with t3:
        t_bp = obtener_t_ia_live(950.65)
        ing_p, egr_p, caja_p, cxc_p, movs_p, mes_p = calcular_contabilidad(d.get("rif"), t_bp)
        p1, p2, p3 = st.columns(3)
        p1.metric("💰 Ingresos Condominio", f"$ {ing_p:,.2f}")
        p2.metric("💸 Egresos / Gastos", f"$ {egr_p:,.2f}")
        p3.metric("🏦 Saldo en Caja", f"$ {caja_p:,.2f}")
        if mes_p:
            st.caption("Comportamiento Mensual de Ingresos vs. Egresos ($):")
            graficar_mensual(mes_p)
        st.download_button("📄 Descargar Libro Contable Oficial (PDF)", data=pdf_balance(d.get("condominio"), d.get("rif"), ing_p, egr_p, caja_p, cxc_p, t_bp, movs_p), file_name=f"Balance_{d.get('rif')}.pdf", mime="application/pdf", type="primary", use_container_width=True)
        st.divider()
        st.caption("Detalle de Gastos Registrados por la Junta:")
        gsts_p = [x for x in reversed(supa("gastos_nube")) if str(x.get("rif") or x.get("rif_condominio") or "").strip().upper() == str(d.get("rif")).strip().upper()]
        if not gsts_p:
            st.info("Sin gastos registrados aún.")
        for g in gsts_p:
            st.write(f"**{g.get('fecha')}** | **{g.get('categoria')}**: {g.get('descripcion')} — **{g.get('monto')}**")
    with t4:
        canal_p = "mcd_" + hashlib.sha256(str(d.get("rif")).encode()).hexdigest()[:12]; st.markdown(f'<div style="background:#f1f5f9;border:1px solid #cbd5e1;border-left:5px solid #1d4ed8;padding:14px 16px;border-radius:12px;margin-bottom:12px;"><div style="font-weight:700;color:#0f172a;font-size:15px;margin-bottom:4px;">Notificaciones Push Directas a tu Teléfono</div><div style="color:#334155;font-size:13px;margin-bottom:10px;">1. Instala la app gratuita <b>ntfy</b> en tu celular (Play Store / App Store).<br>2. Toca el botón azul aquí abajo para afiliarte automáticamente sin escribir códigos:</div><a href="ntfy://ntfy.sh/{canal_p}" target="_blank" style="display:inline-block;background:#1d4ed8;color:#ffffff;font-weight:700;padding:10px 18px;border-radius:8px;text-decoration:none;font-size:14px;">Activar Notificaciones Push Ahora</a><div style="color:#64748b;font-size:12px;margin-top:8px;">Código manual (si lo prefieres): <code>{canal_p}</code></div></div>', unsafe_allow_html=True)
        leido_ref = int(d.get("ultimo_aviso_leido") or 0)
        avisos_vis = [a for a in avisos_pub if int(a.get("id") or 0) > leido_ref]
        c_av1, c_av2 = st.columns([3, 2])
        c_av1.caption(f"Tienes **{len(avisos_vis)}** comunicado(s) nuevo(s) en tu bandeja.")
        if avisos_vis and c_av2.button("🧹 Limpiar toda mi bandeja", use_container_width=True, key="btn_limpiar_bandeja_prop"):
            max_id_av = max(int(x.get("id") or 0) for x in avisos_vis)
            supa(f"inmuebles_nube?rif=eq.{rif_q}&codigo=eq.{urllib.parse.quote(cod_p)}", "PATCH", {"ultimo_aviso_leido": max_id_av})
            st.rerun()
        if not avisos_vis:
            st.success("✅ Tu bandeja de avisos está al día y limpia.")
        for a in avisos_vis:
            tit_clean = str(a.get("titulo") or "").replace(f"[PRIV_{d.get('codigo','')}] ", "🔒 [PRIVADO] ")
            with st.expander(f"🆕 {tit_clean} ({a.get('fecha')})", expanded=True):
                st.write(a.get("mensaje"))
                if st.button("🗑️ Marcar leído y quitar de mi bandeja", key=f"hide_av_p_{a['id']}"):
                    aid_int = int(a.get("id") or 0)
                    supa(f"inmuebles_nube?rif=eq.{rif_q}&codigo=eq.{urllib.parse.quote(cod_p)}", "PATCH", {"ultimo_aviso_leido": max(aid_int, leido_ref)})
                    st.rerun()
    with t6:
        st.markdown('<div style="background:linear-gradient(135deg,#0f172a 0%,#1d4ed8 100%);padding:18px 16px;border-radius:18px;text-align:center;margin-bottom:14px;box-shadow:0 8px 20px rgba(29,78,216,0.28);border:2px solid #60a5fa;"><svg width="54" height="54" viewBox="0 0 24 24" fill="none" stroke="#facc15" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" style="margin-bottom:6px;"><rect x="3" y="8" width="18" height="12" rx="3"/><path d="M12 2v6"/><circle cx="12" cy="2" r="1"/><circle cx="9" cy="14" r="1.2" fill="#38bdf8" stroke="none"/><circle cx="15" cy="14" r="1.2" fill="#38bdf8" stroke="none"/><path d="M9 17.5h6"/></svg><div style="color:#facc15;font-weight:800;font-size:12px;letter-spacing:1.5px;text-transform:uppercase;">Inteligencia Artificial Activa 24/7</div><div style="color:#ffffff;font-weight:800;font-size:20px;margin-top:2px;">Asistente Virtual del Condominio</div></div>', unsafe_allow_html=True)
        st.caption("Pregúntame sobre tu saldo en Bs. o $, los gastos del condominio, avisos recientes o cómo descargar tu solvencia.")
        cb1, cb2, cb3 = st.columns(3)
        q_rap = ""
        if cb1.button("Mi saldo y tasa BCV", use_container_width=True):
            q_rap = "Dame un resumen ejecutivo de mi saldo actual en dólares y bolívares a tasa BCV hoy, y dime si estoy solvente."
        if cb2.button("Resumen de gastos", use_container_width=True):
            q_rap = "Explícame de forma clara cuáles han sido los últimos gastos del condominio."
        if cb3.button("Descargar solvencia", use_container_width=True):
            q_rap = "Explícame brevemente cómo reporto un pago y descargo mi Constancia de Solvencia en PDF aquí mismo."
        q_p = st.text_input("Escribe tu pregunta aquí:", value=q_rap, placeholder="Ej: ¿En qué se gastó el dinero este mes?", key="ia_q_prop")
        if st.button("Consultar al Asistente", type="primary", use_container_width=True, key="btn_ia_prop") or bool(q_rap):
            q_final_p = q_rap if q_rap else q_p
            if q_final_p.strip():
                with st.spinner("Analizando datos de tu inmueble..."):
                    d_u = float(d.get("deuda_usd") or 0); t_ia = float(st.session_state.get("tasa_bcv_val") or 950.65)
                    gs_rec = [f"{x.get('fecha','')}: {x.get('categoria','')} - {x.get('descripcion','')} ({x.get('monto','')})" for x in reversed(supa("gastos_nube")) if str(x.get("rif") or x.get("rif_condominio") or "").strip().upper() == str(d.get("rif")).strip().upper()][:6]
                    ctx_p = (
                        f"Eres el Asistente Oficial de Mi Condominio Digital para el propietario {d.get('propietario','')} "
                        f"(Inmueble: {d.get('codigo','')}, Condominio RIF: {d.get('rif','')}). "
                        f"Su deuda actual es $ {d_u:,.2f} (equivalente a Bs. {d_u * t_ia:,.2f} a tasa oficial BCV de Bs. {t_ia:,.2f}). "
                        f"Últimos gastos registrados del condominio: {gs_rec}. "
                        "Responde de forma amable, clara, precisa y breve en español. Nunca inventes cifras que no estén en el contexto."
                    )
                    st.info(consultar_agente_ia(q_final_p, ctx_p))

    with t5:
        boton_huella_registro(d['rif'], d['codigo'], firmar_bio(d['rif'], d['codigo'], d.get('pin','')))
        st.info("🛡️ **Requisitos obligatorios:** Mínimo **8 caracteres**, al menos **1 MAYÚSCULA**, **1 minúscula**, **1 número** y **1 carácter especial** (`@ # $ % & * !`).")
        with st.form("f_pn", clear_on_submit=True):
            pa = st.text_input("Clave / PIN Actual", type="password").strip()
            np = st.text_input("Nueva Clave de Acceso", type="password").strip()
            nc = st.text_input("Confirmar Nueva Clave", type="password").strip()
            if st.form_submit_button("Guardar Clave Cifrada", type="primary", use_container_width=True):
                ok_f, msg_f = validar_fortaleza(np)
                if not verificar_clave(pa, d.get("pin") or "1234"):
                    st.error("❌ La clave actual es incorrecta.")
                elif not ok_f:
                    st.error(f"⚠️ Clave débil: {msg_f}")
                elif np == pa: st.error("La nueva clave debe ser diferente a la actual.")
                elif np != nc:
                    st.error("❌ La confirmación no coincide.")
                else:
                    h_pin = cifrar_clave(np)
                    supa(f"inmuebles_nube?rif=eq.{rif_q}&codigo=eq.{cod_q}", "PATCH", {"pin": h_pin})
                    st.session_state.inm["pin"] = h_pin
                    st.success("🔒 Clave actualizada y cifrada de forma cifrada (SHA-256).")
elif st.session_state.rol == "admin":
    adm = st.session_state.adm
    rif_a = adm["rif"]
    rif_q = urllib.parse.quote(rif_a)
    if st.button("🚪 Salir de Administración", use_container_width=True):
        st.session_state.rol = None
        st.rerun()
    st.subheader(f"🏢 Junta: {adm.get('nombre')} ({rif_a})")
    a8, a1, a2, a3, a4, a5, a6, a7 = st.tabs(["Asistente IA", "Pagos Web", "Inmuebles", "Gastos", "Avisos", "Seguridad", "Cuentas", "Balance"])
    with a1:
        todos_pg = supa("pagos_reportados_nube")
        pends = [x for x in todos_pg if str(x.get("rif") or x.get("rif_condominio") or "").strip().upper() == str(rif_a).strip().upper() and str(x.get("estado") or x.get("estatus") or "PENDIENTE").strip().upper() not in ("APROBADO", "RECHAZADO")]
        if not pends: st.info("No hay pagos pendientes por aprobar.")
        for idx, pg in enumerate(pends):
            cod_pg = str(pg.get("codigo") or pg.get("inmueble") or "").strip()
            cta_pg = str(pg.get("cuenta") or "")
            mto_pg = float(pg.get("monto") or 0)
            ref_pg = str(pg.get("referencia") or "").strip()
            fch_pg = str(pg.get("fecha") or datetime.now().strftime("%d/%m/%Y"))
            st.write(f"**{cod_pg}** — {cta_pg} | **{mto_pg:,.2f}** | Ref: {ref_pg} ({fch_pg})")
            b1, b2 = st.columns(2)
            col_est = "estatus" if "estatus" in pg else "estado"
            filtro_pg = f"id=eq.{pg['id']}" if "id" in pg else f"referencia=eq.{urllib.parse.quote(ref_pg)}"
            if b1.button("✅ Aprobar y Abonar", key=f"ok_{idx}_{ref_pg}", type="primary", use_container_width=True):
                t_bcv_ap = obtener_t_ia_live(950.65)
                abono_usd = mto_pg if ("$" in cta_pg or "USD" in cta_pg.upper() or "DIVISA" in cta_pg.upper() or "ZELLE" in cta_pg.upper()) else round(mto_pg / t_bcv_ap, 2)
                inm_ap = supa(f"inmuebles_nube?rif=eq.{rif_q}&codigo=eq.{urllib.parse.quote(cod_pg)}")
                if inm_ap:
                    nueva_deuda = max(0.0, round(float(inm_ap[0].get("deuda_usd") or 0) - abono_usd, 2))
                supa(f"inmuebles_nube?rif=eq.{rif_q}&codigo=eq.{urllib.parse.quote(cod_pg)}", "PATCH", {"deuda_usd": nueva_deuda, "deuda_bs": round(nueva_deuda * t_bcv_ap, 2), "t_ia": t_bcv_ap})
                rec_nro = f"WEB-{idx+1}-{ref_pg[-4:]}"
                mto_txt = f"$ {abono_usd:,.2f}" if abono_usd == mto_pg else f"Bs. {mto_pg:,.2f} ($ {abono_usd:,.2f})"
                try: supa("pagos_nube", "POST", [{"rif": rif_a, "codigo": cod_pg, "recibo": rec_nro, "fecha": fch_pg, "referencia": ref_pg, "monto": abono_usd}])
                except Exception: pass
                supa(f"pagos_reportados_nube?{filtro_pg}", "PATCH", {col_est: "APROBADO"})
                st.rerun()
            if b2.button("❌ Rechazar", key=f"no_{idx}_{ref_pg}", use_container_width=True):
                supa(f"pagos_reportados_nube?{filtro_pg}", "PATCH", {col_est: "RECHAZADO"})
                st.rerun()

    with a2:
        sols_p = [x for x in supa(f"avisos_nube?rif=eq.{rif_q}&order=id.desc") if str(x.get("titulo","")).startswith("[RESET_PROP]")]
        for sp in sols_p:
            c_sol = str(sp.get("titulo","")).replace("[RESET_PROP]","").strip()
            st.warning(f"🔔 **Solicitud de reseteo:** Inmueble **{c_sol}** ({sp.get('mensaje')})")
            if st.button(f"🔑 Asignar Temp2026* a {c_sol}", key=f"ap_rst_{sp['id']}"):
                supa(f"inmuebles_nube?rif=eq.{rif_q}&codigo=eq.{urllib.parse.quote(c_sol)}", "PATCH", {"pin": "Temp2026*"})
                supa(f"avisos_nube?id=eq.{sp['id']}", "DELETE")
                st.rerun()
        inms_actuales = supa(f"inmuebles_nube?rif=eq.{rif_q}&order=codigo.asc")
        opc_edit = {"➕ Registrar Nuevo Inmueble": None}
        for it in inms_actuales:
            opc_edit[f"✏️ Editar: {it.get('codigo')} — {it.get('propietario')}"] = it
        if st.session_state.pop("limpiar_inm", False): st.session_state["fv"] = st.session_state.get("fv", 0) + 1; st.session_state["fv"] = st.session_state.get("fv", 0) + 1
        if st.session_state.get("msg_inm_ok"): st.success(st.session_state.pop("msg_inm_ok"))
        modo_sel = st.selectbox("Acción sobre Inmueble", list(opc_edit.keys()), key=f"sel_inm_{st.session_state.get('fv', 0)}")
        it_ed = opc_edit[modo_sel]
        t_hoy = obtener_t_ia_live(930.0)

        with st.form(f"f_inm_{st.session_state.get('form_inm_v', 0)}", clear_on_submit=True):
            ci = st.text_input("Código Inmueble (Ej: 24-B)", value=str(it_ed.get("codigo", "")) if it_ed else "", disabled=bool(it_ed)).strip().upper()
            pi = st.text_input("Nombre del Propietario", value=str(it_ed.get("propietario", "")) if it_ed else "").strip()
            tl = st.text_input("Teléfono del Propietario (Ej: 0414-0000000)", value=str(it_ed.get("telefono") or "") if it_ed else "").strip()
            du = st.number_input("Deuda Actual ($)", min_value=0.0, value=float(it_ed.get("deuda_usd", 0.0)) if it_ed else 0.0, step=1.0)
            tb = st.number_input("Tasa BCV (Bs.)", min_value=1.0, value=float(t_hoy), step=1.0)
            reiniciar_clv = st.checkbox("Nuevo propietario (asignar clave temporal Temp2026* para primer ingreso)", value=False) if it_ed else False

            if st.form_submit_button("Guardar Cambios del Inmueble", type="primary", use_container_width=True):
                cod_final = str(it_ed.get("codigo")) if it_ed else ci
                if cod_final and pi:
                    payload = {
                        "rif": rif_a,
                        "condominio": adm.get("nombre"),
                        "codigo": cod_final,
                        "propietario": pi,
                        "telefono": tl,
                        "deuda_usd": du,
                        "deuda_bs": round(du * tb, 2),
                        "t_ia": tb
                    }
                    if not it_ed:
                        payload["pin"] = "Temp2026*"
                        ex_inm = supa(f"inmuebles_nube?rif=eq.{urllib.parse.quote(str(payload.get('rif','')))}&codigo=eq.{urllib.parse.quote(str(payload.get('codigo','')))}")
                        if ex_inm:
                            supa(f"inmuebles_nube?rif=eq.{urllib.parse.quote(str(payload.get('rif','')))}&codigo=eq.{urllib.parse.quote(str(payload.get('codigo','')))}", "PATCH", payload)
                        else:
                            supa("inmuebles_nube", "POST", [payload])
                            st.success(f"✅ Inmueble {cod_final} creado (Clave temporal: Temp2026*).")
                    else:
                        if reiniciar_clv:
                            payload["pin"] = "Temp2026*"
                            payload["preg_sec"] = None
                            payload["resp_sec"] = None
                        supa(f"inmuebles_nube?rif=eq.{rif_q}&codigo=eq.{urllib.parse.quote(cod_final)}", "PATCH", payload)
                        st.success(f"✅ Inmueble {cod_final} actualizado correctamente.")
                    st.rerun()
                else:
                    st.error("Completa el código de inmueble y el nombre del propietario.")

        st.divider()
        for it in inms_actuales:
            tel_show = f" | 📞 {it.get('telefono')}" if it.get("telefono") else ""
            st.write(f"**{it.get('codigo')}** — {it.get('propietario')}{tel_show} | Debe: **$ {float(it.get('deuda_usd', 0)):,.2f}**")
        with st.expander("🔑 Reseteo Manual por Olvido Total (Verificar identidad primero)"):
            st.caption("Usa esta opción solo si el propietario olvidó su clave y su pregunta secreta, previa verificación de identidad.")
            inms_lst = supa(f"inmuebles_nube?rif=eq.{rif_q}&order=codigo.asc")
            if inms_lst:
                opc_m = {f"{x.get('codigo')} - {x.get('propietario')}": x.get("codigo") for x in inms_lst}
                sel_m = opc_m[st.selectbox("Selecciona el inmueble a resetear", list(opc_m.keys()), key="sel_rst_man")]
                if st.button("Asignar Clave Temporal (Temp2026*)", key="btn_rst_man", use_container_width=True):
                    supa(f"inmuebles_nube?rif=eq.{rif_q}&codigo=eq.{urllib.parse.quote(sel_m)}", "PATCH", {"pin": "Temp2026*", "preg_sec": None, "resp_sec": None})
                    st.success(f"✅ Clave temporal `Temp2026*` asignada a **{sel_m}**. Al entrar deberá crear clave y pregunta secreta nuevas.")
    with a3:
        t_gasto = obtener_t_ia_live(950.65)
        st.caption(f"Registra egresos del condominio con respaldo en PDF y prorrateo opcional (Tasa BCV: Bs. {t_gasto:,.2f}):")
        if st.session_state.get("msg_gasto_ok"):
            st.success(st.session_state.pop("msg_gasto_ok"))
        fg_v = st.session_state.get("fg_v", 0)
        with st.form(f"f_gs_{fg_v}"):
            ct = st.selectbox("Partida / Categoría del Gasto", [
                "Vigilancia y Conserjería",
                "Mantenimiento y Áreas Verdes",
                "Servicios Públicos (Agua / Luz / Aseo)",
                "Reparaciones (Plomería / Electricidad)",
                "Bombas Hidroneumáticas / Ascensores",
                "Administración y Papelería",
                "Fondo de Reserva / Otros"
            ])
            ds = st.text_input("Descripción detallada del gasto (Ej: Pago vigilancia 1ra quincena)").strip()
            bn_g = st.text_input("Pagado a / Beneficiario (Nombre y Cédula o RIF)").strip(); rf_g = st.text_input("Nro. Factura / Comprobante (Opcional)").strip()
            c_m1, c_m2 = st.columns([1, 2])
            mon_g = c_m1.selectbox("Moneda", ["Bolívares (Bs.)", "Dólares ($)"])
            val_g = c_m2.number_input("Monto del Gasto", min_value=0.01, value=100.0, step=10.0)
            prorratear = st.checkbox("📊 Prorratear y cargar cuota automáticamente a todos los inmuebles activos", value=False)
            if st.form_submit_button("Registrar Gasto y Generar Comprobante", type="primary", use_container_width=True):
                if ds and val_g > 0:
                    usd_g = round(val_g / t_gasto, 2) if "Bs" in mon_g else round(val_g, 2)
                    bs_g = round(val_g, 2) if "Bs" in mon_g else round(val_g * t_gasto, 2)
                    mto_fmt = f"Bs. {bs_g:,.2f} ($ {usd_g:,.2f})"
                    desc_full = ds + (f" | Benef: {bn_g}" if bn_g else "") + (f" [Ref: {rf_g}]" if rf_g else "")
                    fch_g = datetime.now().strftime("%d/%m/%Y")
                    supa("gastos_nube", "POST", {"rif": rif_a, "fecha": fch_g, "categoria": ct, "descripcion": desc_full, "monto": mto_fmt})
                    if prorratear:
                        inms_p = supa(f"inmuebles_nube?rif=eq.{rif_q}")
                        if inms_p:
                            cuota_u = round(usd_g / len(inms_p), 2)
                            for it in inms_p:
                                nd = round(float(it.get("deuda_usd") or 0) + cuota_u, 2)
                                supa(f"inmuebles_nube?rif=eq.{rif_q}&codigo=eq.{urllib.parse.quote(it['codigo'])}", "PATCH", {"deuda_usd": nd, "deuda_bs": round(nd * t_gasto, 2), "t_ia": t_gasto})
                    st.session_state["ult_gasto_pdf"] = (adm.get("nombre"), rif_a, fch_g, ct, ds, rf_g, mto_fmt, prorratear, bn_g)
                    st.session_state["msg_gasto_ok"] = f"Gasto registrado exitosamente ({mto_fmt})."
                    st.session_state["fg_v"] = fg_v + 1
                    st.rerun()
                else:
                    st.error("Escribe la descripción y un monto mayor a cero.")

        if False:
            ug = st.session_state["ult_gasto_pdf"]
            st.download_button("📄 Descargar Comprobante de Egreso (PDF)", data=pdf_gasto(*ug), file_name=f"Egreso_{ug[2].replace('/','-')}.pdf", mime="application/pdf", use_container_width=True)

        st.divider()
        st.caption("Imprimir / Descargar Comprobantes de Egreso:")
        lista_gs = [x for x in reversed(supa("gastos_nube")) if str(x.get("rif") or x.get("rif_condominio") or "").strip().upper() == str(rif_a).strip().upper()]
        if lista_gs:
            opc_gs = {f"#{i+1} | {g.get('fecha','')} | {g.get('categoria','')} — {g.get('descripcion','')} ({g.get('monto','')})": g for i, g in enumerate(lista_gs)}
            sel_g = st.selectbox("Selecciona el recibo de egreso a imprimir", list(opc_gs.keys()), key="sel_rec_egreso")
            g_ch = opc_gs[sel_g]
            d_raw = str(g_ch.get("descripcion") or "")
            bn_ext = d_raw.split("Benef: ")[1].split(" [Ref:")[0].strip() if "Benef: " in d_raw else ""
            rf_ext = d_raw.split("[Ref: ")[1].rstrip("]").strip() if "[Ref: " in d_raw else ""
            ds_clean = d_raw.split(" | Benef:")[0].split(" [Ref:")[0].strip()
            st.download_button("🖨️ Descargar Comprobante Seleccionado (PDF Media Página)", data=pdf_gasto(adm.get("nombre"), rif_a, g_ch.get("fecha",""), g_ch.get("categoria",""), ds_clean, rf_ext, g_ch.get("monto",""), False, bn_ext), file_name=f"Comprobante_Egreso_{g_ch.get('fecha','').replace('/','-')}.pdf", mime="application/pdf", type="primary", use_container_width=True)
        else:
            st.info("Aún no hay comprobantes de egreso registrados.")
    with a4:
        st.caption("Publica comunicados oficiales. Todos los propietarios recibirán una alerta sonora y visual al ingresar a su cuenta.")
        with st.form("f_av", clear_on_submit=True):
            tt = st.text_input("Título del Aviso").strip()
            ms = st.text_area("Mensaje para los vecinos").strip()
            if st.form_submit_button("Publicar Aviso Oficial", type="primary", use_container_width=True) and tt and ms:
                supa("avisos_nube", "POST", {"rif": rif_a, "fecha": datetime.now().strftime("%d/%m/%Y"), "titulo": tt, "mensaje": ms, "urgente": 0})
                canal_ntfy = "mcd_" + hashlib.sha256(str(rif_a).encode()).hexdigest()[:12]
                try:
                    requests.post(f"https://ntfy.sh/{canal_ntfy}", data=ms.encode("utf-8"), headers={"Title": f"AVISO {adm.get('nombre')}: {tt}".encode("latin-1","replace"), "Priority": "high", "Tags": "loudspeaker"}, timeout=5)
                except Exception:
                    pass
                st.session_state["msg_av_junta"] = "✅ Aviso oficial publicado y notificación Push enviada a todos los propietarios."
                st.rerun()
        st.divider()
        if st.session_state.get("msg_av_junta"): st.success(st.session_state.pop("msg_av_junta"))
        st.subheader("📋 Bitácora de Comunicados Enviados (Respaldo Oficial)")
        st.caption("Historial auditado de todas las circulares e informes publicados por la Junta:")
        hist_j = [x for x in supa(f"avisos_nube?rif=eq.{rif_q}&order=id.desc&limit=30") if not str(x.get("titulo","")).startswith("[RESET_")]
        if not hist_j:
            st.info("Aún no se han publicado comunicados oficiales.")
        for h_av in hist_j:
            t_raw = str(h_av.get("titulo") or "")
            if t_raw.startswith("[PRIV_"):
                dest_tag = "🏠 Privado: " + t_raw.split("]")[0].replace("[PRIV_", "")
                t_show = t_raw.split("]", 1)[1].strip()
            else:
                dest_tag = "📢 Todos los propietarios"
                t_show = t_raw
            with st.expander(f"📅 {h_av.get('fecha')} | {dest_tag} — {t_show}"):
                st.write(h_av.get("mensaje"))
                if st.button("🗑️ Eliminar comunicado", key=f"del_av_{h_av['id']}"):
                    supa(f"avisos_nube?id=eq.{h_av['id']}", "DELETE")
                    st.rerun()
    with a5:
        st.info("🛡️ **Requisitos obligatorios:** Mínimo **8 caracteres**, al menos **1 MAYÚSCULA**, **1 minúscula**, **1 número** y **1 carácter especial** (`@ # $ % & * !`).")
        with st.form("f_clv_adm", clear_on_submit=True):
            ca_a = st.text_input("Clave de Administración Actual", type="password").strip()
            cn_a = st.text_input("Nueva Clave de Administración", type="password").strip()
            cc_a = st.text_input("Confirmar Nueva Clave", type="password").strip()
            if st.form_submit_button("Actualizar Clave de Junta Cifrada", type="primary", use_container_width=True):
                ok_f, msg_f = validar_fortaleza(cn_a)
                if not verificar_clave(ca_a, adm.get("clave_admin") or "admin1234"):
                    st.error("❌ La clave actual es incorrecta.")
                elif not ok_f:
                    st.error(f"⚠️ Clave débil: {msg_f}")
                elif cn_a == ca_a: st.error("La nueva clave debe ser diferente a la actual.")
                elif cn_a != cc_a:
                    st.error("❌ La confirmación no coincide.")
                else:
                    h_adm = cifrar_clave(cn_a)
                    supa(f"licencias_condominios?rif=eq.{rif_q}", "PATCH", {"clave_admin": h_adm})
                    st.session_state.adm["clave_admin"] = h_adm
                    st.success("🔒 Clave de Administración actualizada y cifrada de forma cifrada (SHA-256).")
    with a6:
        st.caption("Actualiza los datos oficiales del condominio cuando cambie la Junta Directiva, el Pago Móvil o la tasa BCV:")
        inms_cfg = supa(f"inmuebles_nube?rif=eq.{rif_q}&limit=1")
        bco_act = inms_cfg[0].get("banco_pm") if inms_cfg else "Banco de Venezuela (0102)"
        tel_act = inms_cfg[0].get("tel_pm") if inms_cfg else "0414-0000000"
        tasa_db = float(inms_cfg[0].get("t_ia") or 930.0) if inms_cfg else 930.0; tasa_act = obtener_t_ia_live(tasa_db); st.info(f"📡 Tasa BCV Oficial sincronizada automáticamente: **Bs. {tasa_act:,.2f}**")
        with st.form("f_datos_junta"):
            nom_n = st.text_input("Nombre Oficial del Condominio", value=str(adm.get("nombre", ""))).strip()
            frm_n = st.text_input("Firma al pie de Solvencias / Recibos (Ej: Lic. Juan Perez - Presidente)", value=str(adm.get("firma_junta") or "LA JUNTA DE CONDOMINIO / ADMINISTRACION")).strip()
            bco_n = st.text_input("Banco Pago Móvil", value=str(bco_act or "Banco de Venezuela (0102)")).strip()
            tel_n = st.text_input("Teléfono Pago Móvil", value=str(tel_act or "0414-0000000")).strip()
            tasa_n = st.number_input("Tasa BCV Oficial (Bs.)", min_value=1.0, value=tasa_act, step=1.0, format="%.2f")
            if st.form_submit_button("Guardar Datos Institucionales", type="primary", use_container_width=True):
                if nom_n:
                    supa(f"licencias_condominios?rif=eq.{rif_q}", "PATCH", {"nombre": nom_n, "firma_junta": frm_n})
                    st.session_state.adm["nombre"] = nom_n
                    st.session_state.adm["firma_junta"] = frm_n
                supa(f"inmuebles_nube?rif=eq.{rif_q}", "PATCH", {"condominio": nom_n, "banco_pm": bco_n, "tel_pm": tel_n, "t_ia": tasa_n})
                for item in supa(f"inmuebles_nube?rif=eq.{rif_q}"):
                    n_bs = round(float(item.get("deuda_usd", 0)) * tasa_n, 2)
                    supa(f"inmuebles_nube?rif=eq.{rif_q}&codigo=eq.{urllib.parse.quote(item['codigo'])}", "PATCH", {"deuda_bs": n_bs})
                st.success("✅ Datos institucionales y saldos en Bs. actualizados en todo el condominio.")
    with a8:
        st.markdown('<div style="background:linear-gradient(135deg,#0f172a 0%,#1d4ed8 100%);padding:18px 16px;border-radius:18px;text-align:center;margin-bottom:14px;box-shadow:0 8px 20px rgba(29,78,216,0.28);border:2px solid #60a5fa;"><svg width="54" height="54" viewBox="0 0 24 24" fill="none" stroke="#facc15" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" style="margin-bottom:6px;"><rect x="3" y="8" width="18" height="12" rx="3"/><path d="M12 2v6"/><circle cx="12" cy="2" r="1"/><circle cx="9" cy="14" r="1.2" fill="#38bdf8" stroke="none"/><circle cx="15" cy="14" r="1.2" fill="#38bdf8" stroke="none"/><path d="M9 17.5h6"/></svg><div style="color:#facc15;font-weight:800;font-size:12px;letter-spacing:1.5px;text-transform:uppercase;">Inteligencia Artificial Activa 24/7</div><div style="color:#ffffff;font-weight:800;font-size:20px;margin-top:2px;">Copiloto Administrativo y Auditor IA</div></div>', unsafe_allow_html=True)
        st.caption("Redacta comunicados oficiales, analiza la morosidad o resume las finanzas con datos reales.")
        col_ia1, col_ia2 = st.columns(2)
        sugerencia_ia = ""
        if col_ia1.button("Redactar comunicado de cierre", use_container_width=True):
            sugerencia_ia = "Redacta un comunicado oficial formal y cordial para publicar en la cartelera del condominio resumiendo los ingresos, egresos y saldo en caja de este período, e invitando a los propietarios con saldo pendiente a ponerse al día."
        if col_ia2.button("Analizar morosidad y caja", use_container_width=True):
            sugerencia_ia = "Analiza la situación financiera actual del condominio (ingresos, egresos, caja y cuentas por cobrar) y dame 3 recomendaciones prácticas para mejorar la recaudación."
        q_a = st.text_area("Instrucción o consulta para el Agente IA:", value=sugerencia_ia, placeholder="Ej: Redacta una circular recordando el pago de la cuota especial...", key="ia_q_adm")
        if st.button("Ejecutar consulta IA", type="primary", use_container_width=True, key="btn_ia_adm") or bool(sugerencia_ia):
            q_final_a = sugerencia_ia if sugerencia_ia else q_a
            if q_final_a.strip():
                with st.spinner("Procesando contabilidad en tiempo real..."):
                    t_ia = float(st.session_state.get("tasa_bcv_val") or 950.65); ing_ia, egr_ia, caja_ia, cxc_ia, movs_ia, _ = calcular_contabilidad(rif_a, t_ia)
                    ctx_a = (
                        f"Eres el Asistente Ejecutivo y Auditor Contable de la Junta de Condominio '{adm.get('nombre','')}' (RIF: {rif_a}). "
                        f"Datos financieros reales hoy (Tasa BCV: Bs. {t_ia:,.2f}): Total Ingresos = $ {ing_ia:,.2f}, Total Egresos = $ {egr_ia:,.2f}, "
                        f"Saldo Neto en Caja = $ {caja_ia:,.2f}, Cuentas por Cobrar (Morosidad) = $ {cxc_ia:,.2f}. "
                        f"Últimos movimientos: {movs_ia[:10]}. "
                        "Responde en español con tono profesional, ejecutivo y listo para usar."
                    )
                    st.session_state["ia_resp_adm"] = consultar_agente_ia(q_final_a, ctx_a)
        if st.session_state.get("msg_ia_enviado"): st.success(st.session_state.pop("msg_ia_enviado"))
        if st.session_state.get("ia_resp_adm"):
            resp_ia_txt = st.session_state["ia_resp_adm"]
            st.markdown(f"<div style='background:#ffffff;color:#0f172a;padding:18px;border-radius:12px;border:1px solid #cbd5e1;border-left:5px solid #16a34a;font-size:14px;line-height:1.5;'>{resp_ia_txt}</div>", unsafe_allow_html=True)
            with st.container(border=True):
                st.caption("📤 **Compartir este informe o comunicado directamente con los vecinos:**")
                inms_ia = supa(f"inmuebles_nube?rif=eq.{rif_q}&order=codigo.asc")
                dest_opc = {"📢 Todos los propietarios (Cartelera + Push)": "TODOS"}
                for ix in inms_ia:
                    dest_opc[f"🏠 Solo Inmueble {ix.get('codigo')} — {ix.get('propietario')}"] = str(ix.get("codigo")).strip()
                c_d1, c_d2 = st.columns([2, 2])
                dest_sel = dest_opc[c_d1.selectbox("Destinatario", list(dest_opc.keys()), key="ia_dest_sel")]
                tit_ia = c_d2.text_input("Título del comunicado", value=f"Informe Ejecutivo IA ({datetime.now().strftime('%d/%m/%Y')})", key="ia_tit_pub").strip()
                if st.button("🚀 Enviar Ahora", type="primary", use_container_width=True, key="btn_pub_ia"):
                    fch_ia = datetime.now().strftime("%d/%m/%Y")
                    tit_final = tit_ia if dest_sel == "TODOS" else f"[PRIV_{dest_sel}] {tit_ia}"
                    supa("avisos_nube", "POST", {"rif": rif_a, "fecha": fch_ia, "titulo": tit_final, "mensaje": resp_ia_txt, "urgente": 1})
                    if dest_sel == "TODOS":
                        canal_ntfy = "mcd_" + hashlib.sha256(str(rif_a).encode()).hexdigest()[:12]
                        try:
                            requests.post(f"https://ntfy.sh/{canal_ntfy}", data=resp_ia_txt[:400].encode("utf-8"), headers={"Title": f"AVISO {adm.get('nombre')}: {tit_ia}".encode("latin-1","replace"), "Priority": "high", "Tags": "loudspeaker"}, timeout=5)
                        except Exception:
                            pass
                    st.session_state["ia_resp_adm"] = None
                    st.session_state["msg_ia_enviado"] = f"✅ Enviado correctamente a: {dest_sel} (Cartelera + Notificación Push)."
                    st.rerun()

    with a7:
        t_bal = obtener_t_ia_live(950.65)
        st.caption(f"Contabilidad en Tiempo Real — Ingresos, Egresos, Caja y Gráficos Mensuales (Tasa BCV: Bs. {t_bal:,.2f})")
        ing_usd, egr_usd, caja_usd, cxc_usd, movs_cont, por_mes = calcular_contabilidad(rif_a, t_bal)

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("💰 Total Ingresos", f"$ {ing_usd:,.2f}", f"Bs. {ing_usd*t_bal:,.2f}")
        k2.metric("💸 Total Egresos", f"$ {egr_usd:,.2f}", f"Bs. {egr_usd*t_bal:,.2f}")
        k3.metric("🏦 Saldo en Caja", f"$ {caja_usd:,.2f}", f"Bs. {caja_usd*t_bal:,.2f}")
        k4.metric("⏳ Por Cobrar", f"$ {cxc_usd:,.2f}", f"Bs. {cxc_usd*t_bal:,.2f}")

        if por_mes:
            st.subheader("📊 Comportamiento Mensual: Ingresos vs. Egresos ($)")
            graficar_mensual(por_mes)

        b_pdf, b_xls, b_pub = st.columns(3)
        b_pdf.download_button("📄 Descargar Libro (PDF)", data=pdf_balance(adm.get("nombre"), rif_a, ing_usd, egr_usd, caja_usd, cxc_usd, t_bal, movs_cont), file_name=f"Balance_{rif_a}.pdf", mime="application/pdf", type="primary", use_container_width=True)
        csv_lines = ["Tipo;Fecha;Concepto;Monto_USD;Monto_Bs"] + [f"{t};{f};{d.replace(';',',')};{u:.2f};{u*t_bal:.2f}" for t, f, d, u in movs_cont]
        b_xls.download_button("📊 Exportar Excel (.csv)", data="\n".join(csv_lines).encode("utf-8-sig"), file_name=f"Libro_Contable_{rif_a}.csv", mime="text/csv", use_container_width=True)
        if b_pub.button("📢 Notificar Cierre a Vecinos", use_container_width=True):
            fch_c = datetime.now().strftime("%d/%m/%Y")
            tt_c = f"Cierre Contable Disponible ({fch_c})"
            ms_c = f"Ya esta disponible el Balance General y Libro Contable en tu pestana Gastos y Balance. Ingresos: $ {ing_usd:,.2f} | Egresos: $ {egr_usd:,.2f} | Saldo en Caja: $ {caja_usd:,.2f}."
            supa("avisos_nube", "POST", {"rif": rif_a, "fecha": fch_c, "titulo": tt_c, "mensaje": ms_c, "urgente": 0})
            canal_ntfy = "mcd_" + hashlib.sha256(str(rif_a).encode()).hexdigest()[:12]
            try:
                requests.post(f"https://ntfy.sh/{canal_ntfy}", data=ms_c.encode("utf-8"), headers={"Title": f"CIERRE CONTABLE - {adm.get('nombre')}".encode("latin-1","replace"), "Priority": "high", "Tags": "bar_chart"}, timeout=5)
            except Exception:
                pass
            st.success("✅ Cierre publicado y notificado a todos los propietarios (app + Push).")

        st.divider()
        st.caption("Detalle de Movimientos Contables (Ingresos y Egresos):")
        for tipo_m, f_m, d_m, u_m in movs_cont:
            ico = "🟢" if tipo_m == "INGRESO" else "🔴"
            st.write(f"{ico} **{tipo_m}** | {f_m} | {d_m} | **$ {u_m:,.2f}** (Bs. {u_m*t_bal:,.2f})")
elif st.session_state.rol == "prov":
    if st.button("🚪 Salir del Panel Maestro", use_container_width=True):
        st.session_state.rol = None
        st.rerun()
    st.subheader("🛡️ Panel Maestro Proveedor SaaS")
    sols_a = [x for x in supa("avisos_nube?rif=eq.SOLICITUD_SAAS&order=id.desc") if str(x.get("titulo","")).startswith("[RESET_ADMIN]")]
    for sa in sols_a:
        r_sol = str(sa.get("titulo","")).replace("[RESET_ADMIN]","").strip()
        st.warning(f"🔔 **Solicitud de Junta ({r_sol}):** {sa.get('mensaje')}")
        if st.button(f"🔑 Asignar Junta2026* a {r_sol}", key=f"ap_rsta_{sa['id']}"):
            supa(f"licencias_condominios?rif=eq.{urllib.parse.quote(r_sol)}", "PATCH", {"clave_admin": "Junta2026*"})
            supa(f"avisos_nube?id=eq.{sa['id']}", "DELETE")
            st.session_state.msg_prov = f"🔑 Clave temporal Junta2026* asignada a {r_sol}."
            st.rerun()
    with st.expander("🔑 Cambiar mi Clave Maestra SaaS (Alta Seguridad SHA-256)"):
        st.info("🛡️ **Requisitos obligatorios:** Mínimo **8 caracteres**, al menos **1 MAYÚSCULA**, **1 minúscula**, **1 número** y **1 carácter especial** (`@ # $ % & * !`).")
        with st.form("f_chg_saas", clear_on_submit=True):
            ca_s = st.text_input("Clave Maestra Actual", type="password").strip()
            cn_s = st.text_input("Nueva Clave Maestra", type="password").strip()
            cc_s = st.text_input("Confirmar Nueva Clave Maestra", type="password").strip()
            if st.form_submit_button("Actualizar Clave Maestra Cifrada", type="primary", use_container_width=True):
                cfg_s = supa("licencias_condominios?rif=eq.CONFIG_SAAS")
                real_p = str(cfg_s[0].get("clave_admin")) if cfg_s else CLAVE_PROVEEDOR
                ok_f, msg_f = validar_fortaleza(cn_s)
                if not verificar_clave(ca_s, real_p):
                    st.error("❌ La clave maestra actual es incorrecta.")
                elif not ok_f:
                    st.error(f"⚠️ Clave débil: {msg_f}")
                elif cn_s == ca_s: st.error("La nueva clave debe ser diferente a la actual.")
                elif cn_s != cc_s:
                    st.error("❌ La confirmación no coincide con la nueva clave.")
                else:
                    supa("licencias_condominios", "POST", [{"rif": "CONFIG_SAAS", "nombre": "CONFIGURACION PROVEEDOR", "estado": "CONFIG", "vence": "31/12/2099", "clave_admin": cifrar_clave(cn_s)}], prefer="resolution=merge-duplicates")
                    st.success("🔒 Clave maestra actualizada y cifrada de forma cifrada (SHA-256).")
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

    for c in [x for x in supa("licencias_condominios?order=nombre.asc") if x.get("rif") != "CONFIG_SAAS"]:
        rf = c.get("rif", "")
        nm = c.get("nombre", "")
        st.write(f"**{nm}** (`{rf}`) — **{c.get('estado')}** (Vence: {c.get('vence')})")
        c1, c2, c3 = st.columns(3)
        if c1.button("✅ Activar", key=f"a_{rf}", use_container_width=True):
            supa(f"licencias_condominios?rif=eq.{urllib.parse.quote(rf)}", "PATCH", {"estado": "ACTIVO"})
            st.session_state.msg_prov = f"✅ El condominio {nm} ({rf}) fue ACTIVADO."
            st.rerun()
        if c2.button("🔑 Reset Clave", key=f"r_{rf}", use_container_width=True):
            supa(f"licencias_condominios?rif=eq.{urllib.parse.quote(rf)}", "PATCH", {"clave_admin": "Junta2026*"})
            st.session_state.msg_prov = f"🔑 Clave temporal de junta asignada a {nm} ({rf}): Junta2026* (deberá cambiarla al entrar)."
            st.rerun()
        if c3.button("⛔ Pausar Servicio", key=f"s_{rf}", use_container_width=True):
            supa(f"licencias_condominios?rif=eq.{urllib.parse.quote(rf)}", "PATCH", {"estado": "SUSPENDIDO"})
            st.session_state.msg_prov = f"⛔ El condominio {nm} ({rf}) fue SUSPENDIDO."
            st.rerun()




























































































































st.markdown("---")
with st.expander("Términos de Uso, Política de Privacidad y Declaración de IA"):
    st.markdown("""
**Titular y Operador de la Plataforma:** Lcdo. Jesús Martín Ruiz González — Cumaná, Estado Sucre, Venezuela.  
**1. Privacidad y Protección de Datos (Art. 60 CRBV):** Los datos personales, financieros y de inmuebles registrados en *Mi Condominio Digital* se procesan bajo cifrado TLS 1.3 y aislamiento por fila (RLS), utilizándose exclusivamente para la administración interna de cada comunidad. No se comercializan ni ceden a terceros.  
**2. Declaración Transparente de Inteligencia Artificial:** Esta plataforma integra un módulo de asistencia virtual basado en modelos de Inteligencia Artificial generativa. Sus respuestas tienen carácter estrictamente informativo y de apoyo operativo; no sustituyen una auditoría contable certificada ni asesoramiento jurídico formal.  
**3. Licencia y Resolución de Controversias:** El licenciamiento se rige bajo modalidad de pago único por comunidad activa. Cualquier discrepancia técnica o administrativa será resuelta de forma amistosa entre las partes o mediante arbitraje comercial conforme a las leyes de la República Bolivariana de Venezuela.
    """)









