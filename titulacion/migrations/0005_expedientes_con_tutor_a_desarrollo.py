from django.db import migrations


def mover_a_desarrollo(apps, schema_editor):

    # Expedientes PIG que ya tienen tutor oficial
    # pero quedaron en APTO antes de aplicar
    # las reglas de transición de estados.
    Expediente = apps.get_model("titulacion", "Expediente")

    Expediente.objects.filter(
        modalidad="PIG",
        estado="APTO",
        asignacion_tutor__estado="ASIGNADO",
    ).update(estado="DESARROLLO")


class Migration(migrations.Migration):

    dependencies = [
        ("titulacion", "0004_perfildocente"),
    ]

    operations = [
        migrations.RunPython(
            mover_a_desarrollo,
            migrations.RunPython.noop,
        ),
    ]
