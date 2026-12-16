
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.forms import (
    ActaFirmadaForm,
    ConvocatoriaForm,
    InscripcionForm,
    TemaForm,
    AptitudForm,
)
from core.permisos import (
    es_estudiante,
    puede_ver_expediente,
    puede_consultar_convocatorias,
    puede_consultar_estudiantes,
    puede_consultar_expedientes,
    puede_gestionar_convocatorias,
    puede_registrar_tema,
    puede_subir_acta_grado,
    puede_subir_acta_seleccion,
    puede_verificar_aptitud,
)
from core.etapas_views import acciones_disponibles
from titulacion import services
from titulacion.models import (
    Convocatoria,
    Estudiante,
    Expediente,
)


# ==========================================
# DASHBOARD PRINCIPAL
# ==========================================

@login_required
def dashboard(request):

    total_estudiantes = Estudiante.objects.count()

    estados_finales = [
        estado
        for estado, siguientes in Expediente.TRANSICIONES.items()
        if not siguientes
    ]

    expedientes_activos = Expediente.objects.exclude(
        estado__in=estados_finales
    ).count()

    aprobados = Expediente.objects.filter(
        estado="GRADUADO"
    ).count()

    # Esperan una decisión de las etapas 3 y 4.
    pendientes = Expediente.objects.filter(
        estado__in=["OPCION_SELECCIONADA", "PLAN_APROBADO"]
    ).count()

    context = {
        "titulo": "Panel de control",
        "total_estudiantes": total_estudiantes,
        "expedientes_activos": expedientes_activos,
        "aprobados": aprobados,
        "pendientes": pendientes,
    }

    return render(
        request,
        "dashboard.html",
        context
    )


# ==========================================
# LISTADO DE ESTUDIANTES
# ==========================================

@login_required
def lista_estudiantes(request):

    if not puede_consultar_estudiantes(request.user):
        raise PermissionDenied(
            "No tienes permisos para consultar estudiantes."
        )

    estudiantes = Estudiante.objects.select_related(
        "usuario"
    ).prefetch_related(
        "expedientes__convocatoria"
    ).order_by(
        "apellidos",
        "nombres"
    )

    context = {
        "titulo": "Gestión de estudiantes",
        "estudiantes": estudiantes,
    }

    return render(
        request,
        "estudiantes.html",
        context
    )


# ==========================================
# LISTADO DE CONVOCATORIAS
# ==========================================

@login_required
def lista_convocatorias(request):

    puede_gestionar = puede_gestionar_convocatorias(
        request.user
    )

    convocatorias = Convocatoria.objects.annotate(
        total_inscritos=Count(
            "expedientes",
            distinct=True
        )
    ).order_by(
        "-fecha_inicio",
        "-id"
    )

    if not puede_consultar_convocatorias(request.user):

        if es_estudiante(request.user):
            convocatorias = convocatorias.filter(
                activa=True
            )
        else:
            raise PermissionDenied(
                "No tienes permisos para consultar convocatorias."
            )

    context = {
        "titulo": "Gestión de convocatorias",
        "convocatorias": convocatorias,
        "puede_gestionar": puede_gestionar,
    }

    return render(
        request,
        "convocatorias.html",
        context
    )


# ==========================================
# CREAR CONVOCATORIA
# ==========================================

@login_required
def crear_convocatoria(request):

    if not puede_gestionar_convocatorias(request.user):
        raise PermissionDenied(
            "No tienes permisos para crear convocatorias."
        )

    if request.method == "POST":

        formulario = ConvocatoriaForm(request.POST)

        if formulario.is_valid():

            services.crear_convocatoria(
                formulario.save(commit=False)
            )

            messages.success(
                request,
                "Convocatoria creada correctamente. "
                "Permanece cerrada hasta que la habilites."
            )

            return redirect("convocatorias")

    else:
        formulario = ConvocatoriaForm()

    context = {
        "titulo": "Nueva convocatoria",
        "formulario": formulario,
        "modo_edicion": False,
    }

    return render(
        request,
        "convocatoria_form.html",
        context
    )


# ==========================================
# EDITAR CONVOCATORIA
# ==========================================

