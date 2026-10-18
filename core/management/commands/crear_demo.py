from django.core.management.base import BaseCommand
from django.contrib.auth.models import User, Group


class Command(BaseCommand):
    help = "Crea roles y usuarios de demostración"

    def handle(self, *args, **options):

        usuarios = [
            ("estudiante", "ESTUDIANTE"),
            ("coordinador", "COORDINADOR"),
            ("titulacion", "TITULACION"),
            ("tutor", "TUTOR"),
            ("lector", "LECTOR"),
            ("secretaria", "SECRETARIA"),
        ]

        for username, rol in usuarios:
            grupo, _ = Group.objects.get_or_create(name=rol)

            usuario, creado = User.objects.get_or_create(
                username=username
            )

            if creado:
                usuario.set_password("DemoITI2026!")
                usuario.save()

            usuario.groups.add(grupo)

            self.stdout.write(
                self.style.SUCCESS(
                    f"Usuario: {username} | Rol: {rol}"
                )
            )

        self.stdout.write(
            self.style.SUCCESS("Usuarios demo configurados.")
        )