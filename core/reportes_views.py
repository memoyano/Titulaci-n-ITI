"""
Reporte de seguimiento del proceso de titulación: en qué
etapa está cada estudiante, desde cuándo, y qué proyectos
tienen el plazo vencido. Se puede descargar para Excel.
"""

import csv

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Max
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from core.permisos import puede_consultar_expedientes
from titulacion.models import CARRERAS, Convocatoria, Expediente


def _filtrar(parametros):

    expedientes = (
        Expediente.objects.select_related("estudiante", "convocatoria")
        .annotate(ultimo_cambio=Max("historial__fecha"))
        .order_by("estudiante__apellidos", "estudiante__nombres")
    )

    filtros = {
        "convocatoria": parametros.get("convocatoria", ""),
        "carrera": parametros.get("carrera", ""),
        "modalidad": parametros.get("modalidad", ""),
    }

    if filtros["convocatoria"].isdigit():
        expedientes = expedientes.filter(convocatoria_id=filtros["convocatoria"])

    if filtros["carrera"]:
        expedientes = expedientes.filter(estudiante__carrera=filtros["carrera"])

    if filtros["modalidad"]:
        expedientes = expedientes.filter(modalidad=filtros["modalidad"])

    return list(expedientes), filtros


def _filas(expedientes):

    hoy = timezone.localdate()
    filas = []

    for expediente in expedientes:

        desde = (
            timezone.localtime(expediente.ultimo_cambio).date()
            if expediente.ultimo_cambio
            else timezone.localtime(expediente.fecha_registro).date()
        )

        filas.append({
            "expediente": expediente,
            "dias_en_estado": (hoy - desde).days,
            "plazo_vencido": (
                expediente.estado in Expediente.PLAZO_PIG
                and expediente.fecha_limite is not None
                and expediente.fecha_limite < hoy
            ),
        })

    return filas


@login_required
def reporte_seguimiento(request):

    if not puede_consultar_expedientes(request.user):
        raise PermissionDenied(
            "No tienes permisos para consultar el reporte."
        )

    expedientes, filtros = _filtrar(request.GET)
    filas = _filas(expedientes)

    if request.GET.get("formato") == "csv":
        return _descargar_csv(filas)

    por_etapa = [
        {
            "numero": numero,
            "nombre": nombre,
            "total": sum(1 for e in expedientes if e.etapa == numero),
        }
        for numero, nombre in Expediente.NOMBRES_ETAPA.items()
        if numero > 1
    ]

    return render(request, "reporte_seguimiento.html", {
        "titulo": "Reporte de seguimiento",
        "filas": filas,
        "filtros": filtros,
        "por_etapa": por_etapa,
        "total": len(expedientes),
        "graduados": sum(1 for e in expedientes if e.estado == "GRADUADO"),
        "sin_exito": sum(
            1 for e in expedientes
            if e.estado in Expediente.FINALES_SIN_EXITO
        ),
        "vencidos": sum(1 for fila in filas if fila["plazo_vencido"]),
        "convocatorias": Convocatoria.objects.order_by("-fecha_inicio"),
        "carreras": CARRERAS,
        "modalidades": Expediente.MODALIDADES,
        "parametros": request.GET.urlencode(),
    })


def _descargar_csv(filas):

    respuesta = HttpResponse(content_type="text/csv; charset=utf-8")
    respuesta["Content-Disposition"] = (
        'attachment; filename="seguimiento_titulacion.csv"'
    )

    # BOM y punto y coma para que Excel en español lo abra bien.
    respuesta.write("﻿")
    escritor = csv.writer(respuesta, delimiter=";")

    escritor.writerow([
        "Expediente", "Identificación", "Estudiante", "Carrera",
        "Convocatoria", "Opción", "Etapa", "Estado",
        "Fecha límite", "Plazo vencido", "Último cambio",
        "Días en el estado",
    ])

    for fila in filas:
        e = fila["expediente"]
        escritor.writerow([
            e.id,
            e.estudiante.cedula,
            f"{e.estudiante.apellidos} {e.estudiante.nombres}",
            e.estudiante.carrera,
            e.convocatoria.nombre,
            e.get_modalidad_display(),
            f"{e.etapa}. {e.nombre_etapa}",
            e.get_estado_display(),
            f"{e.fecha_limite:%d/%m/%Y}" if e.fecha_limite else "",
            "Sí" if fila["plazo_vencido"] else "",
            (
                f"{timezone.localtime(e.ultimo_cambio):%d/%m/%Y}"
                if e.ultimo_cambio else ""
            ),
            fila["dias_en_estado"],
        ])

    return respuesta
