from django.core.management.base import BaseCommand

from core import respaldos


class Command(BaseCommand):

    help = (
        "Guarda un respaldo (.bak) de la base de SQL Server en la "
        "carpeta 'respaldos' y conserva los más recientes."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--conservar",
            type=int,
            default=30,
            help="Cantidad de respaldos que se guardan (0 = todos).",
        )

    def handle(self, *args, **opciones):

        destino = respaldos.respaldar(conservar=opciones["conservar"])
        tamano = destino.stat().st_size / (1024 * 1024)

        self.stdout.write(self.style.SUCCESS(
            f"Respaldo creado: {destino} ({tamano:.1f} MB)"
        ))

        archivos = respaldos.zip_de(destino)

        if archivos.is_file():
            self.stdout.write(f"Actas firmadas: {archivos}")
