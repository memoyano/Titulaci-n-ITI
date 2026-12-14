from django.core.management.base import BaseCommand, CommandError

from core import respaldos


class Command(BaseCommand):

    help = (
        "Reemplaza la base de SQL Server con un respaldo (.bak). "
        "Antes guarda un respaldo de seguridad de la base actual."
    )

    def add_arguments(self, parser):
        parser.add_argument("archivo", help="Ruta del archivo .bak")
        parser.add_argument(
            "--confirmar",
            action="store_true",
            help="Restaura sin preguntar.",
        )

    def handle(self, *args, **opciones):

        nombre = respaldos.nombre_base()

        if not opciones["confirmar"]:
            respuesta = input(
                f"Se reemplazará TODA la base {nombre} con "
                f"{opciones['archivo']}. Escriba SI para continuar: "
            )
            if respuesta.strip().upper() != "SI":
                raise CommandError("Restauración cancelada.")

        seguridad = respaldos.restaurar(opciones["archivo"])

        if seguridad:
            self.stdout.write(
                f"Respaldo de la base anterior: {seguridad}"
            )

        self.stdout.write(self.style.SUCCESS(
            f"Base {nombre} restaurada desde {opciones['archivo']}."
        ))

        if respaldos.zip_de(opciones["archivo"]).is_file():
            self.stdout.write("Actas firmadas restauradas desde el .zip del respaldo.")
        else:
            self.stdout.write(
                "El respaldo no trae .zip de actas firmadas: "
                "los archivos actuales no se modificaron."
            )
