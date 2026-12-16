from datetime import timedelta

from django.contrib.auth.models import Group, User
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from titulacion.models import (
    ActaFirmada,
    ActaGrado,
    AsignacionTutor,
    Convocatoria,
    CorreoEnviado,
    Estudiante,
    Expediente,
    HistorialExpediente,
    PerfilDocente,
    VerificacionAptitud,
)
from titulacion.pdf_simple import pdf_de_texto

from titulacion.services import sumar_meses


# Misma contraseña de demostración que crear_demo.
# Nunca ejecutar este comando en producción.
CLAVE_DEMO = "DemoITI2026!"

PREFIJO = "demo_"

NOMBRE_CONVOCATORIA = "Convocatoria DEMO 2026-2027"

# (usuario, nombres, apellidos, nivel, modalidad, estado final o None)
ESTUDIANTES = [
    ("demo_nuevo", "Valentina", "Paredes", 3, None, None),
    ("demo_nivel2", "Mateo", "Salinas", 2, None, None),
    ("demo_registrado", "Camila", "Andrade", 3, "COMPLEXIVO", "OPCION_SELECCIONADA"),
    ("demo_plan", "Diego", "Villacís", 4, "PIG", "PLAN_APROBADO"),
    ("demo_apto", "Sofía", "Cárdenas", 4, "PIG", "IDONEO"),
    ("demo_desarrollo", "Joaquín", "Mena", 4, "PIG", "EN_DESARROLLO"),
    ("demo_complexivo", "Lucía", "Ortega", 4, "COMPLEXIVO", "IDONEO"),
]

# Camino que recorre cada expediente hasta su estado final.
CAMINO = ["OPCION_SELECCIONADA", "PLAN_APROBADO", "IDONEO", "EN_DESARROLLO"]


