
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path

from core.views import (
    dashboard,
    lista_estudiantes,
    lista_convocatorias,
    crear_convocatoria,
    editar_convocatoria,
    cambiar_estado_convocatoria,
    inscritos_convocatoria,
    lista_expedientes,
    inscribir_estudiante,
    detalle_expediente,
    registrar_tema,
    verificar_aptitud,
)

from core.tutores_views import (
    proponer_tutor,
    bandeja_tutores,
    asignar_tutor,
    mis_tutorias,
)

from core.actas_views import (
    acta_grado,
    acta_seleccion,
    subir_acta_firmada,
    ver_acta_firmada,
)
from core.reportes_views import reporte_seguimiento
from core.cuentas_views import (
    cambiar_clave,
    mantener_sesion,
    registro_estudiante,
    sesion_expirada,
)
from core.etapas_views import registrar_etapa

from core.docentes_views import (
    lista_docentes,
    crear_docente,
    editar_docente,
)


urlpatterns = [

    # ADMINISTRACIÓN

    path("admin/", admin.site.urls),

    # AUTENTICACIÓN

    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="login.html"
        ),
        name="login",
    ),

    path(
        "logout/",
        auth_views.LogoutView.as_view(),
        name="logout",
    ),

    # PANEL DE CONTROL

    # Etapa 1: registro del estudiante (público) y
    # cambio obligatorio de la contraseña temporal.
    path(
        "registro/",
        registro_estudiante,
        name="registro_estudiante",
    ),

    path(
        "cambiar-clave/",
        cambiar_clave,
        name="cambiar_clave",
    ),

    # Cierre de sesión por inactividad (10 minutos)
    path(
        "sesion/mantener/",
        mantener_sesion,
        name="mantener_sesion",
    ),

    path(
        "sesion/expirada/",
        sesion_expirada,
        name="sesion_expirada",
    ),

    path("", dashboard, name="dashboard"),

    # ESTUDIANTES

    path(
        "estudiantes/",
        lista_estudiantes,
        name="estudiantes",
    ),

    # CONVOCATORIAS

    path(
        "convocatorias/",
        lista_convocatorias,
        name="convocatorias",
    ),

    path(
        "convocatorias/nueva/",
        crear_convocatoria,
        name="crear_convocatoria",
    ),

    path(
        "convocatorias/<int:convocatoria_id>/editar/",
        editar_convocatoria,
        name="editar_convocatoria",
    ),

    path(
        "convocatorias/<int:convocatoria_id>/estado/",
        cambiar_estado_convocatoria,
        name="cambiar_estado_convocatoria",
    ),

    path(
        "convocatorias/<int:convocatoria_id>/inscritos/",
        inscritos_convocatoria,
        name="inscritos_convocatoria",
    ),

    # EXPEDIENTES

    path(
        "expedientes/",
        lista_expedientes,
        name="expedientes",
    ),

    path(
        "expedientes/inscripcion/",
        inscribir_estudiante,
        name="inscribir_estudiante",
    ),

    path(
        "expedientes/<int:expediente_id>/",
        detalle_expediente,
        name="detalle_expediente",
    ),

    # Etapa 3: el Coordinador registra el tema del Complexivo o corrige temas.
    path(
        "expedientes/<int:expediente_id>/tema/",
        registrar_tema,
        name="registrar_tema",
    ),

    # Etapa 4: la Unidad de Titulación declara la idoneidad.
    path(
        "expedientes/<int:expediente_id>/aptitud/",
        verificar_aptitud,
        name="verificar_aptitud",
    ),

    # Reporte de seguimiento del proceso.
    path(
        "reportes/seguimiento/",
        reporte_seguimiento,
        name="reporte_seguimiento",
    ),

    # Actas imprimibles (etapas 2 y 8).
    path(
        "expedientes/<int:expediente_id>/acta-seleccion/",
        acta_seleccion,
        name="acta_seleccion",
    ),

    path(
        "expedientes/<int:expediente_id>/acta-grado/",
        acta_grado,
        name="acta_grado",
    ),

    # Actas firmadas en PDF: el estudiante sube la de selección y la
    # Secretaría la de grado. Se descargan revisando permisos.
    path(
        "expedientes/<int:expediente_id>/actas-firmadas/<slug:tipo>/",
        subir_acta_firmada,
        name="subir_acta_firmada",
    ),

    path(
        "actas-firmadas/<int:acta_id>/",
        ver_acta_firmada,
        name="ver_acta_firmada",
    ),

    # Etapas 5 a 8: una pantalla por acción (ver core/etapas_views.py).
    path(
        "expedientes/<int:expediente_id>/etapa/<slug:slug>/",
        registrar_etapa,
        name="registrar_etapa",
    ),

    # TUTORES

    path(
        "expedientes/<int:expediente_id>/proponer-tutor/",
        proponer_tutor,
        name="proponer_tutor",
    ),

    path(
        "tutores/asignaciones/",
        bandeja_tutores,
        name="bandeja_tutores",
    ),

    path(
        "expedientes/<int:expediente_id>/asignar-tutor/",
        asignar_tutor,
        name="asignar_tutor",
    ),

    path(
        "tutores/mis-tutorias/",
        mis_tutorias,
        name="mis_tutorias",
    ),

    # GESTIÓN DE DOCENTES

    path(
        "docentes/",
        lista_docentes,
        name="docentes",
    ),

    path(
        "docentes/nuevo/",
        crear_docente,
        name="crear_docente",
    ),

    path(
        "docentes/<int:docente_id>/editar/",
        editar_docente,
        name="editar_docente",
    ),

]
