from django.conf import settings
from django.shortcuts import redirect
from django.urls import reverse

from titulacion.services import perfil_con_clave_temporal


def url_sesion_expirada():
    return f"{reverse('login')}?expirada=1"


class SesionExpiradaMiddleware:
    """Si el navegador trae la cookie de una sesión que ya venció por
    inactividad, lleva al inicio de sesión con el aviso de expiración
    (en lugar de un inicio de sesión sin explicación)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):

        publicas = (
            reverse("login"),
            reverse("registro_estudiante"),
            reverse("sesion_expirada"),
        )

        if (
            not request.user.is_authenticated
            and request.COOKIES.get(settings.SESSION_COOKIE_NAME)
            and request.path not in publicas
            and not request.path.startswith(("/static/", "/admin/"))
        ):
            # El SessionMiddleware borra la cookie vencida al responder.
            return redirect(url_sesion_expirada())

        return self.get_response(request)


class CambioClaveObligatorioMiddleware:
    """Mientras el estudiante o el docente tenga la contraseña temporal,
    solo puede ir a la pantalla de cambio de contraseña
    (o cerrar sesión)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):

        usuario = request.user

        if usuario.is_authenticated:

            permitidas = (
                reverse("cambiar_clave"),
                reverse("logout"),
                reverse("mantener_sesion"),
                reverse("sesion_expirada"),
            )

            if (
                perfil_con_clave_temporal(usuario) is not None
                and request.path not in permitidas
                and not request.path.startswith("/static/")
            ):
                return redirect("cambiar_clave")

        return self.get_response(request)
