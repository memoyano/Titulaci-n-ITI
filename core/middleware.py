from django.shortcuts import redirect
from django.urls import reverse


class CambioClaveObligatorioMiddleware:
    """Mientras el estudiante tenga la contraseña temporal,
    solo puede ir a la pantalla de cambio de contraseña
    (o cerrar sesión)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):

        usuario = request.user

        if usuario.is_authenticated:

            estudiante = getattr(usuario, "perfil_estudiante", None)
            permitidas = (reverse("cambiar_clave"), reverse("logout"))

            if (
                estudiante is not None
                and estudiante.debe_cambiar_clave
                and request.path not in permitidas
                and not request.path.startswith("/static/")
            ):
                return redirect("cambiar_clave")

        return self.get_response(request)
