"""
Capa de lógica de negocio de SIGET-ITI.

Aquí viven las operaciones que cambian datos del proceso
de titulación. Las vistas solo validan la entrada, verifican
permisos y llaman a estos servicios.

Cada servicio:
- se ejecuta dentro de una transacción,
- vuelve a leer los registros desde la base de datos,
- lanza ValidationError cuando una regla no se cumple.
"""

from django.contrib.auth.models import Group, User
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from titulacion.models import (
    AsignacionTutor,
    Convocatoria,
    Expediente,
    HistorialExpediente,
    PerfilDocente,
    VerificacionAptitud,
)
from titulacion.notificaciones import notificar_cambio


# ==========================================
# CONVOCATORIAS
# ==========================================

def crear_convocatoria(convocatoria):

    # Toda convocatoria nueva nace cerrada
    # hasta que Titulación la habilite.
    convocatoria.activa = False
    convocatoria.save()

    return convocatoria


@transaction.atomic
def alternar_convocatoria(convocatoria):

    convocatoria = Convocatoria.objects.select_for_update().get(
        pk=convocatoria.pk
    )

    convocatoria.activa = not convocatoria.activa
    convocatoria.save(update_fields=["activa"])

    return convocatoria


def convocatorias_disponibles(estudiante):

    hoy = timezone.localdate()

    return Convocatoria.objects.filter(
        activa=True,
        fecha_inicio__lte=hoy,
        fecha_fin__gte=hoy,
    ).exclude(
        expedientes__estudiante=estudiante
    ).order_by("-fecha_inicio")


# ==========================================
# EXPEDIENTES
# ==========================================

@transaction.atomic
def inscribir_estudiante(estudiante, convocatoria, modalidad):

    # Volver a validar: la convocatoria pudo cerrarse
    # entre que se mostró el formulario y se envió.
    convocatoria = Convocatoria.objects.select_for_update().get(
        pk=convocatoria.pk
    )

    if not estudiante.puede_iniciar_titulacion:
        raise ValidationError(
            "La titulación se inicia desde tercer nivel; "
            f"estás matriculado en nivel {estudiante.nivel}."
        )

    hoy = timezone.localdate()

    if (
        not convocatoria.activa
        or convocatoria.fecha_inicio > hoy
        or convocatoria.fecha_fin < hoy
    ):
        raise ValidationError(
            "La convocatoria ya no está "
            "disponible para inscripciones."
        )

    if Expediente.objects.filter(
        estudiante=estudiante,
        convocatoria=convocatoria,
    ).exists():
        raise ValidationError(
            "Ya tienes una inscripción en esta convocatoria."
        )

    try:
        with transaction.atomic():
            expediente = Expediente.objects.create(
                estudiante=estudiante,
                convocatoria=convocatoria,
                modalidad=modalidad,
                estado="REGISTRADO",
                observaciones="",
            )

    except IntegrityError:
        raise ValidationError(
            "Ya existe una inscripción para esta convocatoria."
        )

    notificar_cambio(
        HistorialExpediente.objects.create(
            expediente=expediente,
            estado_anterior="",
            estado_nuevo="REGISTRADO",
            usuario=estudiante.usuario,
            observacion="Registro en la convocatoria.",
        )
    )

    return expediente


def cambiar_estado(expediente, nuevo_estado, usuario=None, observacion=""):
    """Único punto por donde cambia el estado de un expediente:
    valida la transición, guarda el historial y programa
    el correo informativo para el estudiante."""

    cambio = expediente.cambiar_estado(
        nuevo_estado,
        usuario=usuario,
        observacion=observacion,
    )

    notificar_cambio(cambio)

    return cambio


def _bloquear(expediente):

    # Se lee desde la base de datos para validar
    # la transición contra el estado real guardado.
    return Expediente.objects.select_for_update().get(
        pk=expediente.pk
    )


@transaction.atomic
def registrar_resultado_plan(
    expediente, tema, aprobado, usuario, observacion=""
):
    """Etapa 1: el Coordinador registra el tema y si el plan
    fue aprobado o negado."""

    expediente = _bloquear(expediente)

    if expediente.estado != "REGISTRADO":
        raise ValidationError(
            "El resultado del plan ya fue registrado."
        )

    tema = (tema or "").strip()

    if not tema:
        raise ValidationError(
            "Debes registrar el tema del trabajo de titulación."
        )

    expediente.tema = tema
    expediente.save(update_fields=["tema"])

    cambiar_estado(
        expediente,
        "PLAN_APROBADO" if aprobado else "PLAN_NEGADO",
        usuario=usuario,
        observacion=(observacion or "").strip(),
    )

    return expediente


