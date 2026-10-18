from django.db import migrations


# Equivalencia entre los estados anteriores y los
# estados del diagrama de flujo. Las claves con
# modalidad aplican solo a esa opción de titulación.
EQUIVALENCIAS = {
    "INSCRITO": "REGISTRADO",
    # Tenía observaciones pendientes de la revisión
    # administrativa: queda esperando la verificación
    # de aptitud.
    "REVISION": "PLAN_APROBADO",
    "APTO": "APTO",
    ("DESARROLLO", "PIG"): "EN_DESARROLLO",
    ("DESARROLLO", "COMPLEXIVO"): "APTO",
    ("EVALUACION", "PIG"): "EN_LECTURA",
    ("EVALUACION", "COMPLEXIVO"): "TEORICO_APROBADO",
    "APROBADO": "GRADUADO",
    "CERRADO": "GRADUADO",
    "REPROBADO": "REPROBADO",
}


def convertir_estados(apps, schema_editor):

    Expediente = apps.get_model("titulacion", "Expediente")
    HistorialExpediente = apps.get_model(
        "titulacion", "HistorialExpediente"
    )

    for expediente in Expediente.objects.all():

        nuevo = EQUIVALENCIAS.get(
            (expediente.estado, expediente.modalidad),
            EQUIVALENCIAS.get(expediente.estado, expediente.estado),
        )

        if nuevo != expediente.estado:
            expediente.estado = nuevo
            expediente.save(update_fields=["estado"])

        # Punto de partida de la trazabilidad.
        HistorialExpediente.objects.create(
            expediente=expediente,
            estado_anterior="",
            estado_nuevo=nuevo,
            fecha=expediente.fecha_registro,
            observacion=(
                "Estado inicial migrado al flujo del diagrama."
            ),
        )


class Migration(migrations.Migration):

    dependencies = [
        ("titulacion", "0006_estados_diagrama_e_historial"),
    ]

    operations = [
        migrations.RunPython(
            convertir_estados,
            migrations.RunPython.noop,
        ),
    ]
