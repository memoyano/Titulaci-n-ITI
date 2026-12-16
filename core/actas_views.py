"""
Actas imprimibles del expediente: acta de selección de la
opción de titulación (etapa 2) y acta de grado (etapa 8).

Se muestran como páginas A4; el navegador las imprime o
las guarda como PDF.
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.forms import ActaFirmadaForm
from core.permisos import (
    puede_subir_acta_grado,
    puede_subir_acta_seleccion,
    puede_ver_expediente,
)
from titulacion import services
from titulacion.models import ActaFirmada, ActaGrado, Expediente


def _expediente_visible(request, expediente_id):

    expediente = get_object_or_404(
        Expediente.objects.select_related(
            "estudiante",
            "convocatoria",
            "asesor",
        ),
        pk=expediente_id,
    )

    if not puede_ver_expediente(request.user, expediente):
        raise PermissionDenied(
            "No tienes permisos para consultar este expediente."
        )

    return expediente


@login_required
def acta_seleccion(request, expediente_id):

    expediente = _expediente_visible(request, expediente_id)

    # La fecha de la selección es la del primer registro del historial.
    seleccion = expediente.historial.filter(
        estado_nuevo="OPCION_SELECCIONADA"
    ).first()

    return render(request, "actas/acta_seleccion.html", {
        "titulo": "Acta de selección de la opción de titulación",
        "expediente": expediente,
        "estudiante": expediente.estudiante,
        "fecha_seleccion": (
            seleccion.fecha if seleccion else expediente.fecha_registro
        ),
    })


@login_required
def acta_grado(request, expediente_id):

    expediente = _expediente_visible(request, expediente_id)

    acta = (
        ActaGrado.objects.select_related("registrada_por")
        .filter(expediente=expediente)
        .first()
    )

    if acta is None:
        raise Http404("El acta de grado todavía no se ha registrado.")

    asignacion = getattr(expediente, "asignacion_tutor", None)

    return render(request, "actas/acta_grado.html", {
        "titulo": "Acta de grado",
        "expediente": expediente,
        "estudiante": expediente.estudiante,
        "acta": acta,
        "tutor": asignacion.tutor_asignado if asignacion else None,
        # En el orden en que se registró: el primero es el presidente.
        "tribunal": [
            fila.user
            for fila in Expediente.tribunal.through.objects
            .filter(expediente=expediente)
            .select_related("user")
            .order_by("id")
        ],
    })


# ==========================================
# ACTAS FIRMADAS (PDF)
# ==========================================

# Tipo de acta en la URL -> tipo en la base de datos.
TIPOS_ACTA = {
    "seleccion": ActaFirmada.SELECCION,
    "grado": ActaFirmada.GRADO,
}


@login_required
@require_POST
def subir_acta_firmada(request, expediente_id, tipo):

    if tipo not in TIPOS_ACTA:
        raise Http404("Tipo de acta no válido.")

    expediente = _expediente_visible(request, expediente_id)

    permitido = (
        puede_subir_acta_seleccion(request.user, expediente)
        if tipo == "seleccion"
        else puede_subir_acta_grado(request.user)
    )

    if not permitido:
        raise PermissionDenied(
            "No tienes permisos para subir esta acta."
        )

    formulario = ActaFirmadaForm(request.POST, request.FILES)

    if not formulario.is_valid():
        messages.error(request, "Selecciona el PDF del acta firmada.")

    else:

        try:
            services.subir_acta_firmada(
                expediente,
                TIPOS_ACTA[tipo],
                formulario.cleaned_data["archivo"],
                request.user,
            )

        except ValidationError as error:
            messages.error(request, " ".join(error.messages))

        else:
            messages.success(request, "Acta firmada subida correctamente.")

    return redirect("detalle_expediente", expediente_id=expediente.id)


@login_required
def ver_acta_firmada(request, acta_id):
    """Entrega el PDF solo a quien puede ver el expediente."""

    acta = get_object_or_404(
        ActaFirmada.objects.select_related("expediente__estudiante"),
        pk=acta_id,
    )

    if not puede_ver_expediente(request.user, acta.expediente):
        raise PermissionDenied(
            "No tienes permisos para consultar este expediente."
        )

    try:
        contenido = acta.archivo.open("rb")
    except FileNotFoundError:
        raise Http404("No se encontró el archivo del acta.")

    nombre = (
        f"acta_{acta.tipo.lower()}_firmada_expediente_"
        f"{acta.expediente_id}_{acta.fecha:%Y%m%d}.pdf"
    )

    return FileResponse(
        contenido,
        content_type="application/pdf",
        filename=nombre,
    )
