"""
Cuentas de usuario: registro del estudiante (etapa 1)
y cambio de la contraseña temporal.
"""

from django.contrib import messages
from django.contrib.auth import logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.core.exceptions import ValidationError
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET

from core.forms import RegistroEstudianteForm
from core.middleware import url_sesion_expirada
from titulacion import services


@login_required
@require_GET
def mantener_sesion(request):
    """El navegador la llama cuando el usuario está trabajando en la
    página sin cambiar de pantalla; la petición renueva la sesión."""

    return HttpResponse(status=204)


def sesion_expirada(request):
    """Cierra la sesión vencida y muestra el aviso en el inicio."""

    logout(request)

    return redirect(url_sesion_expirada())


def registro_estudiante(request):

    if request.user.is_authenticated:
        return redirect("dashboard")

    hay_convocatoria = services.hay_convocatoria_vigente()

    if request.method == "POST" and hay_convocatoria:

        formulario = RegistroEstudianteForm(request.POST)

        if formulario.is_valid():

            try:
                estudiante = services.registrar_estudiante(
                    formulario.cleaned_data,
                    request.build_absolute_uri(reverse("login")),
                )

            except ValidationError as error:
                formulario.add_error(None, error)

            else:
                messages.success(
                    request,
                    "Registro realizado. Te enviamos tu usuario al correo "
                    f"{estudiante.correo}. Tu usuario y tu contraseña "
                    "temporal son tu número de identificación.",
                )

                return redirect("login")

    else:
        formulario = RegistroEstudianteForm()

    return render(request, "registro_estudiante.html", {
        "formulario": formulario,
        "hay_convocatoria": hay_convocatoria,
    })


@login_required
def cambiar_clave(request):

    perfil_temporal = services.perfil_con_clave_temporal(request.user)
    obligatorio = perfil_temporal is not None

    if request.method == "POST":

        formulario = PasswordChangeForm(request.user, request.POST)

        if formulario.is_valid():

            usuario = formulario.save()

            # Mantiene la sesión abierta con la nueva contraseña.
            update_session_auth_hash(request, usuario)

            if perfil_temporal:
                services.cambiar_clave_temporal(perfil_temporal)

            messages.success(request, "Tu contraseña se actualizó.")

            return redirect("dashboard")

    else:
        formulario = PasswordChangeForm(request.user)

    for campo in formulario.fields.values():
        campo.widget.attrs["class"] = "form-control"

    return render(request, "cambiar_clave.html", {
        "titulo": "Cambiar contraseña",
        "formulario": formulario,
        "obligatorio": obligatorio,
        "es_docente": hasattr(perfil_temporal, "disponible"),
    })
