from django.conf import settings

from core import permisos


def permisos_usuario(request):
    """
    Expone a todas las plantillas el rol del usuario
    y los permisos que controlan el menú lateral.
    """

    usuario = request.user

    if not usuario.is_authenticated:
        return {}

    return {
        # Lo usa static/js/sesion.js para el cierre por inactividad.
        "sesion_segundos": settings.SESION_INACTIVIDAD_SEGUNDOS,
        "rol": permisos.obtener_rol(usuario),
        "permisos": {
            "es_estudiante": permisos.es_estudiante(usuario),
            "es_tutor": permisos.es_tutor(usuario),
            "consultar_estudiantes": (
                permisos.puede_consultar_estudiantes(usuario)
            ),
            "consultar_convocatorias": (
                permisos.puede_consultar_convocatorias(usuario)
            ),
            "consultar_expedientes": (
                permisos.puede_consultar_expedientes(usuario)
            ),
            "registrar_plan": (
                permisos.puede_registrar_resultado_plan(usuario)
            ),
            "verificar_aptitud": (
                permisos.puede_verificar_aptitud(usuario)
            ),
            "asignar_tutor": permisos.puede_asignar_tutor(usuario),
            "gestionar_docentes": (
                permisos.puede_gestionar_docentes(usuario)
            ),
            "gestionar_etapas": permisos.puede_gestionar_etapas(usuario),
            "registrar_acta": permisos.puede_registrar_acta(usuario),
        },
    }