@login_required
def editar_convocatoria(request, convocatoria_id):

    if not puede_gestionar_convocatorias(request.user):
        raise PermissionDenied(
            "No tienes permisos para editar convocatorias."
        )

    convocatoria = get_object_or_404(
        Convocatoria,
        pk=convocatoria_id
    )

    if request.method == "POST":

        formulario = ConvocatoriaForm(
            request.POST,
            instance=convocatoria
        )

        if formulario.is_valid():

            formulario.save()

            messages.success(
                request,
                "Convocatoria actualizada correctamente."
            )

            return redirect("convocatorias")

    else:
        formulario = ConvocatoriaForm(
            instance=convocatoria
        )

    context = {
        "titulo": "Editar convocatoria",
        "formulario": formulario,
        "modo_edicion": True,
        "convocatoria": convocatoria,
    }

    return render(
        request,
        "convocatoria_form.html",
        context
    )


# ==========================================
# ABRIR O CERRAR CONVOCATORIA
# ==========================================

@login_required
@require_POST
def cambiar_estado_convocatoria(request, convocatoria_id):

    if not puede_gestionar_convocatorias(request.user):
        raise PermissionDenied(
            "No tienes permisos para cambiar convocatorias."
        )

    convocatoria = get_object_or_404(
        Convocatoria,
        pk=convocatoria_id
    )

    convocatoria = services.alternar_convocatoria(
        convocatoria
    )

    estado = (
        "abierta"
        if convocatoria.activa
        else "cerrada"
    )

    messages.success(
        request,
        f"La convocatoria ha sido {estado} correctamente."
    )

    return redirect("convocatorias")


# ==========================================
# CONSULTAR INSCRITOS EN CONVOCATORIA
# ==========================================

@login_required
def inscritos_convocatoria(request, convocatoria_id):

    if not puede_consultar_convocatorias(request.user):
        raise PermissionDenied(
            "No tienes permisos para consultar inscritos."
        )

    convocatoria = get_object_or_404(
        Convocatoria,
        pk=convocatoria_id
    )

    expedientes = Expediente.objects.filter(
        convocatoria=convocatoria
    ).select_related(
        "estudiante"
    ).order_by(
        "estudiante__apellidos",
        "estudiante__nombres"
    )

    context = {
        "titulo": "Estudiantes inscritos",
        "convocatoria": convocatoria,
        "expedientes": expedientes,
    }

    return render(
        request,
        "convocatoria_inscritos.html",
        context
    )


# ==========================================
# LISTADO DE EXPEDIENTES
# ==========================================

@login_required
def lista_expedientes(request):

    es_alumno = es_estudiante(request.user)

    if not es_alumno and not puede_consultar_expedientes(
        request.user
    ):
        raise PermissionDenied(
            "No tienes permisos para consultar expedientes."
        )

    expedientes = Expediente.objects.select_related(
        "estudiante",
        "convocatoria"
    ).order_by("-fecha_registro")

    if es_alumno:

        expedientes = expedientes.filter(
            estudiante__usuario=request.user
        )

    else:

        estado = request.GET.get("estado", "")
        modalidad = request.GET.get("modalidad", "")
        convocatoria_id = request.GET.get("convocatoria", "")

        estados_validos = dict(Expediente.ESTADOS)
        modalidades_validas = dict(Expediente.MODALIDADES)

        if estado in estados_validos:
            expedientes = expedientes.filter(
                estado=estado
            )

        if modalidad in modalidades_validas:
            expedientes = expedientes.filter(
                modalidad=modalidad
            )

        if convocatoria_id.isdigit():
            expedientes = expedientes.filter(
                convocatoria_id=int(convocatoria_id)
            )

    context = {
        "titulo": (
            "Mis expedientes"
            if es_alumno
            else "Gestión de expedientes"
        ),
        "expedientes": expedientes,
        "es_alumno": es_alumno,
        "estados": Expediente.ESTADOS,
        "modalidades": Expediente.MODALIDADES,
        "convocatorias": Convocatoria.objects.order_by(
            "-fecha_inicio"
        ),
        "filtro_estado": request.GET.get("estado", ""),
        "filtro_modalidad": request.GET.get("modalidad", ""),
        "filtro_convocatoria": request.GET.get(
            "convocatoria", ""
        ),
    }

    return render(
        request,
        "expedientes.html",
        context
    )


