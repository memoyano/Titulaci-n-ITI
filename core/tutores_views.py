
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect, render

from core.forms import (
    PropuestaTutorForm,
    AsignacionOficialTutorForm,
)
from core.permisos import (
    es_estudiante,
    es_tutor,
    puede_asignar_tutor,
)
from titulacion import services
from titulacion.models import Expediente, AsignacionTutor


@login_required
def proponer_tutor(request, expediente_id):

    if not es_estudiante(request.user):
        raise PermissionDenied(
            "Solo los estudiantes pueden proponer tutores."
        )

    expediente = get_object_or_404(
        Expediente,
        pk=expediente_id,
        estudiante__usuario=request.user,
    )

    try:
        services.validar_expediente_para_tutor(expediente)
    except ValidationError as error:
        raise PermissionDenied(error.messages[0])

    if services.tiene_solicitud_tutor(expediente):
        messages.info(
            request,
            "Este expediente ya tiene una solicitud "
            "de tutor registrada."
        )
        return redirect(
            "detalle_expediente",
            expediente_id=expediente.id,
        )

    if request.method == "POST":
        formulario = PropuestaTutorForm(request.POST)

        if formulario.is_valid():

            try:
                services.proponer_tutor(
                    expediente,
                    formulario.cleaned_data["tutor_propuesto"],
                    formulario.cleaned_data["justificacion_propuesta"],
                )

            except ValidationError as error:
                messages.warning(request, error.messages[0])

            else:
                messages.success(
                    request,
                    "Tu solicitud fue enviada correctamente "
                    "a la Unidad de Titulación."
                )

            return redirect(
                "detalle_expediente",
                expediente_id=expediente.id,
            )

    else:
        formulario = PropuestaTutorForm()

    return render(request, "propuesta_tutor.html", {
        "titulo": "Propuesta de tutor",
        "expediente": expediente,
        "formulario": formulario,
    })


@login_required
def bandeja_tutores(request):

    if not puede_asignar_tutor(request.user):
        raise PermissionDenied(
            "No tienes permisos para gestionar tutores."
        )

    asignaciones = AsignacionTutor.objects.select_related(
        "expediente__estudiante",
        "expediente__convocatoria",
        "tutor_propuesto",
        "tutor_asignado",
    ).order_by("fecha_propuesta", "id")

    expedientes_sin_solicitud = Expediente.objects.filter(
        modalidad="PIG",
        estado="APTO",
        asignacion_tutor__isnull=True,
    ).select_related(
        "estudiante",
        "convocatoria",
    ).order_by("-fecha_registro")

    return render(request, "bandeja_tutores.html", {
        "titulo": "Asignación de tutores",
        "asignaciones": asignaciones,
        "expedientes_sin_solicitud": expedientes_sin_solicitud,
    })


@login_required
def asignar_tutor(request, expediente_id):

    if not puede_asignar_tutor(request.user):
        raise PermissionDenied(
            "Solo Titulación puede asignar tutores."
        )

    expediente = get_object_or_404(
        Expediente.objects.select_related(
            "estudiante",
            "convocatoria",
        ),
        pk=expediente_id,
    )

    asignacion = AsignacionTutor.objects.filter(
        expediente=expediente
    ).first()

    if asignacion and asignacion.estado == "ASIGNADO":
        messages.info(
            request,
            "Este expediente ya tiene un tutor oficial."
        )
        return redirect("bandeja_tutores")

    try:
        services.validar_expediente_para_tutor(expediente)
    except ValidationError as error:
        raise PermissionDenied(error.messages[0])

    tutor_propuesto = (
        asignacion.tutor_propuesto if asignacion else None
    )

    if request.method == "POST":
        formulario = AsignacionOficialTutorForm(request.POST)

        if formulario.is_valid():

            try:
                services.asignar_tutor(
                    expediente,
                    formulario.cleaned_data["tutor_asignado"],
                    request.user,
                    formulario.cleaned_data["justificacion"],
                )

            except ValidationError as error:
                messages.warning(request, error.messages[0])

            else:
                messages.success(
                    request,
                    "El tutor fue asignado oficialmente."
                )

            return redirect("bandeja_tutores")

    else:
        formulario = AsignacionOficialTutorForm(
            initial={
                "tutor_asignado": (
                    tutor_propuesto.pk
                    if tutor_propuesto else None
                )
            },
        )

    return render(request, "asignar_tutor.html", {
        "titulo": "Asignación oficial de tutor",
        "expediente": expediente,
        "asignacion": asignacion,
        "formulario": formulario,
    })


@login_required
def mis_tutorias(request):

    if not es_tutor(request.user):
        raise PermissionDenied(
            "Esta sección es exclusiva para tutores."
        )

    asignaciones = AsignacionTutor.objects.filter(
        tutor_asignado=request.user,
        estado="ASIGNADO",
    ).select_related(
        "expediente__estudiante",
        "expediente__convocatoria",
    ).order_by("-fecha_asignacion")

    return render(request, "mis_tutorias.html", {
        "titulo": "Mis tutorías",
        "asignaciones": asignaciones,
    })
