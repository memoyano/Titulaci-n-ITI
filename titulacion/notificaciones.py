"""
Correos informativos de SIGET-ITI.

Cada cambio de estado del expediente envía un correo al
estudiante (y, cuando el diagrama lo indica, a la Unidad
de Titulación). Es un requisito obligatorio: la modalidad
es en línea y el correo es el respaldo del estudiante.

Reglas:
- El correo sale solo si la transacción se confirma
  (transaction.on_commit): si el cambio se revierte,
  no se informa nada.
- Un fallo de envío nunca detiene el proceso; queda
  registrado en CorreoEnviado con el motivo.
"""

import logging

from django.conf import settings
from django.contrib.auth.models import User
from django.core.mail import EmailMultiAlternatives
from django.db import transaction
from django.template.loader import render_to_string
from django.utils import timezone

from titulacion.models import (
    AsignacionTutor,
    CorreoEnviado,
    HistorialExpediente,
)


logger = logging.getLogger(__name__)


# Asunto y mensaje de cada estado, en el orden del diagrama.
# Los textos admiten {convocatoria}, {modalidad}, {tema} y {tutor}.
MENSAJES = {
    "REGISTRADO": (
        "Registro en la convocatoria {convocatoria}",
        "Usted se ha registrado en la convocatoria de titulación "
        "{convocatoria} y ha seleccionado la opción {modalidad}.",
    ),
    "PLAN_APROBADO": (
        "Plan aprobado",
        "El Coordinador de carrera aprobó su plan con el tema "
        "«{tema}». El siguiente paso es la verificación de "
        "requisitos de aptitud por la Unidad de Titulación.",
    ),
    "PLAN_NEGADO": (
        "Plan negado",
        "El Coordinador de carrera registró su plan como negado. "
        "Su proceso de titulación termina en la convocatoria "
        "{convocatoria}.",
    ),
    "APTO": (
        "Resultado de la verificación de aptitud: apto",
        "La Unidad de Titulación verificó sus requisitos de "
        "titulación y usted está apto para continuar con la "
        "etapa de desarrollo.",
    ),
    "NO_APTO": (
        "Resultado de la verificación de aptitud: no apto",
        "La Unidad de Titulación verificó sus requisitos de "
        "titulación y usted no cumple con todos ellos, por lo "
        "que no puede continuar en esta convocatoria.",
    ),
    "EN_DESARROLLO": (
        "Docente tutor asignado",
        "La Unidad de Titulación le asignó como docente tutor "
        "a {tutor} para el desarrollo de su proyecto integrador "
        "de grado.",
    ),
    "APROBADO_TUTOR": (
        "Proyecto aprobado por el tutor",
        "Su docente tutor calificó y aprobó su proyecto. La Unidad "
        "de Titulación asignará a los docentes lectores.",
    ),
    "EN_LECTURA": (
        "Docentes lectores asignados",
        "La Unidad de Titulación asignó a los docentes lectores "
        "(especialista y metodológico) que revisarán su proyecto.",
    ),
    "APROBADO_LECTORES": (
        "Proyecto aprobado por los lectores",
        "Ambos docentes lectores aprobaron su proyecto. La Unidad "
        "de Titulación fijará la fecha de su defensa.",
    ),
    "CAMBIO_OPCION": (
        "Debe cambiar de opción de titulación",
        "El proyecto no se entregó dentro del plazo ni de las "
        "prórrogas permitidas. Debe cambiar de opción de "
        "titulación.",
    ),
    "SEGUNDA_OPORTUNIDAD": (
        "Componente teórico: segunda oportunidad",
        "No alcanzó la nota mínima de 7 en el componente teórico. "
        "Tiene una segunda oportunidad para rendirlo.",
    ),
    "TEORICO_APROBADO": (
        "Componente teórico aprobado",
        "Aprobó el componente teórico del examen complexivo. La "
        "Unidad de Titulación fijará la fecha de la defensa del "
        "componente práctico.",
    ),
    "DEFENSA_PROGRAMADA": (
        "Fecha de defensa programada",
        "La Unidad de Titulación programó la defensa de su "
        "trabajo de titulación.",
    ),
    "GRADUADO": (
        "Proceso de titulación finalizado",
        "¡Felicitaciones! Culminó su proceso de titulación con el "
        "tema «{tema}».",
    ),
    "REPROBADO": (
        "Resultado de su proceso de titulación",
        "No alcanzó la nota mínima de 7 requerida, por lo que su "
        "proceso de titulación termina por esta vía.",
    ),
}

# Estados que además alertan a la Unidad de Titulación.
ALERTAR_TITULACION = {"APROBADO_TUTOR"}


def notificar_cambio(cambio):
    """Programa el correo del cambio para cuando la
    transacción se confirme."""

    transaction.on_commit(lambda: enviar_correo_cambio(cambio.pk))


def construir_correo(cambio, destinatarios):
    """Arma el correo (texto + HTML) de un cambio de estado."""

    expediente = cambio.expediente

    asunto, cuerpo = MENSAJES[cambio.estado_nuevo]
    datos = datos_mensaje(expediente)

    contexto = {
        "estudiante": expediente.estudiante,
        "expediente": expediente,
        "cambio": cambio,
        "mensaje": cuerpo.format(**datos),
    }

    correo = EmailMultiAlternatives(
        subject=f"SIGET-ITI | {asunto.format(**datos)}",
        body=render_to_string("correos/cambio_estado.txt", contexto),
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=destinatarios,
    )

    correo.attach_alternative(
        render_to_string("correos/cambio_estado.html", contexto),
        "text/html",
    )

    return correo


def enviar_correo_cambio(cambio_id):

    cambio = HistorialExpediente.objects.select_related(
        "expediente__estudiante",
        "expediente__convocatoria",
    ).get(pk=cambio_id)

    destinatarios = obtener_destinatarios(cambio)
    correo = construir_correo(cambio, destinatarios)

    registro = CorreoEnviado(
        expediente=cambio.expediente,
        cambio=cambio,
        destinatarios=", ".join(destinatarios),
        asunto=correo.subject,
        fecha=timezone.now(),
    )

    if not destinatarios:
        registro.error = "El estudiante no tiene correo registrado."
        registro.save()
        return registro

    try:
        correo.send()

    except Exception as error:
        # El proceso de titulación continúa aunque falle el correo;
        # el fallo queda registrado para reenviarlo.
        logger.exception("No se pudo enviar el correo %s", correo.subject)
        registro.error = str(error)[:1000]

    else:
        registro.enviado = True

    registro.save()

    return registro


def obtener_destinatarios(cambio):

    expediente = cambio.expediente

    destinatarios = [
        correo
        for correo in [
            expediente.estudiante.correo,
        ]
        if correo
    ]

    if cambio.estado_nuevo in ALERTAR_TITULACION:
        destinatarios += list(
            User.objects.filter(
                groups__name="TITULACION",
                is_active=True,
            )
            .exclude(email="")
            .values_list("email", flat=True)
        )

    # Sin duplicados y en el mismo orden.
    return list(dict.fromkeys(destinatarios))


def datos_mensaje(expediente):

    asignacion = (
        AsignacionTutor.objects
        .select_related("tutor_asignado")
        .filter(expediente=expediente)
        .first()
    )

    tutor = asignacion.tutor_asignado if asignacion else None

    return {
        "convocatoria": expediente.convocatoria.nombre,
        "modalidad": expediente.get_modalidad_display(),
        "tema": expediente.tema or "por definir",
        "tutor": (
            (tutor.get_full_name().strip() or tutor.username)
            if tutor
            else "el docente designado"
        ),
    }
