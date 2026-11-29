
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from core.docentes_forms import DocenteForm
from core.permisos import puede_gestionar_docentes
from titulacion import services
from titulacion.models import PerfilDocente


@login_required
def lista_docentes(request):

    if not puede_gestionar_docentes(request.user):
        raise PermissionDenied(
            "No tienes permisos para gestionar docentes."
        )

    docentes = (
        PerfilDocente.objects
        .select_related("usuario")
        .annotate(
            total_tutorias=Count(
                "usuario__tutorias_asignadas",
                filter=Q(
                    usuario__tutorias_asignadas__estado="ASIGNADO"
                ),
                distinct=True,
            )
        )
        .order_by(
            "usuario__last_name",
            "usuario__first_name",
            "usuario__username",
        )
    )

    busqueda = request.GET.get("buscar", "").strip()

    if busqueda:
        docentes = docentes.filter(
            Q(usuario__first_name__icontains=busqueda)
            | Q(usuario__last_name__icontains=busqueda)
            | Q(usuario__username__icontains=busqueda)
            | Q(usuario__email__icontains=busqueda)
            | Q(carrera__icontains=busqueda)
            | Q(especialidad__icontains=busqueda)
        )

    return render(request, "docentes.html", {
        "titulo": "Gestión de docentes",
        "docentes": docentes,
        "busqueda": busqueda,
    })


@login_required
def crear_docente(request):

    if not puede_gestionar_docentes(request.user):
        raise PermissionDenied(
            "No tienes permisos para registrar docentes."
        )

    if request.method == "POST":
        formulario = DocenteForm(request.POST)

        if formulario.is_valid():
            perfil = services.registrar_docente(
                formulario.cleaned_data,
                request.build_absolute_uri(reverse("login")),
            )

            messages.success(
                request,
                "Docente registrado correctamente. Se envió su usuario al "
                f"correo {perfil.usuario.email}. Su primera contraseña es su "
                "nombre de usuario y deberá cambiarla al ingresar."
            )

            return redirect("docentes")

    else:
        formulario = DocenteForm()

    return render(request, "docente_form.html", {
        "titulo": "Nuevo docente",
        "formulario": formulario,
        "modo_edicion": False,
    })


@login_required
def editar_docente(request, docente_id):

    if not puede_gestionar_docentes(request.user):
        raise PermissionDenied(
            "No tienes permisos para editar docentes."
        )

    docente = get_object_or_404(
        PerfilDocente.objects.select_related("usuario"),
        pk=docente_id,
    )

    usuario = docente.usuario

    if request.method == "POST":
        formulario = DocenteForm(
            request.POST,
            usuario_actual=usuario,
        )

        if formulario.is_valid():
            services.actualizar_docente(
                docente,
                formulario.cleaned_data,
            )

            messages.success(
                request,
                "Datos del docente actualizados correctamente."
            )

            return redirect("docentes")

    else:
        formulario = DocenteForm(
            usuario_actual=usuario,
            initial={
                "username": usuario.username,
                "first_name": usuario.first_name,
                "last_name": usuario.last_name,
                "email": usuario.email,
                "carrera": docente.carrera,
                "especialidad": docente.especialidad,
                "titulo_academico": docente.titulo_academico,
                "disponible": docente.disponible,
            },
        )

    return render(request, "docente_form.html", {
        "titulo": "Editar docente",
        "formulario": formulario,
        "modo_edicion": True,
        "docente": docente,
    })
