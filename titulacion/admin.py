
from django.contrib import admin

from .models import (
    Estudiante,
    Convocatoria,
    Expediente,
    AsignacionTutor,
    CorreoEnviado,
    HistorialExpediente,
    VerificacionAptitud,
)


@admin.register(Estudiante)
class EstudianteAdmin(admin.ModelAdmin):

    list_display = (
        "cedula",
        "nombres",
        "apellidos",
        "carrera",
        "nivel",
        "correo",
    )

    search_fields = (
        "cedula",
        "nombres",
        "apellidos",
    )


@admin.register(Convocatoria)
class ConvocatoriaAdmin(admin.ModelAdmin):

    list_display = (
        "nombre",
        "fecha_inicio",
        "fecha_fin",
        "activa",
    )

    list_filter = ("activa",)


@admin.register(Expediente)
class ExpedienteAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "estudiante",
        "convocatoria",
        "modalidad",
        "estado",
        "fecha_registro",
    )

    list_filter = (
        "modalidad",
        "estado",
        "convocatoria",
    )

    search_fields = (
        "estudiante__nombres",
        "estudiante__apellidos",
        "estudiante__cedula",
    )


@admin.register(AsignacionTutor)
class AsignacionTutorAdmin(admin.ModelAdmin):

    list_display = (
        "expediente",
        "tutor_propuesto",
        "tutor_asignado",
        "estado",
        "fecha_propuesta",
        "fecha_asignacion",
        "asignado_por",
    )

    list_filter = (
        "estado",
        "fecha_asignacion",
    )

    search_fields = (
        "expediente__estudiante__nombres",
        "expediente__estudiante__apellidos",
        "tutor_propuesto__username",
        "tutor_asignado__username",
    )

    readonly_fields = (
        "fecha_propuesta",
        "fecha_asignacion",
        "asignado_por",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(HistorialExpediente)
class HistorialExpedienteAdmin(admin.ModelAdmin):

    list_display = (
        "expediente",
        "estado_anterior",
        "estado_nuevo",
        "fecha",
        "usuario",
    )

    list_filter = (
        "estado_nuevo",
        "fecha",
    )

    # La trazabilidad no se edita ni se borra.
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(CorreoEnviado)
class CorreoEnviadoAdmin(admin.ModelAdmin):

    list_display = (
        "asunto",
        "destinatarios",
        "fecha",
        "enviado",
    )

    list_filter = (
        "enviado",
        "fecha",
    )

    search_fields = (
        "destinatarios",
        "asunto",
    )

    # Respaldo de lo que se informó al estudiante.
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(VerificacionAptitud)
class VerificacionAptitudAdmin(admin.ModelAdmin):

    list_display = (
        "expediente",
        "malla_cumplida",
        "practicas_cumplidas",
        "vinculacion_cumplida",
        "idioma_a2",
        "sin_deudas",
        "verificado_por",
        "fecha",
    )

    # Constancia de la etapa 2: no se edita ni se borra.
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
