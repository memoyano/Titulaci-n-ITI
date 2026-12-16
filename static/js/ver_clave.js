/*
 * Botón con forma de ojo para mostrar u ocultar una contraseña.
 *
 * Se agrega solo a cada campo de contraseña de la página
 * (inicio de sesión y cambio de contraseña), así que los
 * formularios no necesitan ningún cambio.
 * Al enviar el formulario las contraseñas vuelven a ocultarse.
 */
(function () {
    "use strict";

    var SVG = 'xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" ' +
        'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" ' +
        'stroke-linejoin="round" aria-hidden="true" focusable="false"';
    var OJO_ABIERTO = '<svg ' + SVG + '>' +
        '<path d="M1 12s4-7 11-7 11 7 11 7-4 7-11 7S1 12 1 12z"/>' +
        '<circle cx="12" cy="12" r="3"/></svg>';
    var OJO_TACHADO = '<svg ' + SVG + '>' +
        '<path d="M1 12s4-7 11-7 11 7 11 7-4 7-11 7S1 12 1 12z"/>' +
        '<circle cx="12" cy="12" r="3"/><line x1="3" y1="3" x2="21" y2="21"/></svg>';

    function mostrar(campo, boton, visible) {
        campo.type = visible ? "text" : "password";
        boton.innerHTML = visible ? OJO_TACHADO : OJO_ABIERTO;
        boton.setAttribute("aria-label", visible ? "Ocultar contraseña" : "Mostrar contraseña");
        boton.setAttribute("title", visible ? "Ocultar contraseña" : "Mostrar contraseña");
        boton.setAttribute("aria-pressed", visible ? "true" : "false");
    }

    function agregarOjo(campo) {
        if (campo.getAttribute("data-ver-clave")) {
            return;
        }
        campo.setAttribute("data-ver-clave", "1");

        var grupo = document.createElement("div");
        grupo.className = "input-group";
        campo.parentNode.insertBefore(grupo, campo);
        grupo.appendChild(campo);

        var boton = document.createElement("button");
        boton.type = "button";
        boton.className = "btn btn-outline-secondary btn-ver-clave";
        if (campo.id) {
            boton.setAttribute("aria-controls", campo.id);
        }
        grupo.appendChild(boton);
        mostrar(campo, boton, false);

        boton.addEventListener("click", function () {
            mostrar(campo, boton, campo.type === "password");
            campo.focus();
        });

        if (campo.form) {
            campo.form.addEventListener("submit", function () {
                mostrar(campo, boton, false);
            });
        }
    }

    function iniciar() {
        var campos = document.querySelectorAll('input[type="password"]');
        for (var i = 0; i < campos.length; i++) {
            agregarOjo(campos[i]);
        }
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", iniciar);
    } else {
        iniciar();
    }
})();