# ==========================================
# INSCRIPCIÓN DEL ESTUDIANTE
# ==========================================

@login_required
def inscribir_estudiante(request):

    if not es_estudiante(request.user):
        raise PermissionDenied(
            "Solo los estudiantes pueden inscribirse."
        )

    estudiante = Estudiante.objects.filter(
        usuario=request.user
    ).first()

    if estudiante is None:

        messages.error(
            request,
            "Tu usuario no tiene un perfil de estudiante "
            "asociado. Contacta al área de Titulación."
        )

        return redirect("expedientes")

    # Diagrama, etapa 1: con nivel menor a 3 el estudiante
    # ve sus datos, pero no puede registrarse.
    if not estudiante.puede_iniciar_titulacion:
        convocatorias_disponibles = Convocatoria.objects.none()
    else:
        convocatorias_disponibles = (
            services.convocatorias_disponibles(estudiante)
        )

    if request.method == "POST":

        formulario = InscripcionForm(
            request.POST,
            convocatorias_disponibles=convocatorias_disponibles
        )

        if formulario.is_valid():

            try:

                services.inscribir_estudiante(
                    estudiante,
                    formulario.cleaned_data["convocatoria"],
                    formulario.cleaned_data["modalidad"],
                    formulario.cleaned_data["tema"],
                )

            except ValidationError as error:

                formulario.add_error("convocatoria", error)

            else:

                messages.success(
                    request,
                    "Inscripción registrada correctamente. Imprime el acta de "
                    "selección, fírmala con el coordinador de carrera y "
                    "súbela en PDF desde el detalle del expediente."
                )

                return redirect("expedientes")

    else:

        formulario = InscripcionForm(
            convocatorias_disponibles=convocatorias_disponibles
        )

    context = {
        "titulo": "Nueva inscripción",
        "estudiante": estudiante,
        "formulario": formulario,
        "hay_convocatorias": convocatorias_disponibles.exists(),
    }

    return render(
        request,
        "inscripcion_form.html",
        context
    )


# ==========================================
# DETALLE DEL EXPEDIENTE
# ==========================================

@login_required
def detalle_expediente(request, expediente_id):

    expediente = get_object_or_404(
        Expediente.objects.select_related(
            "estudiante",
            "convocatoria"
        ),
        pk=expediente_id
    )

    if not puede_ver_expediente(request.user, expediente):
        raise PermissionDenied(
            "No tienes permisos para consultar este expediente."
        )

    acta = getattr(expediente, "acta_grado", None)

    firmadas = list(
        expediente.actas_firmadas.select_related("subida_por")
    )

    context = {
        "titulo": "Detalle del expediente",
        "expediente": expediente,
        "acciones": acciones_disponibles(request.user, expediente),
        "acta": acta,
        # Listas de versiones: la primera es la vigente.
        "firmadas_seleccion": [a for a in firmadas if a.tipo == "SELECCION"],
        "firmadas_grado": [a for a in firmadas if a.tipo == "GRADO"],
        # Solo es obligatoria mientras se espera la idoneidad; los
        # expedientes que ya pasaron esa etapa no la exigen.
        "seleccion_obligatoria": services.puede_subir_acta_seleccion(expediente),
        "subir_seleccion": (
            puede_subir_acta_seleccion(request.user, expediente)
            and services.puede_subir_acta_seleccion(expediente)
        ),
        "subir_grado": (
            puede_subir_acta_grado(request.user)
            and services.puede_subir_acta_grado(expediente)
        ),
        "formulario_acta": ActaFirmadaForm(),
        "historial": expediente.historial.select_related(
            "usuario"
        ).prefetch_related("correos"),
    }

    return render(
        request,
        "expediente_detalle.html",
        context
    )


# ==========================================
# ETAPA 3: TEMA DE TITULACIÓN (COORDINADOR)
# ==========================================

