import urllib.parse
import base64
import flet as ft
import json, urllib.request, urllib.parse
from datetime import datetime
from fpdf import FPDF

SUPABASE_URL = "https://atlyxdywhmrvlaihjyfj.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImF0bHl4ZHl3aG1ydmxhaWhqeWZqIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTU5OTYxNzMsImV4cCI6MjExMTU3MjE3M30.680mx_Ki-3SkQfIr389V8PGO7-N1wHI7UivzV_leS2k"

COLOR_PRIMARIO = "#1A237E"
COLOR_ACENTO = "#00897B"
COLOR_FONDO = "#F4F6F9"
COLOR_VERDE = "#2E7D32"
COLOR_ROJO = "#D9534F"
COLOR_NARANJA = "#EF6C00"

def supa_request(endpoint, method="GET", data=None):
    url = f"{SUPABASE_URL}/rest/v1/{endpoint}"
    headers = {"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}", "Content-Type": "application/json"}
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
    return sorted([(r["rif"].strip().upper(), r["nombre"].strip()) for r in rows if r.get("rif")], key=lambda x: x[1])

def registrar_pago_en_revision(rif, inmueble, cuenta, monto, referencia, fecha):
    supa_request("pagos_reportados_nube", "POST", {"rif": rif.upper(), "fecha": fecha, "inmueble": inmueble.upper(), "cuenta": cuenta, "monto": float(monto), "referencia": referencia, "estado": "En Revision"})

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
        lista_pagos.append({"fecha": r.get("fecha", "-"), "monto": f"{simb} {float(r.get('monto', 0)):,.2f}", "ref": r.get("referencia", "S/R"), "recibo": "Pendiente" if est != "Aprobado" else "OK", "estado": est})
    movs_ing = supa_request(f"movimientos_nube?rif=eq.{rif_q}&inmueble=eq.{cod_q}&tipo=eq.Ingreso&order=id.desc", "GET")
    for m in movs_ing:
        lista_pagos.append({"fecha": m.get("fecha", "-"), "monto": m.get("monto_txt", "Bs. 0,00"), "ref": m.get("referencia", "S/R"), "recibo": m.get("nro_recibo", "-"), "estado": "Aprobado"})
    movs_egr = supa_request(f"movimientos_nube?rif=eq.{rif_q}&tipo=eq.Egreso&order=id.desc&limit=15", "GET")
    lista_gastos = [{"fecha": g.get("fecha", "-"), "cat": g.get("categoria", "Gasto"), "desc": g.get("descripcion", ""), "monto": g.get("monto_txt", "Bs. 0,00")} for g in movs_egr]
    avisos_db = supa_request(f"avisos_nube?rif=eq.{rif_q}&order=id.desc&limit=15", "GET")
    lista_avisos = [{"fecha": a.get("fecha", "-"), "titulo": a.get("titulo", ""), "mensaje": a.get("mensaje", ""), "urgente": a.get("urgente", 0)} for a in avisos_db]
    return {"existe": True, "codigo": cod_real, "propietario": inm.get("propietario", "Propietario"), "condominio": inm.get("condominio", "Mi Condominio"), "rif": inm.get("rif", "J-00000000-0"), "banco_pm": inm.get("banco_pm") or "Banco de Venezuela (0102)", "tel_pm": inm.get("tel_pm") or "0414-0000000", "pin": str(inm.get("pin") or "1234"), "tasa": float(inm.get("tasa_bcv", 45.0)), "deuda_usd": float(inm.get("deuda_usd", 0.0)), "deuda_bs": float(inm.get("deuda_bs", 0.0)), "pagos": lista_pagos, "gastos": lista_gastos, "avisos": lista_avisos}