@transaction.atomic
def verificar_aptitud(expediente, requisitos, usuario, observaciones=""):
    """Etapa 2: la Unidad de Titulación marca los requisitos.
    El estudiante es apto solo si cumple todos.

    requisitos: dict con los campos de VerificacionAptitud
    (los cinco checks y, opcionalmente, las horas)."""

    expediente = _bloquear(expediente)

    if expediente.estado != "PLAN_APROBADO":
        raise ValidationError(
            "La aptitud solo se verifica cuando el plan "
            "está aprobado y aún no se ha declarado."
        )

    observaciones = (observaciones or "").strip()

    verificacion = VerificacionAptitud(
        expediente=expediente,
        observaciones=observaciones,
        verificado_por=usuario,
        **{
            campo: requisitos.get(campo)
            for campo in CAMPOS_APTITUD
            if campo in requisitos
        },
    )

    pendientes = verificacion.requisitos_pendientes

    if pendientes and not observaciones:
        raise ValidationError(
            "Indica qué requisito no cumple el estudiante."
        )

    verificacion.save()

    expediente.observaciones = observaciones
    expediente.save(update_fields=["observaciones"])

    # El resumen viaja en el historial y en el correo.
    resumen = (
        "Requisitos pendientes: " + "; ".join(pendientes) + "."
        if pendientes
        else "Cumple todos los requisitos."
    )

    cambiar_estado(
        expediente,
        "NO_APTO" if pendientes else "APTO",
        usuario=usuario,
        observacion=f"{resumen} {observaciones}".strip(),
    )

    return expediente


CAMPOS_APTITUD = [
    "malla_cumplida",
    "practicas_cumplidas",
    "horas_practicas",
    "vinculacion_cumplida",
    "horas_vinculacion",
    "idioma_a2",
    "sin_deudas",
]


# ==========================================
# TUTORES
# ==========================================

def validar_expediente_para_tutor(expediente):

    if (
        expediente.modalidad != "PIG"
        or expediente.estado != "APTO"
    ):
        raise ValidationError(
            "La gestión de tutor requiere un expediente PIG "
            "en estado APTO."
        )


def tiene_solicitud_tutor(expediente):

    return AsignacionTutor.objects.filter(
        expediente=expediente
    ).exists()


@transaction.atomic
def proponer_tutor(expediente, tutor, justificacion):

    expediente = Expediente.objects.select_for_update().get(
        pk=expediente.pk
    )

    validar_expediente_para_tutor(expediente)

    if tiene_solicitud_tutor(expediente):
        raise ValidationError(
            "Ya existe una solicitud para este expediente."
        )

    return AsignacionTutor.objects.create(
        expediente=expediente,
        tutor_propuesto=tutor,
        justificacion_propuesta=(
            (justificacion or "").strip() if tutor else ""
        ),
        estado="PENDIENTE" if tutor else "SIN_PROPUESTA",
        fecha_propuesta=timezone.now(),
    )


@transaction.atomic
def asignar_tutor(expediente, tutor, asignado_por, observaciones):

    expediente = Expediente.objects.select_for_update().get(
        pk=expediente.pk
    )

    registro, _ = (
        AsignacionTutor.objects
        .select_for_update()
        .get_or_create(
            expediente=expediente,
            defaults={"estado": "SIN_PROPUESTA"},
        )
    )

    if registro.estado == "ASIGNADO":
        raise ValidationError(
            "Este expediente ya tiene un tutor asignado."
        )

    validar_expediente_para_tutor(expediente)

    registro.tutor_asignado = tutor
    registro.asignado_por = asignado_por
    registro.fecha_asignacion = timezone.now()
    registro.justificacion = (observaciones or "").strip()
    registro.estado = "ASIGNADO"
    registro.save()

    # Con tutor oficial, el proyecto
    # pasa a la etapa de desarrollo.
    cambiar_estado(
        expediente,
        "EN_DESARROLLO",
        usuario=asignado_por,
        observacion=(
            "Tutor asignado: "
            f"{tutor.get_full_name().strip() or tutor.username}"
        ),
    )

    return registro


# ==========================================
# DOCENTES
# ==========================================

@transaction.atomic
def registrar_docente(datos):

    usuario = User(
        username=datos["username"],
        first_name=datos["first_name"],
        last_name=datos["last_name"],
        email=datos["email"],
        is_active=True,
    )

    # No se asigna una contraseña conocida
    # ni se crea una contraseña predeterminada.
    usuario.set_unusable_password()
    usuario.save()

    grupo, _ = Group.objects.get_or_create(name="TUTOR")
    usuario.groups.add(grupo)

    return PerfilDocente.objects.create(
        usuario=usuario,
        carrera=datos["carrera"],
        especialidad=datos["especialidad"],
        titulo_academico=datos["titulo_academico"],
        disponible=datos["disponible"],
    )


@transaction.atomic
def actualizar_docente(docente, datos):

    usuario = docente.usuario

    usuario.first_name = datos["first_name"]
    usuario.last_name = datos["last_name"]
    usuario.email = datos["email"]
    usuario.save(
        update_fields=["first_name", "last_name", "email"]
    )

    docente.carrera = datos["carrera"]
    docente.especialidad = datos["especialidad"]
    docente.titulo_academico = datos["titulo_academico"]
    docente.disponible = datos["disponible"]
    docente.save(
        update_fields=[
            "carrera",
            "especialidad",
            "titulo_academico",
            "disponible",
        ]
    )

    return docente
