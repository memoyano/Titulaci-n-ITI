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
    ActaGrado,
    AsignacionTutor,
    CorreoEnviado,
    Estudiante,
    HistorialExpediente,
)


logger = logging.getLogger(__name__)


# Asunto y mensaje de cada estado, en el orden del diagrama.
# Los textos admiten las claves que arma datos_mensaje().
MENSAJES = {
    "OPCION_SELECCIONADA": (
        "Selección de opción de titulación",
        "Usted se registró en la convocatoria de titulación "
        "{convocatoria} y seleccionó la opción {modalidad}. Puede "
        "imprimir el acta de selección de la opción de titulación "
        "desde el sistema.",
    ),
    "PLAN_APROBADO": (
        "Plan aprobado",
        "El Coordinador de carrera aprobó su plan con el tema "
        "«{tema}». El siguiente paso es la declaración de "
        "idoneidad por la Unidad de Titulación.",
    ),
    "PLAN_NEGADO": (
        "Plan negado",
        "El Coordinador de carrera registró su plan como negado. "
        "Su proceso de titulación termina en la convocatoria "
        "{convocatoria}.",
    ),
    "IDONEO": (
        "Declaración de idoneidad: idóneo",
        "La Unidad de Titulación verificó sus requisitos de "
        "titulación y usted es idóneo para continuar con la "
        "opción {modalidad}.",
    ),
    "NO_IDONEO": (
        "Declaración de idoneidad: no idóneo",
        "La Unidad de Titulación verificó sus requisitos de "
        "titulación y usted no cumple con todos ellos, por lo "
        "que no puede continuar en esta convocatoria.",
    ),
    "EN_DESARROLLO": (
        "Docente tutor asignado",
        "La Unidad de Titulación le asignó como docente tutor "
        "a {tutor} para el desarrollo de su proyecto integrador "
        "de grado. La fecha límite de entrega es el {fecha_limite}.",
    ),
    "PRORROGA_1": (
        "Primera prórroga registrada",
        "El proyecto no se entregó en la fecha establecida. La "
        "Unidad de Titulación registró la primera prórroga; la "
        "nueva fecha límite de entrega es el {fecha_limite}.",
    ),
    "PRORROGA_2": (
        "Segunda prórroga registrada",
        "La Unidad de Titulación registró la segunda y última "
        "prórroga; la nueva fecha límite de entrega es el "
        "{fecha_limite}.",
    ),
    "SEGUNDA_OPORTUNIDAD": (
        "Componente teórico: segunda oportunidad",
        "No alcanzó la nota mínima de 7 en el componente teórico "
        "(nota: {nota_teorico}). Tiene una segunda oportunidad "
        "para rendirlo.",
    ),
    "TEORICO_APROBADO": (
        "Componente teórico aprobado",
        "Aprobó el componente teórico del examen complexivo con "
        "{nota_teorico}. La Unidad de Titulación le asignará un "
        "asesor para el componente práctico.",
    ),
    "ASESOR_ASIGNADO": (
        "Asesor del componente práctico asignado",
        "La Unidad de Titulación le asignó como asesor del "
        "componente práctico a {asesor}. La fecha del componente "
        "práctico es el {fecha_limite}.",
    ),
    "APROBADO_TUTOR": (
        "Proyecto aprobado por el tutor",
        "Su docente tutor confirmó la entrega dentro de la fecha "
        "establecida y aprobó su proyecto con {nota_tutor}. La "
        "Unidad de Titulación asignará a los docentes lectores.",
    ),
    "EN_LECTURA": (
        "Docentes lectores asignados",
        "La Unidad de Titulación asignó a los docentes lectores "
        "(especialista y metodológico) que revisarán su proyecto.",
    ),
    "APROBADO_LECTORES": (
        "Proyecto aprobado por los lectores",
        "Ambos docentes lectores aprobaron su proyecto. La Unidad "
        "de Titulación registrará el tribunal y la fecha de su "
        "defensa.",
    ),
    "DEFENSA_PROGRAMADA": (
        "Tribunal y fecha de defensa",
        "La Unidad de Titulación registró el tribunal de su "
        "defensa ({tribunal}). La defensa será el {fecha_defensa}.",
    ),
    "GRADUADO": (
        "Proceso de titulación finalizado",
        "¡Felicitaciones! Culminó su proceso de titulación con el "
        "tema «{tema}». Su nota de grado es {nota_grado}.",
    ),
    "REPROBADO": (
        "Resultado de su proceso de titulación",
        "Su proceso de titulación termina por esta vía. Revise "
        "la observación registrada por la Unidad de Titulación.",
    ),
}