@login_required
def registrar_tema(request, expediente_id):
    """Registra el tema que el instituto asigna al Complexivo o
    corrige un tema ya registrado. El plan nunca se niega."""

    if not puede_registrar_tema(request.user):
        raise PermissionDenied(
            "Solo el Coordinador de carrera registra o corrige el tema."
        )

    expediente = get_object_or_404(
        Expediente.objects.select_related(
            "estudiante",
            "convocatoria"
        ),
        pk=expediente_id
    )

    if expediente.finalizado:

        messages.info(
            request,
            "El proceso de este expediente ya terminó; "
            "no se puede cambiar el tema."
        )

        return redirect(
            "detalle_expediente",
            expediente_id=expediente.id
        )

    registra = expediente.estado == "OPCION_SELECCIONADA"

    if request.method == "POST":

        formulario = TemaForm(request.POST)

        if formulario.is_valid():

            try:

                services.registrar_tema(
                    expediente,
                    formulario.cleaned_data["tema"],
                    request.user,
                )

            except ValidationError as error:

                formulario.add_error(None, error)

            else:

                messages.success(
                    request,
                    "Tema registrado. El plan quedó aprobado."
                    if registra else "Tema corregido."
                )

                return redirect(
                    "detalle_expediente",
                    expediente_id=expediente.id
                )

    else:

        formulario = TemaForm(
            initial={"tema": expediente.tema}
        )

    if registra and expediente.modalidad == "COMPLEXIVO":
        titulo = "Registrar tema asignado"
        subtitulo = (
            "Etapa 3 · Registro de tema de titulación. Escribe el tema "
            "que el instituto asignó al estudiante. Al guardarlo, el "
            "plan queda aprobado y sigue la declaración de idoneidad."
        )
    elif registra:
        titulo = "Registrar tema del plan"
        subtitulo = (
            "Etapa 3 · Registro de tema de titulación. Escribe el tema "
            "del plan aprobado en Emprendimiento 1. Al guardarlo, el "
            "plan queda aprobado y sigue la declaración de idoneidad."
        )
    else:
        titulo = "Corregir tema"
        subtitulo = (
            "Corrige el tema registrado (por ejemplo, un error de "
            "escritura). El estado del expediente no cambia; la "
            "corrección queda anotada en las observaciones."
        )

    context = {
        "titulo": titulo,
        "subtitulo": subtitulo,
        "expediente": expediente,
        "formulario": formulario,
        "texto_boton": "Guardar tema",
    }

    return render(
        request,
        "expediente_etapa.html",
        context
    )


# ==========================================
# ETAPA 4: DECLARACIÓN DE IDONEIDAD (TITULACIÓN)
# ==========================================

@login_required
def verificar_aptitud(request, expediente_id):

    if not puede_verificar_aptitud(request.user):
        raise PermissionDenied(
            "Solo la Unidad de Titulación declara la idoneidad."
        )

    expediente = get_object_or_404(
        Expediente.objects.select_related(
            "estudiante",
            "convocatoria"
        ),
        pk=expediente_id
    )

    if expediente.estado != "PLAN_APROBADO":

        messages.info(
            request,
            "La idoneidad se declara cuando el plan está "
            "aprobado y todavía no se ha declarado."
        )

        return redirect(
            "detalle_expediente",
            expediente_id=expediente.id
        )

    if not expediente.tiene_acta_seleccion_firmada:

        messages.warning(
            request,
            "Falta el acta de selección firmada. El estudiante debe "
            "subirla antes de que se declare la idoneidad."
        )

        return redirect(
            "detalle_expediente",
            expediente_id=expediente.id
        )

    if request.method == "POST":

        formulario = AptitudForm(request.POST)

        if formulario.is_valid():

            try:

                services.declarar_idoneidad(
                    expediente,
                    formulario.cleaned_data,
                    request.user,
                    formulario.cleaned_data["observaciones"],
                )

            except ValidationError as error:

                formulario.add_error(None, error)

            else:

                messages.success(
                    request,
                    "Declaración de idoneidad registrada correctamente."
                )

                return redirect(
                    "detalle_expediente",
                    expediente_id=expediente.id
                )

    else:

        formulario = AptitudForm()

    context = {
        "titulo": "Declaración de idoneidad",
        "subtitulo": (
            "Etapa 4 · Declaración de idoneidad. Marca los requisitos "
            "que el estudiante cumple. Es idóneo solo si cumple todos; "
            "si falta alguno, el proceso termina y debes "
            "indicar el motivo en las observaciones."
        ),
        "expediente": expediente,
        "formulario": formulario,
        "texto_boton": "Guardar declaración",
    }

    return render(
        request,
        "expediente_etapa.html",
        context
    )
