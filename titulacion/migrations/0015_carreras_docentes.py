from django.db import migrations


# Los docentes se registraban con el nombre corto de la carrera;
# ahora se elige de la lista con el nombre oficial.
NOMBRE_ANTERIOR = "Desarrollo de Software"
NOMBRE_OFICIAL = "Tecnología Superior en Desarrollo de Software"


def adelante(apps, schema_editor):
    PerfilDocente = apps.get_model("titulacion", "PerfilDocente")
    PerfilDocente.objects.filter(carrera=NOMBRE_ANTERIOR).update(carrera=NOMBRE_OFICIAL)


def atras(apps, schema_editor):
    PerfilDocente = apps.get_model("titulacion", "PerfilDocente")
    PerfilDocente.objects.filter(carrera=NOMBRE_OFICIAL).update(carrera=NOMBRE_ANTERIOR)


class Migration(migrations.Migration):

    dependencies = [
        ("titulacion", "0014_cuatro_niveles"),
    ]

    operations = [
        migrations.RunPython(adelante, atras),
    ]
