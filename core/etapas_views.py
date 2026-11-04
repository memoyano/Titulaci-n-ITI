"""
Pantallas de las etapas 5 a 8 del flujo v2.

Todas siguen el mismo patrón: verificar quién puede actuar,
mostrar un formulario y llamar al servicio de la etapa.
Cada etapa se describe una sola vez en ETAPAS; la vista
genérica y el detalle del expediente leen de ahí.
"""

from dataclasses import dataclass
from typing import Callable

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from core import forms as f
from core import permisos
from titulacion import services
from titulacion.models import Expediente


@dataclass
class Etapa:

    titulo: str
    boton: str
    estados: tuple
    modalidad: str | None
    permitido: Callable
    formulario: Callable
    guardar: Callable
    subtitulo: Callable
    exito: str
    inicial: Callable = lambda expediente: {}

    def disponible(self, usuario, expediente):

        return (
            expediente.estado in self.estados
            and self.modalidad in (None, expediente.modalidad)
            and self.permitido(usuario, expediente)
        )


def _unidad(usuario, expediente):
    return permisos.puede_gestionar_etapas(usuario)


def _tutor(usuario, expediente):
    return permisos.es_tutor_de(usuario, expediente)


def _lector_sin_nota(usuario, expediente):

    if usuario.id == expediente.lector_especialista_id:
        return expediente.nota_lector_especialista is None

    if usuario.id == expediente.lector_metodologico_id:
        return expediente.nota_lector_metodologico is None

    return False


def _secretaria(usuario, expediente):
    return permisos.puede_registrar_acta(usuario)


def _fecha(fecha):
    return f"{fecha:%d/%m/%Y}" if fecha else "sin fecha"


ETAPAS = {
    "nota-teorico": Etapa(
        titulo="Nota del examen teórico",
        boton="Guardar nota",
        estados=("IDONEO", "SEGUNDA_OPORTUNIDAD"),
        modalidad="COMPLEXIVO",
        permitido=_unidad,
        formulario=lambda exp, datos: f.NotaForm(
            datos, etiqueta="Nota del examen teórico"
        ),
        guardar=lambda exp, d, u: services.registrar_nota_teorico(
            exp, d["nota"], u
        ),
        subtitulo=lambda exp: (
            "Etapa 5 · "
            + (
                "Segunda oportunidad del examen teórico. Con menos de 7 "
                "el proceso termina."
                if exp.estado == "SEGUNDA_OPORTUNIDAD"
                else "Primera oportunidad del examen teórico. Con 7 o más "
                "pasa al componente práctico; con menos, se habilita la "
                "segunda oportunidad."
            )
        ),
        exito="Nota del examen teórico registrada.",
    ),
    "asesor": Etapa(
        titulo="Asesor del componente práctico",
        boton="Asignar asesor",
        estados=("TEORICO_APROBADO",),
        modalidad="COMPLEXIVO",
        permitido=_unidad,
        formulario=lambda exp, datos: f.AsesorForm(datos),
        guardar=lambda exp, d, u: services.asignar_asesor(
            exp, d["asesor"], d["fecha_limite"], u
        ),
        subtitulo=lambda exp: (
            "Etapa 5 · Asignación de responsable y fecha. Selecciona el "
            "asesor y la fecha del componente práctico."
        ),
        exito="Asesor asignado.",
    ),
    "prorroga": Etapa(
        titulo="Registrar prórroga",
        boton="Registrar prórroga",
        estados=("EN_DESARROLLO", "PRORROGA_1"),
        modalidad="PIG",
        permitido=_unidad,
        formulario=lambda exp, datos: f.ProrrogaForm(datos),
        inicial=lambda exp: {
            "fecha_limite": services.fecha_prorroga_sugerida(exp)
        },
        guardar=lambda exp, d, u: services.registrar_prorroga(
            exp, d["fecha_limite"], u, d["observacion"]
        ),
        subtitulo=lambda exp: (
            "Etapa 5 · El estudiante no entregó en la fecha establecida "
            f"({_fecha(exp.fecha_limite)}). Se registra la prórroga "
            f"{1 if exp.estado == 'EN_DESARROLLO' else 2} de 2; cada una "
            "es de tres meses desde la fecha vigente."
        ),
        exito="Prórroga registrada.",
    ),
    "reprobar-plazo": Etapa(
        titulo="Registrar reprobado por plazo",
        boton="Registrar reprobado",
        estados=("PRORROGA_2",),
        modalidad="PIG",
        permitido=_unidad,
        formulario=lambda exp, datos: f.ReprobarPlazoForm(datos),
        inicial=lambda exp: {
            "observacion": services.OBSERVACION_SIN_PRORROGAS
        },
        guardar=lambda exp, d, u: services.reprobar_por_plazo(
            exp, u, d["observacion"]
        ),
        subtitulo=lambda exp: (
            "Etapa 5 · Venció la segunda prórroga "
            f"({_fecha(exp.fecha_limite)}) sin entrega. El proceso termina "
            "como reprobado con la observación que registres."
        ),
        exito="Se registró el expediente como reprobado.",
    ),
    "nota-tutor": Etapa(
        titulo="Calificación del tutor",
        boton="Confirmar entrega y guardar nota",
        estados=tuple(Expediente.PLAZO_PIG),
        modalidad="PIG",
        permitido=_tutor,
        formulario=lambda exp, datos: f.NotaForm(
            datos, etiqueta="Nota final de la rúbrica"
        ),
        guardar=lambda exp, d, u: services.registrar_nota_tutor(
            exp, d["nota"], u
        ),
        subtitulo=lambda exp: (
            "Etapa 6 · Al guardar confirmas que el estudiante entregó "
            f"dentro de la fecha establecida ({_fecha(exp.fecha_limite)}) "
            "y se avisa a la Unidad de Titulación. Registra solo la nota "
            "final de la rúbrica."
        ),
        exito="Nota registrada y Unidad de Titulación notificada.",
    ),
    "lectores": Etapa(
        titulo="Asignar lectores",
        boton="Asignar lectores",
        estados=("APROBADO_TUTOR",),
        modalidad="PIG",
        permitido=_unidad,
        formulario=lambda exp, datos: f.LectoresForm(datos),
        guardar=lambda exp, d, u: services.asignar_lectores(
            exp, d["especialista"], d["metodologico"], u
        ),
        subtitulo=lambda exp: (
            "Etapa 6 · Asignación de lectores. El tutor aprobó con "
            f"{exp.nota_tutor}. Los lectores deben ser docentes distintos "
            "y no pueden ser el tutor."
        ),
        exito="Lectores asignados.",
    ),
    "nota-lector": Etapa(
        titulo="Calificación del lector",
        boton="Guardar nota",
        estados=("EN_LECTURA",),
        modalidad="PIG",
        permitido=_lector_sin_nota,
        formulario=lambda exp, datos: f.NotaForm(
            datos, etiqueta="Nota final de la rúbrica"
        ),
        guardar=lambda exp, d, u: services.registrar_nota_lector(
            exp, d["nota"], u
        ),
        subtitulo=lambda exp: (
            "Etapa 6 · Registra solo la nota final de tu rúbrica. Cuando "
            "estén las dos notas, el proyecto se aprueba si ambas son 7 o más."
        ),
        exito="Nota registrada.",
    ),
    "tribunal": Etapa(
        titulo="Tribunal y fecha de defensa",
        boton="Registrar tribunal",
        estados=("APROBADO_LECTORES", "ASESOR_ASIGNADO"),
        modalidad=None,
        permitido=_unidad,
        formulario=lambda exp, datos: f.TribunalForm(datos),
        guardar=lambda exp, d, u: services.registrar_tribunal(
            exp, d["miembros"], d["fecha_defensa"], u
        ),
        subtitulo=lambda exp: (
            "Etapa 7 · Registro de tribunal y fecha de defensa."
        ),
        exito="Tribunal y fecha de defensa registrados.",
    ),
    "acta": Etapa(
        titulo="Acta de grado",
        boton="Registrar notas y generar acta",
        estados=("DEFENSA_PROGRAMADA",),
        modalidad=None,
        permitido=_secretaria,
        formulario=lambda exp, datos: f.ActaGradoForm(
            datos, modalidad=exp.modalidad
        ),
        guardar=lambda exp, d, u: services.registrar_acta_grado(
            exp, d["nota_malla"], d["nota_defensa"], u
        ),
        subtitulo=lambda exp: (
            "Etapa 8 · Defensa del "
            f"{_fecha(exp.fecha_defensa)}. La nota "
            + (
                "del examen teórico"
                if exp.modalidad == "COMPLEXIVO"
                else "del tutor"
            )
            + f" ({exp.nota_trabajo}) ya está en el sistema. La nota de "
            "grado es el promedio de las tres."
        ),
        exito="Acta de grado registrada.",
    ),
}


