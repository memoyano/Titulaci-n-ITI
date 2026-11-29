/*
 * Cierre de sesión por inactividad.
 *
 * El servidor cierra la sesión tras SESION_INACTIVIDAD_SEGUNDOS sin
 * peticiones. Este script lleva la misma cuenta en el navegador:
 * - Mientras el usuario trabaja en la página (clic, tecla, desplazamiento)
 *   renueva la sesión como máximo una vez por minuto.
 * - Si el tiempo ya venció, el siguiente clic o tecla muestra el aviso
 *   y lleva al inicio de sesión.
 * Las pestañas abiertas comparten la última actividad (localStorage).
 */
(function () {
    "use strict";

    var datos = document.getElementById("sesion-inactividad");
    var segundos = datos && parseInt(datos.getAttribute("data-sesion-segundos"), 10);

    if (!segundos) {
        return;
    }

    var URL_MANTENER = datos.getAttribute("data-sesion-mantener");
    var URL_EXPIRADA = datos.getAttribute("data-sesion-expirada");
    var AVISO = "El tiempo de sesión ha expirado, por favor vuelva a iniciar sesión.";

    // Unos segundos de margen para no confiar en una sesión que el
    // servidor ya está por cerrar.
    var LIMITE_MS = segundos * 1000 - 5000;
    var RENOVAR_CADA_MS = 60 * 1000;
    var CLAVE = "siget-ultima-renovacion";

    var ultimaRenovacion = 0;
    var expirada = false;

    function leerCompartida() {
        try {
            var valor = parseInt(window.localStorage.getItem(CLAVE), 10);
            return isNaN(valor) ? 0 : valor;
        } catch (error) {
            return 0;
        }
    }

    function registrarRenovacion(momento) {
        ultimaRenovacion = Math.max(ultimaRenovacion, momento);
        try {
            if (momento > leerCompartida()) {
                window.localStorage.setItem(CLAVE, String(momento));
            }
        } catch (error) {
            // Sin almacenamiento: se usa solo la cuenta de esta pestaña.
        }
    }

    function ultimaActividad() {
        return Math.max(ultimaRenovacion, leerCompartida());
    }

    function bloquear(evento) {
        if (evento) {
            evento.preventDefault();
            evento.stopPropagation();
        }
    }

    function expirar(evento) {
        bloquear(evento);

        if (expirada) {
            return;
        }

        expirada = true;
        window.alert(AVISO);
        window.location.href = URL_EXPIRADA;
    }

    function renovar() {
        registrarRenovacion(Date.now());

        fetch(URL_MANTENER, { credentials: "same-origin", cache: "no-store" })
            .then(function (respuesta) {
                // Redirigido o rechazado: el servidor ya cerró la sesión.
                if (respuesta.redirected || !respuesta.ok) {
                    expirar(null);
                }
            })
            .catch(function () {
                // Sin conexión: se vuelve a intentar con la próxima actividad.
            });
    }

    // Clic o tecla: si venció, aviso; si no, cuenta como uso.
    function alInteractuar(evento) {
        if (expirada) {
            bloquear(evento);
            return;
        }

        var inactivo = Date.now() - ultimaActividad();

        if (inactivo >= LIMITE_MS) {
            expirar(evento);
        } else if (inactivo >= RENOVAR_CADA_MS) {
            renovar();
        }
    }

    // Desplazarse por la página también es uso, pero no muestra el aviso.
    function alDesplazarse() {
        var inactivo = Date.now() - ultimaActividad();

        if (!expirada && inactivo < LIMITE_MS && inactivo >= RENOVAR_CADA_MS) {
            renovar();
        }
    }

    // Cargar la página fue una petición: la sesión acaba de renovarse.
    registrarRenovacion(Date.now());

    document.addEventListener("click", alInteractuar, true);
    document.addEventListener("keydown", alInteractuar, true);
    document.addEventListener("submit", alInteractuar, true);
    window.addEventListener("scroll", alDesplazarse, { passive: true });
})();
