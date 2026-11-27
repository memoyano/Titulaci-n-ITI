"""
Actas imprimibles del expediente: acta de selección de la
opción de titulación (etapa 2) y acta de grado (etapa 8).

Se muestran como páginas A4; el navegador las imprime o
las guarda como PDF.
"""

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.shortcuts import get_object_or_404, render

from core.permisos import puede_ver_expediente
from titulacion.models import ActaGrado, Expediente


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