def acciones_disponibles(usuario, expediente):
    """Etapas que este usuario puede registrar ahora mismo
    en el expediente: (slug, etapa)."""

    return [
        (slug, etapa)
        for slug, etapa in ETAPAS.items()
        if etapa.disponible(usuario, expediente)
    ]


@login_required
def registrar_etapa(request, expediente_id, slug):

    etapa = ETAPAS.get(slug)

    if etapa is None:
        raise Http404("Etapa desconocida.")

    expediente = get_object_or_404(
        Expediente.objects.select_related(
            "estudiante",
            "convocatoria",
        ),
        pk=expediente_id,
    )

    if not etapa.permitido(request.user, expediente):
        raise PermissionDenied(
            "No tienes permisos para registrar esta etapa."
        )

    if not etapa.disponible(request.user, expediente):

        messages.info(
            request,
            "Esta etapa no está disponible en el estado actual "
            "del expediente."
        )

        return redirect("detalle_expediente", expediente_id=expediente.id)

    if request.method == "POST":

        formulario = etapa.formulario(expediente, request.POST)

        if formulario.is_valid():

            try:
                etapa.guardar(
                    expediente,
                    formulario.cleaned_data,
                    request.user,
                )

            except ValidationError as error:
                formulario.add_error(None, error)

            else:
                messages.success(request, etapa.exito)

                return redirect(
                    "detalle_expediente",
                    expediente_id=expediente.id,
                )

    else:
        formulario = etapa.formulario(expediente, None)
        formulario.initial.update(etapa.inicial(expediente))

    return render(request, "expediente_etapa.html", {
        "titulo": etapa.titulo,
        "subtitulo": etapa.subtitulo(expediente),
        "expediente": expediente,
        "formulario": formulario,
        "texto_boton": etapa.boton,
    })