def main(page: ft.Page):
    page.title = "Mi Condominio - Propietarios"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = COLOR_FONDO
    page.padding = 0
    page.window.width = 415
    page.window.height = 790
    page.window.resizable = True
    estado_sesion = {"datos": None}
    def mostrar_snack(mensaje, color=COLOR_VERDE):
        page.snack_bar = ft.SnackBar(ft.Text(mensaje, color="white"), bgcolor=color)
        page.snack_bar.open = True
        page.update()
    def vista_login():
        page.clean()
        page.appbar = None
        page.navigation_bar = None
        try:
            condos = listar_condominios() or [("J-00000000-0", "Residencias El Mirador")]
        except Exception:
            condos = [("J-00000000-0", "Residencias El Mirador")]
        dd_condo = ft.Dropdown(label="Selecciona tu Condominio", value=condos[0][0], options=[ft.dropdown.Option(key=rf, text=f"{nm} ({rf})") for rf, nm in condos], bgcolor="white")
        txt_rif_manual = ft.TextField(color="#111111", label="RIF del Condominio (Ej: J-12345678-9)", prefix_icon=ft.Icons.APARTMENT, bgcolor="white", capitalization=ft.TextCapitalization.CHARACTERS, visible=False)
        modo_manual = {"activo": False}
        def alternar_rif(ev):
            modo_manual["activo"] = not modo_manual["activo"]
            dd_condo.visible = not modo_manual["activo"]
            txt_rif_manual.visible = modo_manual["activo"]
            btn_alt.content = ft.Text("Elegir de la lista" if modo_manual["activo"] else "Escribir RIF manualmente")
            page.update()
        btn_alt = ft.TextButton(content=ft.Text("Escribir RIF manualmente"), on_click=alternar_rif)
        txt_codigo = ft.TextField(color="#111111", label="Codigo de Inmueble (Ej: 24-B)", prefix_icon=ft.Icons.HOME_WORK_OUTLINED, bgcolor="white", capitalization=ft.TextCapitalization.CHARACTERS)
        txt_pin = ft.TextField(color="#111111", label="Clave / PIN de Acceso", prefix_icon=ft.Icons.LOCK_OUTLINE, password=True, can_reveal_password=True, bgcolor="white")
        def entrar_click(e):
            rif_sel = (txt_rif_manual.value if modo_manual["activo"] else dd_condo.value or "").strip()
            cod = (txt_codigo.value or "").strip()
            if not rif_sel or not cod:
                mostrar_snack("Selecciona tu condominio e ingresa el codigo", COLOR_ROJO)
                return
            try:
                info = obtener_datos_inmueble(rif_sel, cod)
            except Exception as ex:
                mostrar_snack(f"Error de red: {ex}", COLOR_ROJO)
                return
            if info.get("suspendido"):
                mostrar_snack("Servicio suspendido o licencia inactiva para este condominio.", COLOR_ROJO)
                return
            if not info.get("existe"):
                mostrar_snack(f"No se encontro el inmueble '{cod}' en la nube", COLOR_ROJO)
                return
            if (txt_pin.value or "").strip() != info.get("pin"):
                mostrar_snack("PIN incorrecto. Verifica tu clave de acceso.", COLOR_ROJO)
                return
            estado_sesion["datos"] = info
            vista_principal()
        contenedor_login = ft.Container(expand=True, padding=25, alignment=ft.Alignment.CENTER, content=ft.Column(horizontal_alignment=ft.CrossAxisAlignment.CENTER, alignment=ft.MainAxisAlignment.CENTER, spacing=18, controls=[ft.Container(width=80, height=80, bgcolor=COLOR_PRIMARIO, border_radius=40, alignment=ft.Alignment.CENTER, content=ft.Icon(ft.Icons.APARTMENT, color="white", size=42)), ft.Text("Portal de Propietarios", size=22, weight=ft.FontWeight.BOLD, color=COLOR_PRIMARIO), ft.Text("Conectado en vivo con la Administracion", size=13, color="#666666"), ft.Divider(height=6, color="transparent"), dd_condo, txt_rif_manual, btn_alt, txt_codigo, txt_pin, ft.Button(content=ft.Text("INGRESAR", size=15, weight=ft.FontWeight.BOLD), width=350, height=48, bgcolor=COLOR_PRIMARIO, color="white", style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12)), on_click=entrar_click)]))
        page.add(contenedor_login)
    def vista_principal():
        page.clean()
        cuerpo_contenido = ft.Container(expand=True, padding=16)
        def recargar_datos():
            cod = estado_sesion["datos"]["codigo"]
            estado_sesion["datos"] = obtener_datos_inmueble(estado_sesion["datos"]["rif"], cod)
        def abrir_reportar_pago(e):
            datos = estado_sesion["datos"]
            dd_cuenta = ft.Dropdown(label="A que cuenta pagaste?", value="Banco Condominio (Bs.)", options=[ft.dropdown.Option("Banco Condominio (Bs.)"), ft.dropdown.Option("Caja Chica (Bs.)"), ft.dropdown.Option("Caja / Cuenta Divisas ($)")])
            tf_monto = ft.TextField(label="Monto Pagado", prefix_icon=ft.Icons.ATTACH_MONEY, keyboard_type=ft.KeyboardType.NUMBER)
            tf_ref = ft.TextField(label="Nro. de Referencia", prefix_icon=ft.Icons.RECEIPT_LONG)
            tf_fecha = ft.TextField(label="Fecha del Pago", value=datetime.now().strftime("%d/%m/%Y"), prefix_icon=ft.Icons.CALENDAR_TODAY)
            estado_envio = {"ocupado": False}
            def enviar_pago(ev):
                if estado_envio["ocupado"]:
                    return
                estado_envio["ocupado"] = True
                ev.control.disabled = True
                page.update()
                monto_txt = (tf_monto.value or "").strip().replace(",", ".")
                ref_txt = (tf_ref.value or "").strip()
                if not monto_txt or not ref_txt:
                    estado_envio["ocupado"] = False
                    ev.control.disabled = False
                    page.update()
                    mostrar_snack("Completa el monto y la referencia", COLOR_ROJO)
                    return
                try:
                    monto_val = float(monto_txt)
                except ValueError:
                    estado_envio["ocupado"] = False
                    ev.control.disabled = False
                    page.update()
                    mostrar_snack("Monto invalido", COLOR_ROJO)
                    return
                if any(str(x.get("ref", "")).strip() == ref_txt for x in datos.get("pagos", [])):
                    estado_envio["ocupado"] = False
                    ev.control.disabled = False
                    page.update()
                    mostrar_snack("Esa referencia ya fue reportada anteriormente", COLOR_ROJO)
                    return
                page.pop_dialog()
                page.update()
                registrar_pago_en_revision(datos["rif"], datos["codigo"], dd_cuenta.value, monto_val, ref_txt, tf_fecha.value)
                recargar_datos()
                page.update()
                mostrar_snack("Pago enviado a la nube en revision!", COLOR_VERDE)
                nav_bar.selected_index = 1
                render_recibos()
            dlg_pago = ft.AlertDialog(modal=True, bgcolor="white", title=ft.Text("Reportar Pago", weight=ft.FontWeight.BOLD, color=COLOR_PRIMARIO), content=ft.Column(tight=True, spacing=12, controls=[ft.Text(f"Inmueble: {datos['codigo']}", size=13, weight=ft.FontWeight.BOLD), dd_cuenta, tf_monto, tf_ref, tf_fecha]), actions=[ft.TextButton("Cancelar", on_click=lambda _: page.pop_dialog()), ft.Button("Enviar Reporte", bgcolor=COLOR_ACENTO, color="white", on_click=enviar_pago)])
            page.show_dialog(dlg_pago)
        def abrir_cambiar_pin(e):
            datos = estado_sesion["datos"]
            tf_act = ft.TextField(label="PIN Actual", password=True, can_reveal_password=True)
            tf_nvo = ft.TextField(label="Nuevo PIN (4 a 6 digitos)", password=True, can_reveal_password=True)
            def guardar_pin(ev):
                if (tf_act.value or "").strip() != datos.get("pin"):
                    mostrar_snack("El PIN actual no coincide", COLOR_ROJO)
                    return
                np = (tf_nvo.value or "").strip()
                if len(np) < 4:
                    mostrar_snack("El nuevo PIN debe tener al menos 4 caracteres", COLOR_ROJO)
                    return
                cod_q = urllib.parse.quote(datos["codigo"])
                supa_request(f"inmuebles_nube?rif=eq.{urllib.parse.quote(datos['rif'])}&codigo=eq.{cod_q}", "PATCH", {"pin": np})
                datos["pin"] = np
                page.pop_dialog()
                mostrar_snack("Tu PIN personal fue actualizado con exito!", COLOR_VERDE)
            dlg_pin = ft.AlertDialog(modal=True, bgcolor="white", title=ft.Text("Cambiar mi PIN", weight=ft.FontWeight.BOLD, color=COLOR_PRIMARIO), content=ft.Column(tight=True, spacing=12, controls=[tf_act, tf_nvo]), actions=[ft.TextButton("Cancelar", on_click=lambda _: page.pop_dialog()), ft.Button("Guardar PIN", bgcolor=COLOR_PRIMARIO, color="white", on_click=guardar_pin)])
            page.show_dialog(dlg_pin)
        async def copiar_datos_banco(e):
            datos = estado_sesion["datos"]
            try:
                bco_cod = "".join(ch for ch in str(datos.get("banco_pm", "0102")) if ch.isdigit())[:4] or datos.get("banco_pm", "")
                rif_limpio = str(datos.get("rif", "")).replace("-", "").strip().upper()
                tel_limpio = "".join(ch for ch in str(datos.get("tel_pm", "")) if ch.isdigit())
                texto_pm = f"{bco_cod}\n{rif_limpio}\n{tel_limpio}"
                await ft.Clipboard().set(texto_pm)
                mostrar_snack("Datos copiados al portapapeles!", COLOR_PRIMARIO)
            except Exception:
                mostrar_snack(f"RIF: {datos['rif']} | {datos['tel_pm']}", COLOR_PRIMARIO)
        def render_inicio():
            datos = estado_sesion["datos"]
            solvente = datos["deuda_usd"] <= 0.01
            color_estado = COLOR_VERDE if solvente else COLOR_ROJO
            texto_estado = "SOLVENTE" if solvente else "SALDO PENDIENTE"
            tarjeta_saldo = ft.Container(bgcolor="white", border_radius=16, padding=20, shadow=ft.BoxShadow(blur_radius=10, color="#15000000", offset=ft.Offset(0, 4)), content=ft.Column(spacing=10, controls=[ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text("Estado de Cuenta", size=14, color="#666666"), ft.Container(bgcolor=color_estado, padding=ft.Padding.symmetric(horizontal=10, vertical=4), border_radius=20, content=ft.Text(texto_estado, color="white", size=11, weight=ft.FontWeight.BOLD))]), ft.Text(f"$ {datos['deuda_usd']:,.2f}", size=34, weight=ft.FontWeight.BOLD, color=color_estado), ft.Text(f"Equivalente: Bs. {datos['deuda_bs']:,.2f}", size=16, weight=ft.FontWeight.W_600, color="#333333"), ft.Divider(height=8), ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text(f"Tasa BCV: Bs. {datos['tasa']:,.2f}", size=12, color="#666666"), ft.Text(f"Inmueble: {datos['codigo']}", size=12, weight=ft.FontWeight.BOLD, color=COLOR_PRIMARIO)])]))
            btn_reportar = ft.Button(content=ft.Row(alignment=ft.MainAxisAlignment.CENTER, controls=[ft.Icon(ft.Icons.ADD_CARD, color="white"), ft.Text("REPORTAR UN PAGO", size=15, weight=ft.FontWeight.BOLD, color="white")]), width=400, height=52, bgcolor=COLOR_ACENTO, style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=14)), on_click=abrir_reportar_pago)
            controles_inicio = [ft.Text(f"Hola, {datos['propietario']}", size=18, weight=ft.FontWeight.BOLD, color="#222222"), tarjeta_saldo, btn_reportar]
            if solvente:
                os.makedirs("assets", exist_ok=True)
                safe_rif = "".join(ch for ch in str(datos.get("rif", "0")) if ch.isalnum()) or "0"
                fname_sol = f"Solvencia_{safe_rif}_{datos.get('codigo', 'INM')}.pdf"
                with open(os.path.join("assets", fname_sol), "wb") as fs:
                    fs.write(generar_pdf_solvencia(datos))
                btn_solvencia = ft.Button(
                    content=ft.Row(alignment=ft.MainAxisAlignment.CENTER, controls=[ft.Icon(ft.Icons.VERIFIED, color="white"), ft.Text("CONSTANCIA DE SOLVENCIA (PDF)", size=14, weight=ft.FontWeight.BOLD, color="white")]),
                    width=400,
                    height=48,
                    bgcolor=COLOR_PRIMARIO,
                    style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=14)),
                    url=f"/{fname_sol}"
                )
                controles_inicio.append(btn_solvencia)
            tarjeta_datos_pago = ft.Container(bgcolor="#E8EAF6", border_radius=12, padding=14, content=ft.Column(spacing=6, controls=[ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text("Datos para Pago Movil:", size=13, weight=ft.FontWeight.BOLD, color=COLOR_PRIMARIO), ft.IconButton(icon=ft.Icons.COPY, icon_size=18, icon_color=COLOR_PRIMARIO, tooltip="Copiar", on_click=copiar_datos_banco)]), ft.Text(f"RIF: {datos['rif']}", size=12, color="#333333"), ft.Text(f"Banco: {datos['banco_pm']}", size=12, color="#333333"), ft.Text(f"Telefono: {datos['tel_pm']}", size=12, color="#333333")]))
            controles_inicio.append(tarjeta_datos_pago)
            cuerpo_contenido.content = ft.Column(scroll=ft.ScrollMode.AUTO, spacing=16, controls=controles_inicio)
            page.update()
        def ver_comprobante(pago):
            datos = estado_sesion["datos"]
            os.makedirs("assets", exist_ok=True)
            safe_ref = "".join(c for c in str(pago.get("ref", "0")) if c.isalnum()) or "0"
            fname = f"Recibo_{datos.get('codigo', 'INM')}_{safe_ref}.pdf"
            fpath = os.path.join("assets", fname)
            pdf_bytes = generar_pdf_bytes(
                datos.get("condominio", "CONDOMINIO"),
                datos.get("rif", ""),
                datos.get("codigo", ""),
                datos.get("propietario", ""),
                pago.get("recibo", "-"),
                pago.get("fecha", "-"),
                pago.get("ref", "S/R"),
                pago.get("monto", ""),
                pago.get("estado", "Aprobado")
            )
            with open(fpath, "wb") as fp:
                fp.write(pdf_bytes)
            url_pdf = f"/{fname}"
            dlg_rec = ft.AlertDialog(
                modal=True,
                bgcolor="white",
                title=ft.Text("Comprobante Oficial", weight=ft.FontWeight.BOLD, color=COLOR_PRIMARIO),
                content=ft.Column(
                    tight=True,
                    spacing=8,
                    controls=[
                        ft.Text(datos.get("condominio", ""), weight=ft.FontWeight.BOLD, size=14, color="#111111"),
                        ft.Text(f"RIF: {datos.get('rif', '')}", size=12, color="#444444"),
                        ft.Divider(),
                        ft.Text(f"Inmueble: {datos.get('codigo')} - {datos.get('propietario')}", size=13, color="#222222"),
                        ft.Text(f"Recibo Nro: {pago.get('recibo')} | Fecha: {pago.get('fecha')}", size=13, color="#222222"),
                        ft.Text(f"Referencia: {pago.get('ref')}", size=13, color="#222222"),
                        ft.Text(f"Monto: {pago.get('monto')}", size=16, weight=ft.FontWeight.BOLD, color=COLOR_VERDE)
                    ]
                ),
                actions=[
                    ft.TextButton("Cerrar", on_click=lambda _: page.pop_dialog()),
                    ft.Button("Descargar PDF", icon=ft.Icons.PICTURE_AS_PDF, bgcolor=COLOR_PRIMARIO, color="white", url=url_pdf)
                ]
            )
            page.show_dialog(dlg_rec)
        def render_recibos():
            datos = estado_sesion["datos"]
            items = [ft.Text("Historial de Mis Pagos", size=18, weight=ft.FontWeight.BOLD, color=COLOR_PRIMARIO)]
            if not datos["pagos"]:
                items.append(ft.Text("No hay pagos registrados aun.", color="#666666"))
            else:
                for p in datos["pagos"]:
                    es_aprobado = p["estado"] == "Aprobado"
                    color_st = COLOR_VERDE if es_aprobado else COLOR_NARANJA
                    titulo_rec = f"Recibo #{p['recibo']} - {p['fecha']}" if es_aprobado else f"Reporte - {p['fecha']}"
                    items.append(ft.Container(bgcolor="white", padding=14, border_radius=12, shadow=ft.BoxShadow(blur_radius=4, color="#10000000"), on_click=(lambda _, pg=p: ver_comprobante(pg)) if es_aprobado else None, content=ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Column(spacing=2, controls=[ft.Text(titulo_rec, weight=ft.FontWeight.BOLD, size=13, color="#222222"), ft.Text(f"Ref: {p['ref']}", size=12, color="#666666")]), ft.Column(horizontal_alignment=ft.CrossAxisAlignment.END, spacing=4, controls=[ft.Text(p["monto"], weight=ft.FontWeight.BOLD, size=14, color=color_st), ft.Container(bgcolor=color_st, padding=ft.Padding.symmetric(horizontal=8, vertical=2), border_radius=10, content=ft.Text(p["estado"], size=10, color="white", weight=ft.FontWeight.BOLD))])])))
            cuerpo_contenido.content = ft.Column(scroll=ft.ScrollMode.AUTO, spacing=10, controls=items)
            page.update()
        def render_gastos():
            datos = estado_sesion["datos"]
            items = [ft.Text("Gastos del Condominio", size=18, weight=ft.FontWeight.BOLD, color=COLOR_PRIMARIO), ft.Text("Transparencia de egresos recientes", size=12, color="#666666")]
            if not datos["gastos"]:
                items.append(ft.Text("No hay gastos cargados este mes.", color="#666666"))
            else:
                for g in datos["gastos"]:
                    items.append(ft.Container(bgcolor="white", padding=14, border_radius=12, shadow=ft.BoxShadow(blur_radius=4, color="#10000000"), content=ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Column(expand=True, spacing=2, controls=[ft.Text(g["cat"], weight=ft.FontWeight.BOLD, size=13, color=COLOR_PRIMARIO), ft.Text(g["desc"], size=12, color="#444444"), ft.Text(g["fecha"], size=11, color="#888888")]), ft.Text(g["monto"], weight=ft.FontWeight.BOLD, size=13, color=COLOR_ROJO)])))
            cuerpo_contenido.content = ft.Column(scroll=ft.ScrollMode.AUTO, spacing=10, controls=items)
            page.update()
        def render_avisos():
            datos = estado_sesion["datos"]
            items = [ft.Text("Avisos de la Administracion", size=18, weight=ft.FontWeight.BOLD, color=COLOR_PRIMARIO), ft.Text("Comunicados oficiales de la Junta", size=12, color="#666666")]
            if not datos["avisos"]:
                items.append(ft.Text("No hay comunicados recientes.", color="#666666"))
            else:
                for av in datos["avisos"]:
                    es_urg = av["urgente"] == 1
                    borde_color = COLOR_ROJO if es_urg else COLOR_PRIMARIO
                    etiqueta = "IMPORTANTE" if es_urg else "COMUNICADO"
                    items.append(ft.Container(bgcolor="white", padding=14, border_radius=12, border=ft.Border.only(left=ft.BorderSide(4, borde_color)), shadow=ft.BoxShadow(blur_radius=4, color="#10000000"), content=ft.Column(spacing=6, controls=[ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Container(bgcolor=borde_color, padding=ft.Padding.symmetric(horizontal=8, vertical=2), border_radius=8, content=ft.Text(etiqueta, size=10, color="white", weight=ft.FontWeight.BOLD)), ft.Text(av["fecha"], size=11, color="#888888")]), ft.Text(av["titulo"], weight=ft.FontWeight.BOLD, size=14, color="#222222"), ft.Text(av["mensaje"], size=12, color="#444444")])))
            cuerpo_contenido.content = ft.Column(scroll=ft.ScrollMode.AUTO, spacing=10, controls=items)
            page.update()
        def cambiar_tab(e):
            idx = e.control.selected_index
            if idx == 0: render_inicio()
            elif idx == 1: render_recibos()
            elif idx == 2: render_gastos()
            elif idx == 3: render_avisos()
        datos_ini = estado_sesion["datos"]
        page.appbar = ft.AppBar(title=ft.Text(datos_ini.get("condominio", "Mi Condominio"), size=16, weight=ft.FontWeight.BOLD, color="white"), bgcolor=COLOR_PRIMARIO, actions=[ft.IconButton(ft.Icons.REFRESH, icon_color="white", tooltip="Actualizar", on_click=lambda _: (recargar_datos(), render_inicio(), mostrar_snack("Datos actualizados!"))), ft.IconButton(ft.Icons.LOCK_RESET, icon_color="white", tooltip="Cambiar mi PIN", on_click=abrir_cambiar_pin), ft.IconButton(ft.Icons.LOGOUT, icon_color="white", tooltip="Salir", on_click=lambda _: vista_login())])
        nav_bar = ft.NavigationBar(bgcolor="white", selected_index=0, on_change=cambiar_tab, destinations=[ft.NavigationBarDestination(icon=ft.Icons.ACCOUNT_BALANCE_WALLET_OUTLINED, selected_icon=ft.Icons.ACCOUNT_BALANCE_WALLET, label="Mi Saldo"), ft.NavigationBarDestination(icon=ft.Icons.RECEIPT_LONG_OUTLINED, selected_icon=ft.Icons.RECEIPT_LONG, label="Mis Pagos"), ft.NavigationBarDestination(icon=ft.Icons.PIE_CHART_OUTLINE, selected_icon=ft.Icons.PIE_CHART, label="Gastos"), ft.NavigationBarDestination(icon=ft.Icons.CAMPAIGN_OUTLINED, selected_icon=ft.Icons.CAMPAIGN, label="Avisos")])
        page.navigation_bar = nav_bar
        page.add(cuerpo_contenido)
        render_inicio()
    vista_login()

import os
from fpdf import FPDF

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
    pdf.cell(0, 5, "Constancia validada electronicamente a traves del Sistema de Gestion y Portal de Propietarios.", ln=True)

    raw_out = pdf.output()
    return bytes(raw_out) if isinstance(raw_out, (bytes, bytearray)) else raw_out.encode("latin-1")

def generar_pdf_bytes(condominio, rif, codigo, propietario, recibo, fecha, ref, monto, estado):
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
    pdf.set_font("Helvetica", "I", 9)
    pdf.set_text_color(120, 120, 120)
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
    pdf.cell(0, 5, f"Administracion / Contacto: {'Administracion del Condominio'}   |   Descargado el: {emision}", ln=True)
    pdf.set_x(14)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(95, 95, 95)
    pdf.cell(0, 5, "Comprobante validado electronicamente a traves del Portal de Propietarios.", ln=True)
    raw_out = pdf.output()
    return bytes(raw_out) if isinstance(raw_out, (bytes, bytearray)) else raw_out.encode("latin-1")

if __name__ == "__main__":
    os.makedirs("assets", exist_ok=True)
    ft.run(main, view=ft.AppView.WEB_BROWSER, port=int(os.environ.get("PORT", 8550)), host="0.0.0.0", assets_dir="assets")
