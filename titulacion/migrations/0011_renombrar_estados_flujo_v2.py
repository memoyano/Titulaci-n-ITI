from django.db import migrations


# Equivalencia entre los estados del flujo anterior y los
# del diagrama de flujo v2 (asesoría del 25/10/2026).
EQUIVALENCIAS = {
    "REGISTRADO": "OPCION_SELECCIONADA",
    "APTO": "IDONEO",
    "NO_APTO": "NO_IDONEO",
    # Ya no existe el cambio de opción: si no entrega ni con
    # la prórroga 2, la Unidad registra reprobado.
    "CAMBIO_OPCION": "REPROBADO",
}


def renombrar(apps, equivalencias):

    Expediente = apps.get_model("titulacion", "Expediente")
    HistorialExpediente = apps.get_model(
        "titulacion", "HistorialExpediente"
    )

    for anterior, nuevo in equivalencias.items():
        Expediente.objects.filter(estado=anterior).update(estado=nuevo)
        HistorialExpediente.objects.filter(
            estado_anterior=anterior
        ).update(estado_anterior=nuevo)
        HistorialExpediente.objects.filter(
            estado_nuevo=anterior
        ).update(estado_nuevo=nuevo)


def adelante(apps, schema_editor):
    renombrar(apps, EQUIVALENCIAS)


def atras(apps, schema_editor):
    # CAMBIO_OPCION no se puede distinguir de un REPROBADO
    # por nota, así que no se revierte.
    renombrar(apps, {
        nuevo: anterior
        for anterior, nuevo in EQUIVALENCIAS.items()
        if anterior != "CAMBIO_OPCION"
    })


class Migration(migrations.Migration):

    dependencies = [
        ("titulacion", "0010_flujo_v2_campos"),
    ]

    operations = [
        migrations.RunPython(adelante, atras),
    ]
