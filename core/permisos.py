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

# Etapa 3: el Coordinador registra el tema del Complexivo
# (lo asigna el instituto) y corrige temas. El plan no se niega.
ROLES_REGISTRO_TEMA = [
    COORDINADOR,
]

# Etapa 4: la Unidad de Titulación declara la idoneidad.
ROLES_VERIFICACION_APTITUD = [
    TITULACION,
]

# Etapas 5 a 7: nota del teórico, asesor, prórrogas,
# lectores y tribunal los registra la Unidad de Titulación.
ROLES_GESTION_ETAPAS = [
    TITULACION,
]

# Etapa 8: la Secretaría de carrera registra el acta de grado.
ROLES_ACTA_GRADO = [
    SECRETARIA,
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


def puede_registrar_tema(usuario):
    return tiene_rol(usuario, ROLES_REGISTRO_TEMA)


def puede_verificar_aptitud(usuario):
    return tiene_rol(usuario, ROLES_VERIFICACION_APTITUD)


def puede_asignar_tutor(usuario):
    return tiene_rol(usuario, ROLES_GESTION_TUTORES)


def puede_gestionar_docentes(usuario):
    return tiene_rol(usuario, ROLES_GESTION_DOCENTES)


def puede_gestionar_etapas(usuario):
    return tiene_rol(usuario, ROLES_GESTION_ETAPAS)


def puede_registrar_acta(usuario):
    return tiene_rol(usuario, ROLES_ACTA_GRADO)


# ==========================================
# PERMISOS SOBRE UN EXPEDIENTE CONCRETO
# Los docentes solo actúan sobre los expedientes
# que les asignaron, no por pertenecer a un grupo.
# ==========================================

def es_tutor_de(usuario, expediente):

    asignacion = getattr(expediente, "asignacion_tutor", None)

    return (
        asignacion is not None
        and asignacion.estado == "ASIGNADO"
        and asignacion.tutor_asignado_id == usuario.id
    )


def es_lector_de(usuario, expediente):

    return usuario.id in (
        expediente.lector_especialista_id,
        expediente.lector_metodologico_id,
    )


def participa_en(usuario, expediente):

    return (
        es_tutor_de(usuario, expediente)
        or es_lector_de(usuario, expediente)
        or expediente.asesor_id == usuario.id
        or expediente.tribunal.filter(pk=usuario.pk).exists()
    )


def es_estudiante_de(usuario, expediente):

    return (
        es_estudiante(usuario)
        and expediente.estudiante.usuario_id == usuario.id
    )


def puede_subir_acta_seleccion(usuario, expediente):
    """El acta de selección firmada la sube el propio estudiante."""

    return es_estudiante_de(usuario, expediente)


def puede_subir_acta_grado(usuario):
    """El acta de grado firmada la sube la Secretaría de carrera."""

    return tiene_rol(usuario, ROLES_ACTA_GRADO)


def puede_ver_expediente(usuario, expediente):
    """El estudiante ve solo los suyos; el personal ve todos;
    los docentes, los que tienen asignados."""

    if es_estudiante(usuario):
        return expediente.estudiante.usuario_id == usuario.id

    return (
        puede_consultar_expedientes(usuario)
        or participa_en(usuario, expediente)
    )
