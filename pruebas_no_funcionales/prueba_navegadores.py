"""Pruebas de compatibilidad de SIGET-ITI en varios navegadores y tamaños de pantalla.

Recorre los flujos principales en los tres motores de navegador que usa el
mercado (Chromium = Chrome/Edge, Gecko = Firefox, WebKit = Safari) y en tres
tamaños de pantalla (escritorio, tableta y celular). Para cada combinación
verifica que las páginas cargan, que no hay errores de JavaScript, que no
aparece desplazamiento horizontal y que el cierre de sesión por inactividad
funciona. Guarda capturas como evidencia.

Uso:
    set SIGET_CLAVE_DEMO=<clave de las cuentas demo>
    python prueba_navegadores.py http://127.0.0.1:8000

Solo lee datos: no crea ni modifica expedientes.
"""
import json
import os
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
CLAVE = os.environ["SIGET_CLAVE_DEMO"]
AVISO = "El tiempo de sesión ha expirado, por favor vuelva a iniciar sesión."
SALIDA = Path(__file__).parent / "resultados_navegadores"
SALIDA.mkdir(exist_ok=True)

MOTORES = {
    "chromium": "Chromium (motor de Chrome / Edge)",
    "chrome": "Google Chrome instalado",
    "msedge": "Microsoft Edge instalado",
    "firefox": "Firefox",
    "webkit": "WebKit (motor de Safari)",
}
if len(sys.argv) > 2:
    MOTORES = {m: MOTORES[m] for m in sys.argv[2].split(",")}
PANTALLAS = {
    "escritorio": {"viewport": {"width": 1366, "height": 768}},
    "tableta": {"viewport": {"width": 768, "height": 1024}, "has_touch": True},
    "celular": {"viewport": {"width": 390, "height": 844}, "has_touch": True, "is_mobile": True},
}

resultados = []


def registrar(motor, pantalla, caso, ok, detalle=""):
    resultados.append({"motor": motor, "pantalla": pantalla, "caso": caso, "ok": ok, "detalle": detalle})
    print(f"  [{'OK' if ok else 'FALLA'}] {caso} {detalle}")


def sin_desborde(pagina):
    return pagina.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")


def iniciar_sesion(pagina, usuario):
    pagina.goto(f"{BASE}/login/")
    pagina.fill("input[name=username]", usuario)
    pagina.fill("input[name=password]", CLAVE)
    pagina.click("button[type=submit]")
    pagina.wait_for_load_state("networkidle")


def cerrar_sesion(contexto):
    contexto.clear_cookies()