class Command(BaseCommand):
    help = (
        "Deja datos listos para presentar el sistema: convocatoria "
        "abierta y estudiantes demo en cada etapa, con correos que "
        "llegan a la cuenta indicada. Borra y recrea solo los datos "
        "demo; no envía correos."
    )

    def add_arguments(self, parser):

        parser.add_argument(
            "--correo",
            required=True,
            help="Cuenta de Gmail que recibirá los correos (usa alias con +)",
        )

    def alias(self, nombre):
        local, dominio = self.correo.split("@")
        return f"{local}+{nombre}@{dominio}"

    @transaction.atomic
    def handle(self, *args, **options):

        self.correo = options["correo"].strip().lower()

        if self.correo.count("@") != 1 or "+" in self.correo:
            raise CommandError(
                "Indica una cuenta simple, por ejemplo sigueitit@gmail.com"
            )

        # Roles y usuarios base (coordinador, titulacion, secretaria).
        self._usuarios_base()

        self._borrar_demo_anterior()

        hoy = timezone.localdate()

        convocatoria = Convocatoria.objects.create(
            nombre=NOMBRE_CONVOCATORIA,
            fecha_inicio=hoy - timedelta(days=7),
            fecha_fin=hoy + timedelta(days=30),
            activa=True,
        )

        tutor = self._crear_tutor()

        for usuario, nombres, apellidos, nivel, modalidad, estado in ESTUDIANTES:

            estudiante = self._crear_estudiante(
                usuario, nombres, apellidos, nivel
            )

            if modalidad:
                self._crear_expediente(
                    estudiante, convocatoria, modalidad, estado, tutor
                )

        self._resumen(convocatoria)

    # ------------------------------------------------------------

    def _usuarios_base(self):

        for usuario, rol in [
            ("titulacion", "TITULACION"),
            ("coordinador", "COORDINADOR"),
            ("secretaria", "SECRETARIA"),
        ]:
            grupo, _ = Group.objects.get_or_create(name=rol)
            cuenta, creado = User.objects.get_or_create(username=usuario)

            if creado:
                cuenta.set_password(CLAVE_DEMO)

            # Para que la alerta a Titulación también llegue.
            cuenta.email = self.alias(usuario)
            cuenta.save()
            cuenta.groups.add(grupo)

        Group.objects.get_or_create(name="ESTUDIANTE")
        Group.objects.get_or_create(name="TUTOR")

        self.titulacion = User.objects.get(username="titulacion")
        self.coordinador = User.objects.get(username="coordinador")

    def _borrar_demo_anterior(self):

        expedientes = Expediente.objects.filter(
            estudiante__usuario__username__startswith=PREFIJO
        )

        # El orden importa: las relaciones están protegidas.
        CorreoEnviado.objects.filter(expediente__in=expedientes).delete()
        HistorialExpediente.objects.filter(expediente__in=expedientes).delete()
        VerificacionAptitud.objects.filter(expediente__in=expedientes).delete()
        AsignacionTutor.objects.filter(expediente__in=expedientes).delete()
        ActaGrado.objects.filter(expediente__in=expedientes).delete()
        for firmada in ActaFirmada.objects.filter(expediente__in=expedientes):
            firmada.archivo.delete(save=False)
            firmada.delete()
        expedientes.delete()

        Estudiante.objects.filter(
            usuario__username__startswith=PREFIJO
        ).delete()

        PerfilDocente.objects.filter(
            usuario__username__startswith=PREFIJO
        ).delete()

        HistorialExpediente.objects.filter(
            usuario__username__startswith=PREFIJO
        ).update(usuario=None)

        User.objects.filter(username__startswith=PREFIJO).delete()

        Convocatoria.objects.filter(nombre=NOMBRE_CONVOCATORIA).delete()

    def _crear_tutor(self):

        tutor = User.objects.create(
            username="demo_tutor",
            first_name="Andrea",
            last_name="Benítez",
            email=self.alias("tutor"),
        )
        tutor.set_password(CLAVE_DEMO)
        tutor.save()
        tutor.groups.add(Group.objects.get(name="TUTOR"))

        PerfilDocente.objects.create(
            usuario=tutor,
            carrera="Tecnología Superior en Desarrollo de Software",
            especialidad="Desarrollo web",
            titulo_academico="Magíster en Ingeniería de Software",
            disponible=True,
        )

        return tutor

    def _crear_estudiante(self, usuario, nombres, apellidos, nivel):

        cuenta = User.objects.create(
            username=usuario,
            first_name=nombres,
            last_name=apellidos,
            email=self.alias(usuario.removeprefix(PREFIJO)),
        )
        cuenta.set_password(CLAVE_DEMO)
        cuenta.save()
        cuenta.groups.add(Group.objects.get(name="ESTUDIANTE"))

        numero = [e[0] for e in ESTUDIANTES].index(usuario) + 1

        return Estudiante.objects.create(
            usuario=cuenta,
            cedula=f"09999990{numero:02d}",
            nombres=nombres,
            apellidos=apellidos,
            carrera="Tecnología Superior en Desarrollo de Software",
            nivel=nivel,
            correo=cuenta.email,
        )

    def _crear_expediente(self, estudiante, convocatoria, modalidad, estado, tutor):

        expediente = Expediente.objects.create(
            estudiante=estudiante,
            convocatoria=convocatoria,
            modalidad=modalidad,
            estado="OPCION_SELECCIONADA",
        )

        # Historial creado directamente: no dispara correos.
        HistorialExpediente.objects.create(
            expediente=expediente,
            estado_nuevo="OPCION_SELECCIONADA",
            usuario=estudiante.usuario,
            observacion="Selección de la opción de titulación.",
        )

        if estado == "OPCION_SELECCIONADA":
            return

        expediente.tema = (
            "Aplicación web para la gestión de prácticas preprofesionales"
            if modalidad == "PIG"
            else "Sistema de inventario para una pyme"
        )
        expediente.save(update_fields=["tema"])
        expediente.cambiar_estado(
            "PLAN_APROBADO",
            usuario=self.coordinador,
            observacion="Plan aprobado por el Coordinador.",
        )

        # Acta de selección firmada (necesaria para la idoneidad).
        acta = ActaFirmada(
            expediente=expediente,
            tipo=ActaFirmada.SELECCION,
            nombre_original="acta_seleccion_firmada.pdf",
            subida_por=estudiante.usuario,
        )
        acta.archivo.save(
            "acta.pdf",
            ContentFile(pdf_de_texto([
                "ACTA DE SELECCION DE LA OPCION DE TITULACION",
                f"Expediente #{expediente.id} - DEMOSTRACION",
                f"{estudiante.nombres} {estudiante.apellidos}",
                "Firmas: estudiante y coordinador de carrera",
            ])),
        )

        if estado == "PLAN_APROBADO":
            return

        VerificacionAptitud.objects.create(
            expediente=expediente,
            malla_cumplida=True,
            practicas_cumplidas=True,
            horas_practicas=240,
            vinculacion_cumplida=True,
            horas_vinculacion=96,
            idioma_a2=True,
            sin_deudas=True,
            verificado_por=self.titulacion,
        )
        expediente.cambiar_estado(
            "IDONEO",
            usuario=self.titulacion,
            observacion="Cumple todos los requisitos.",
        )

        if estado == "IDONEO":
            return

        AsignacionTutor.objects.create(
            expediente=expediente,
            tutor_asignado=tutor,
            asignado_por=self.titulacion,
            fecha_asignacion=timezone.now(),
            estado="ASIGNADO",
        )
        expediente.fecha_limite = sumar_meses(timezone.localdate(), 6)
        expediente.save(update_fields=["fecha_limite"])
        expediente.cambiar_estado(
            "EN_DESARROLLO",
            usuario=self.titulacion,
            observacion=(
                "Tutor asignado: Andrea Benítez. Fecha límite de "
                f"entrega: {expediente.fecha_limite:%d/%m/%Y}."
            ),
        )

    def _resumen(self, convocatoria):

        self.stdout.write(self.style.SUCCESS("Datos demo listos."))
        self.stdout.write(
            f"Convocatoria abierta: {convocatoria.nombre} "
            f"({convocatoria.fecha_inicio:%d/%m/%Y} al "
            f"{convocatoria.fecha_fin:%d/%m/%Y})"
        )
        self.stdout.write("")
        self.stdout.write("Usuario            Para mostrar")
        self.stdout.write("-----------------  ---------------------------------------------")

        guion = [
            ("demo_nuevo", "Estudiante: inscripción en vivo"),
            ("demo_nivel2", "Estudiante: bloqueo por nivel menor a 3"),
            ("coordinador", "Resultado del plan de Camila Andrade"),
            ("titulacion", "Idoneidad de Diego Villacís; tutor para Sofía Cárdenas"),
            ("demo_tutor", "Tutor: Mis tutorías (Joaquín Mena)"),
            ("demo_desarrollo", "Estudiante: historial completo de su expediente"),
        ]

        for usuario, uso in guion:
            self.stdout.write(f"{usuario:<17}  {uso}")

        self.stdout.write("")
        self.stdout.write(
            "Contraseña de todos: la misma de crear_demo. "
            f"Correos a {self.alias('...')}"
        )