# Estados que además alertan a la Unidad de Titulación.
ALERTAR_TITULACION = {"APROBADO_TUTOR"}


def notificar_cambio(cambio):
    """Programa el correo del cambio para cuando la
    transacción se confirme."""

    transaction.on_commit(lambda: enviar_correo_cambio(cambio.pk))


def notificar_credenciales(estudiante, url_ingreso=""):
    """Envía al estudiante recién registrado su usuario, cuando
    la transacción del registro se confirme."""

    transaction.on_commit(
        lambda: enviar_credenciales(estudiante.pk, url_ingreso)
    )


def enviar_credenciales(estudiante_id, url_ingreso=""):

    estudiante = Estudiante.objects.get(pk=estudiante_id)

    return _enviar_acceso(
        asunto="SIGET-ITI | Registro en el proceso de titulación",
        destinatario=estudiante.correo,
        contexto={
            "nombre": f"{estudiante.nombres} {estudiante.apellidos}",
            "usuario": estudiante.cedula,
            "clave": "Su número de identificación",
            "introduccion": (
                "Su registro en el proceso de titulación se realizó con "
                "éxito. Con estos datos puede ingresar al sistema para "
                "seleccionar su opción de titulación:"
            ),
            "url_ingreso": url_ingreso,
        },
    )


def notificar_credenciales_docente(perfil, url_ingreso=""):
    """Envía al docente recién registrado su usuario, cuando
    la transacción del registro se confirme."""

    transaction.on_commit(
        lambda: enviar_credenciales_docente(perfil.pk, url_ingreso)
    )


def enviar_credenciales_docente(perfil_id, url_ingreso=""):

    from titulacion.models import PerfilDocente

    usuario = PerfilDocente.objects.select_related("usuario").get(
        pk=perfil_id
    ).usuario

    return _enviar_acceso(
        asunto="SIGET-ITI | Su cuenta de docente",
        destinatario=usuario.email,
        contexto={
            "nombre": usuario.get_full_name().strip() or usuario.username,
            "usuario": usuario.username,
            "clave": "Su nombre de usuario",
            "introduccion": (
                "La Unidad de Titulación lo registró como docente en el "
                "sistema. Con estos datos puede ingresar para ver los "
                "expedientes que le asignen y registrar sus calificaciones:"
            ),
            "url_ingreso": url_ingreso,
        },
    )


def _enviar_acceso(asunto, destinatario, contexto):
    """Correo con el usuario y la indicación de la contraseña
    temporal (nunca la escribe)."""

    correo = EmailMultiAlternatives(
        subject=asunto,
        body=render_to_string("correos/credenciales.txt", contexto),
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[destinatario],
    )

    correo.attach_alternative(
        render_to_string("correos/credenciales.html", contexto),
        "text/html",
    )

    try:
        correo.send()

    except Exception:
        # La cuenta queda creada aunque falle el correo: la
        # contraseña temporal se puede indicar personalmente.
        logger.exception(
            "No se pudo enviar el correo de acceso a %s", destinatario
        )
        return False

    return True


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
    acta = ActaGrado.objects.filter(expediente=expediente).first()

    return {
        "convocatoria": expediente.convocatoria.nombre,
        "modalidad": expediente.get_modalidad_display(),
        "tema": expediente.tema or "por definir",
        "tutor": _nombre(tutor, "el docente designado"),
        "asesor": _nombre(expediente.asesor, "el docente designado"),
        "fecha_limite": _fecha(expediente.fecha_limite),
        "fecha_defensa": _fecha(expediente.fecha_defensa),
        "tribunal": ", ".join(
            _nombre(miembro, "") for miembro in expediente.tribunal.all()
        ) or "por definir",
        "nota_teorico": _nota(expediente.nota_teorico),
        "nota_tutor": _nota(expediente.nota_tutor),
        "nota_grado": _nota(acta.nota_grado if acta else None),
    }


def _nombre(usuario, si_no_hay):

    if not usuario:
        return si_no_hay

    return usuario.get_full_name().strip() or usuario.username


def _fecha(fecha):
    return f"{fecha:%d/%m/%Y}" if fecha else "por definir"


def _nota(nota):
    return str(nota) if nota is not None else "-"