def probar(navegador, motor, pantalla, opciones):
    if motor == "firefox":
        opciones = {k: v for k, v in opciones.items() if k != "is_mobile"}
    contexto = navegador.new_context(locale="es-EC", **opciones)
    pagina = contexto.new_page()
    errores_js = []
    pagina.on("pageerror", lambda e: errores_js.append(str(e)))
    prefijo = f"{motor}_{pantalla}"

    def caso(nombre, funcion):
        try:
            ok, detalle = funcion()
        except Exception as error:  # noqa: BLE001 - se registra cualquier falla
            ok, detalle = False, f"{type(error).__name__}: {str(error).splitlines()[0]}"
        registrar(motor, pantalla, nombre, ok, detalle)

    # 1. Pantalla de inicio de sesión
    def login_carga():
        r = pagina.goto(f"{BASE}/login/")
        pagina.screenshot(path=SALIDA / f"{prefijo}_01_login.png", full_page=True)
        return r.status == 200 and pagina.is_visible("input[name=username]") and sin_desborde(pagina), ""
    caso("Login: la pantalla carga y se adapta", login_carga)

    # 2. Credenciales incorrectas
    def login_incorrecto():
        pagina.fill("input[name=username]", "secretaria")
        pagina.fill("input[name=password]", "clave-incorrecta")
        pagina.click("button[type=submit]")
        pagina.wait_for_load_state("networkidle")
        return "/login/" in pagina.url and pagina.locator(".alert").count() > 0, ""
    caso("Login: rechaza clave incorrecta con mensaje", login_incorrecto)

    # 3. Personal administrativo
    def secretaria():
        iniciar_sesion(pagina, "secretaria")
        pagina.screenshot(path=SALIDA / f"{prefijo}_02_panel_secretaria.png", full_page=True)
        visibles = pagina.locator(".sidebar a").count()
        return pagina.url.rstrip("/") == BASE and visibles >= 3 and sin_desborde(pagina), f"{visibles} opciones de menú"
    caso("Secretaría: inicia sesión y ve el menú", secretaria)

    def paginas_admin():
        malas = []
        for ruta in ["/expedientes/", "/expedientes/1/", "/convocatorias/", "/estudiantes/", "/reportes/seguimiento/"]:
            r = pagina.goto(BASE + ruta)
            if r.status != 200:
                malas.append(f"{ruta}={r.status}")
            elif not sin_desborde(pagina):
                malas.append(f"{ruta}=desborde horizontal")
        pagina.goto(BASE + "/expedientes/1/")
        pagina.screenshot(path=SALIDA / f"{prefijo}_03_detalle_expediente.png", full_page=True)
        return not malas, ", ".join(malas)
    caso("Secretaría: expedientes, convocatorias, estudiantes y reporte", paginas_admin)

    def tablas_con_scroll():
        # En pantallas pequeñas las tablas anchas deben desplazarse dentro de su contenedor.
        pagina.goto(BASE + "/reportes/seguimiento/")
        pagina.screenshot(path=SALIDA / f"{prefijo}_04_reporte.png", full_page=True)
        return sin_desborde(pagina), ""
    caso("Reporte de seguimiento sin desborde de página", tablas_con_scroll)

    def acta():
        # Los datos de demostración no tienen actas de grado registradas;
        # el acta de grado se verifica en las pruebas automatizadas de Django.
        r = pagina.goto(f"{BASE}/expedientes/1/acta-seleccion/")
        pagina.screenshot(path=SALIDA / f"{prefijo}_05_acta_seleccion.png", full_page=True)
        return r.status == 200 and pagina.locator("text=Acta").count() > 0, ""
    caso("Acta de selección imprimible se muestra", acta)
    cerrar_sesion(contexto)

    # 4. Docente
    def docente():
        iniciar_sesion(pagina, "tutor")
        r = pagina.goto(BASE + "/tutores/mis-tutorias/")
        pagina.screenshot(path=SALIDA / f"{prefijo}_06_mis_tutorias.png", full_page=True)
        return r.status == 200 and sin_desborde(pagina), ""
    caso("Docente: ve sus tutorías", docente)
    cerrar_sesion(contexto)

    # 5. Estudiante: ve lo suyo y no lo ajeno
    def estudiante():
        iniciar_sesion(pagina, "alumno01")
        propio = pagina.goto(BASE + "/expedientes/1/").status
        pagina.screenshot(path=SALIDA / f"{prefijo}_07_expediente_estudiante.png", full_page=True)
        ajeno = pagina.goto(BASE + "/expedientes/2/").status
        return propio == 200 and ajeno == 403, f"propio={propio}, ajeno={ajeno}"
    caso("Estudiante: ve su expediente y no el de otro (403)", estudiante)
    cerrar_sesion(contexto)

    # 6. Validación de formulario de registro (no se envía nada válido)
    def registro_invalido():
        pagina.goto(BASE + "/registro/")
        pagina.screenshot(path=SALIDA / f"{prefijo}_08_registro.png", full_page=True)
        # El navegador debe bloquear el envío por campos obligatorios vacíos.
        pagina.click("button[type=submit]")
        pagina.wait_for_timeout(300)
        invalidos = pagina.evaluate("document.querySelectorAll('form :invalid').length")
        return "/registro/" in pagina.url and invalidos > 0 and sin_desborde(pagina), f"{invalidos} campos marcados"
    caso("Registro: bloquea envío con campos vacíos", registro_invalido)

    pagina.close()
    contexto.close()

    # 7. Cierre de sesión por inactividad (reloj simulado: 11 minutos)
    contexto = navegador.new_context(locale="es-EC", **opciones)
    pagina = contexto.new_page()
    pagina.on("pageerror", lambda e: errores_js.append(str(e)))

    def inactividad():
        pagina.clock.install()
        iniciar_sesion(pagina, "secretaria")
        pagina.goto(BASE + "/expedientes/")
        avisos = []
        pagina.on("dialog", lambda d: (avisos.append(d.message), d.accept()))
        pagina.clock.fast_forward("11:00")
        pagina.mouse.click(5, 5)
        pagina.wait_for_url("**/login/?expirada=1", timeout=10000)
        pagina.screenshot(path=SALIDA / f"{prefijo}_09_sesion_expirada.png", full_page=True)
        r = pagina.goto(BASE + "/expedientes/")
        protegido = "/login/" in pagina.url
        return bool(avisos) and avisos[0] == AVISO and protegido, f"aviso={avisos[:1]}"
    caso("Inactividad: tras 11 min un clic muestra el aviso y vuelve al login", inactividad)

    def activo():
        pagina.goto(BASE + "/login/")
        contexto.clear_cookies()
        iniciar_sesion(pagina, "secretaria")
        pagina.goto(BASE + "/expedientes/")
        avisos = []
        pagina.on("dialog", lambda d: (avisos.append(d.message), d.accept()))
        pagina.clock.fast_forward("05:00")
        pagina.mouse.click(5, 5)
        pagina.wait_for_timeout(1000)
        return not avisos and "/expedientes/" in pagina.url, ""
    caso("Inactividad: a los 5 min no hay aviso y sigue la sesión", activo)

    registrar(motor, pantalla, "Sin errores de JavaScript", not errores_js, "; ".join(errores_js[:3]))
    contexto.close()


def main():
    inicio = time.time()
    with sync_playwright() as p:
        for motor, nombre in MOTORES.items():
            if motor in ("chrome", "msedge"):
                navegador = p.chromium.launch(channel=motor)
            else:
                navegador = getattr(p, motor).launch()
            version = navegador.version
            for pantalla, opciones in PANTALLAS.items():
                print(f"\n== {nombre} {version} | {pantalla} ==")
                probar(navegador, motor, pantalla, opciones)
            for r in resultados:
                if r["motor"] == motor:
                    r["version"] = version
            navegador.close()
    total = len(resultados)
    fallas = [r for r in resultados if not r["ok"]]
    print(f"\nTotal: {total} verificaciones, {total - len(fallas)} correctas, {len(fallas)} fallas, {time.time() - inicio:.0f} s")
    (SALIDA / f"resultados_{'_'.join(MOTORES)}.json").write_text(json.dumps(resultados, ensure_ascii=False, indent=2), encoding="utf-8")
    sys.exit(1 if fallas else 0)


if __name__ == "__main__":
    main()
