"""
Roles y permisos de SIGET-ITI.

Único lugar donde se define qué rol puede hacer qué.
Las vistas y plantillas consultan estas funciones
en lugar de comparar nombres de grupos directamente.
"""


# ==========================================
# ROLES (nombres de los grupos de Django)
# ==========================================

ADMINISTRADOR = "ADMINISTRADOR"
ESTUDIANTE = "ESTUDIANTE"
COORDINADOR = "COORDINADOR"
TITULACION = "TITULACION"
TUTOR = "TUTOR"
LECTOR = "LECTOR"
SECRETARIA = "SECRETARIA"

SIN_ROL = "SIN ROL"

# Si un usuario pertenece a varios grupos,
# se muestra el de mayor prioridad.
PRIORIDAD_ROLES = [
    TITULACION,
    COORDINADOR,
    SECRETARIA,
    TUTOR,
    LECTOR,
    ESTUDIANTE,
]


# ==========================================
# ROLES POR ACCIÓN
# ==========================================

ROLES_CONSULTA_ESTUDIANTES = [
    TITULACION,
    COORDINADOR,
    SECRETARIA,
]

ROLES_CONSULTA_CONVOCATORIAS = [
    TITULACION,
    COORDINADOR,
    SECRETARIA,
]

ROLES_GESTION_CONVOCATORIAS = [
    TITULACION,
]

ROLES_CONSULTA_EXPEDIENTES = [
    TITULACION,
    COORDINADOR,
    SECRETARIA,
]

# Etapa 1: el Coordinador registra el tema y el resultado del plan.
ROLES_RESULTADO_PLAN = [
    COORDINADOR,
]

# Etapa 2: la Unidad de Titulación verifica la aptitud.
ROLES_VERIFICACION_APTITUD = [
    TITULACION,
]

ROLES_GESTION_TUTORES = [
    TITULACION,
]

ROLES_GESTION_DOCENTES = [
    TITULACION,
]


# ==========================================
# CONSULTAS BÁSICAS
# ==========================================

def obtener_rol(usuario):

    if usuario.is_superuser:
        return ADMINISTRADOR

    grupos = set(
        usuario.groups.values_list("name", flat=True)
    )

    for rol in PRIORIDAD_ROLES:
        if rol in grupos:
            return rol

    return SIN_ROL


def tiene_rol(usuario, roles):

    if usuario.is_superuser:
        return True

    return usuario.groups.filter(
        name__in=roles
    ).exists()


def es_estudiante(usuario):

    return (
        not usuario.is_superuser
        and usuario.groups.filter(name=ESTUDIANTE).exists()
    )


def es_tutor(usuario):

    return usuario.groups.filter(name=TUTOR).exists()


# ==========================================
# PERMISOS POR ACCIÓN
# ==========================================

def puede_consultar_estudiantes(usuario):
    return tiene_rol(usuario, ROLES_CONSULTA_ESTUDIANTES)


def puede_consultar_convocatorias(usuario):
    return tiene_rol(usuario, ROLES_CONSULTA_CONVOCATORIAS)


def puede_gestionar_convocatorias(usuario):
    return tiene_rol(usuario, ROLES_GESTION_CONVOCATORIAS)


def puede_consultar_expedientes(usuario):
    return tiene_rol(usuario, ROLES_CONSULTA_EXPEDIENTES)


def puede_registrar_resultado_plan(usuario):
    return tiene_rol(usuario, ROLES_RESULTADO_PLAN)


def puede_verificar_aptitud(usuario):
    return tiene_rol(usuario, ROLES_VERIFICACION_APTITUD)


def puede_asignar_tutor(usuario):
    return tiene_rol(usuario, ROLES_GESTION_TUTORES)


def puede_gestionar_docentes(usuario):
    return tiene_rol(usuario, ROLES_GESTION_DOCENTES)
