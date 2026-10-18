import django.core.validators
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("titulacion", "0008_correos_enviados"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        # Los estudiantes que ya existían se inscribieron en una
        # convocatoria, así que como mínimo están en tercer nivel.
        migrations.AddField(
            model_name="estudiante",
            name="nivel",
            field=models.PositiveSmallIntegerField(
                default=3,
                validators=[
                    django.core.validators.MinValueValidator(1),
                    django.core.validators.MaxValueValidator(10),
                ],
            ),
            preserve_default=False,
        ),
        migrations.CreateModel(
            name="VerificacionAptitud",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("malla_cumplida", models.BooleanField(default=False)),
                ("practicas_cumplidas", models.BooleanField(default=False)),
                ("horas_practicas", models.PositiveIntegerField(blank=True, null=True)),
                ("vinculacion_cumplida", models.BooleanField(default=False)),
                ("horas_vinculacion", models.PositiveIntegerField(blank=True, null=True)),
                ("idioma_a2", models.BooleanField(default=False)),
                ("sin_deudas", models.BooleanField(default=False)),
                ("observaciones", models.TextField(blank=True)),
                ("fecha", models.DateTimeField(default=django.utils.timezone.now)),
                ("expediente", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="verificacion_aptitud", to="titulacion.expediente")),
                ("verificado_por", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="verificaciones_aptitud", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "Verificación de aptitud",
                "verbose_name_plural": "Verificaciones de aptitud",
            },
        ),
    ]
