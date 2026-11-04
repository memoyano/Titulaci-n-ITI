
from datetime import date, timedelta

from django.contrib.auth.models import User, Group
from django.core.management.base import BaseCommand
from django.db import transaction

from titulacion.models import (
    Convocatoria,
    Estudiante,
    Expediente,
    HistorialExpediente,
)


class Command(BaseCommand):
    help = "Carga estudiantes, convocatorias y expedientes de demostracion"

    @transaction.atomic
    def handle(self, *args, **options):

        grupo, _ = Group.objects.get_or_create(
            name="ESTUDIANTE"
        )

        hoy = date.today()

        convocatoria1, _ = Convocatoria.objects.get_or_create(
            nombre="Convocatoria 2026 - Segundo periodo",
            defaults={
                "fecha_inicio": hoy - timedelta(days=30),
                "fecha_fin": hoy + timedelta(days=60),
                "activa": True,
            }
        )

        convocatoria2, _ = Convocatoria.objects.get_or_create(
            nombre="Convocatoria 2026 - Primer periodo",
            defaults={
                "fecha_inicio": date(2026, 1, 15),
                "fecha_fin": date(2026, 6, 30),
                "activa": False,
            }
        )

        datos = [
            ("Ana", "Morales", "EN_DESARROLLO", "PIG"),
            ("Carlos", "Ramirez", "IDONEO", "COMPLEXIVO"),
            ("Maria", "Torres", "PLAN_APROBADO", "PIG"),
            ("Luis", "Vargas", "OPCION_SELECCIONADA", "COMPLEXIVO"),
            ("Sofia", "Castillo", "DEFENSA_PROGRAMADA", "PIG"),
            ("Daniel", "Herrera", "TEORICO_APROBADO", "COMPLEXIVO"),
            ("Valeria", "Mendoza", "EN_LECTURA", "PIG"),
            ("Jorge", "Paredes", "REPROBADO", "COMPLEXIVO"),
            ("Camila", "Rojas", "GRADUADO", "PIG"),
            ("Andres", "Lopez", "PLAN_APROBADO", "COMPLEXIVO"),
            ("Paula", "Salazar", "IDONEO", "PIG"),
            ("Mateo", "Reyes", "OPCION_SELECCIONADA", "COMPLEXIVO"),
        ]

        for indice, (nombre, apellido, estado, modalidad) in enumerate(
            datos, start=1
        ):
            username = f"alumno{indice:02d}"

            usuario, creado = User.objects.get_or_create(
                username=username,
                defaults={
                    "first_name": nombre,
                    "last_name": apellido,
                    "email": f"{username}@demo.iti.local",
                }
            )

            if creado:
                usuario.set_password("DemoITI2026!")
                usuario.save()

            usuario.groups.add(grupo)

            estudiante, _ = Estudiante.objects.get_or_create(
                usuario=usuario,
                defaults={
                    "cedula": f"990000{indice:04d}",
                    "nombres": nombre,
                    "apellidos": apellido,
                    "carrera": "Tecnología Superior en Desarrollo de Software",
                    "nivel": 4,
                    "correo": usuario.email,
                }
            )

            convocatoria = (
                convocatoria2
                if estado == "GRADUADO"
                else convocatoria1
            )

            expediente, creado = Expediente.objects.get_or_create(
                estudiante=estudiante,
                convocatoria=convocatoria,
                defaults={
                    "modalidad": modalidad,
                    "estado": estado,
                    "observaciones": "Registro de demostracion",
                    "tema": (
                        ""
                        if estado == "OPCION_SELECCIONADA"
                        else f"Tema de demostracion de {nombre}"
                    ),
                }
            )

            if creado:
                HistorialExpediente.objects.create(
                    expediente=expediente,
                    estado_nuevo=estado,
                    observacion="Estado inicial de demostracion",
                )

        self.stdout.write(
            self.style.SUCCESS(
                "Datos de demostracion cargados correctamente."
            )
        )
