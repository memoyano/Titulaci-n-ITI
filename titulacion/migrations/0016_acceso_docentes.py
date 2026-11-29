from django.contrib.auth.hashers import make_password
from django.db import migrations, models


def dar_acceso_a_docentes(apps, schema_editor):
    """Los docentes registrados antes se crearon sin contraseña y no
    podían ingresar. Reciben la misma regla que los nuevos: su primera
    contraseña es su usuario y deben cambiarla al ingresar."""

    PerfilDocente = apps.get_model("titulacion", "PerfilDocente")

    for perfil in PerfilDocente.objects.select_related("usuario"):

        usuario = perfil.usuario

        # Contraseña inutilizable: Django la guarda empezando con "!".
        if usuario.password and not usuario.password.startswith("!"):
            continue

        usuario.password = make_password(usuario.username)
        usuario.save(update_fields=["password"])

        perfil.debe_cambiar_clave = True
        perfil.save(update_fields=["debe_cambiar_clave"])


class Migration(migrations.Migration):

    dependencies = [
        ("titulacion", "0015_carreras_docentes"),
    ]

    operations = [
        migrations.AddField(
            model_name="perfildocente",
            name="debe_cambiar_clave",
            field=models.BooleanField(default=False),
        ),
        migrations.RunPython(dar_acceso_a_docentes, migrations.RunPython.noop),
    ]
