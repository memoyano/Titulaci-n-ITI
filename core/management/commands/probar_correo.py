from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from titulacion.models import HistorialExpediente
from titulacion.notificaciones import construir_correo


class Command(BaseCommand):
    help = (
        "Envía a una dirección de prueba el correo informativo del "
        "último cambio de estado registrado. No modifica datos."
    )

    def add_arguments(self, parser):

        parser.add_argument(
            "--para",
            required=True,
            help="Correo que recibirá la prueba",
        )

        parser.add_argument(
            "--diagnostico",
            action="store_true",
            help="Prueba la conexión SMTP paso a paso (sin mostrar la clave)",
        )

        parser.add_argument(
            "--expediente",
            type=int,
            help="Expediente a usar (por defecto, el último cambio registrado)",
        )

    def diagnosticar(self, para):

        import smtplib
        import ssl

        clave = settings.EMAIL_HOST_PASSWORD

        self.stdout.write(f"Servidor: {settings.EMAIL_HOST}:{settings.EMAIL_PORT}")
        self.stdout.write(f"Usuario: {settings.EMAIL_HOST_USER}")
        self.stdout.write(
            f"Clave: {len(clave.replace(' ', ''))} caracteres sin espacios"
        )

        pasos = []

        try:
            pasos.append("1. Conectar")
            servidor = smtplib.SMTP(
                settings.EMAIL_HOST,
                settings.EMAIL_PORT,
                timeout=settings.EMAIL_TIMEOUT,
            )
            servidor.ehlo()

            pasos.append("2. Cifrar (STARTTLS)")
            servidor.starttls(context=ssl.create_default_context())
            servidor.ehlo()

            pasos.append("3. Iniciar sesión")
            # Un solo método (PLAIN): si falla, se ve el motivo real.
            # login() probaría otro método y Gmail cortaría la conexión,
            # ocultando el error de usuario o clave.
            servidor.user = settings.EMAIL_HOST_USER
            servidor.password = clave
            servidor.auth("PLAIN", servidor.auth_plain)

            pasos.append("4. Enviar")
            servidor.sendmail(
                settings.EMAIL_HOST_USER,
                [para],
                "Subject: SIGET-ITI | Diagnostico SMTP\r\n\r\n"
                "Si lees esto, el envio por SMTP funciona.\r\n",
            )

            servidor.quit()

        except Exception as error:
            for paso in pasos[:-1]:
                self.stdout.write(self.style.SUCCESS(f"{paso}: correcto"))

            if getattr(error, "smtp_code", None) == 535:
                self.stdout.write(self.style.WARNING(
                    "Gmail rechazó el usuario o la clave. Revisa que "
                    "SIGET_EMAIL_USUARIO sea exactamente la cuenta donde "
                    "creaste la contraseña de aplicación, y que la clave "
                    "sea esa contraseña (no la clave normal de Gmail)."
                ))

            raise CommandError(
                f"{pasos[-1]}: falló ({type(error).__name__}: {error})"
            )

        for paso in pasos:
            self.stdout.write(self.style.SUCCESS(f"{paso}: correcto"))

    def handle(self, *args, **options):

        if options["diagnostico"]:
            if "smtp" not in settings.EMAIL_BACKEND:
                raise CommandError(
                    "No hay servidor SMTP configurado (SIGET_EMAIL_SERVIDOR)."
                )
            self.diagnosticar(options["para"])
            return

        cambios = HistorialExpediente.objects.select_related(
            "expediente__estudiante",
            "expediente__convocatoria",
        ).order_by("-fecha", "-id")

        if options["expediente"]:
            cambios = cambios.filter(expediente_id=options["expediente"])

        cambio = cambios.first()

        if cambio is None:
            raise CommandError("No hay cambios de estado registrados.")

        correo = construir_correo(cambio, [options["para"]])

        self.stdout.write(f"Servidor de correo: {settings.EMAIL_BACKEND}")
        self.stdout.write(f"Remitente: {settings.DEFAULT_FROM_EMAIL}")
        self.stdout.write(f"Para: {options['para']}")
        self.stdout.write(f"Asunto: {correo.subject}")

        try:
            correo.send()
        except Exception as error:
            raise CommandError(f"No se pudo enviar: {error}")

        if "filebased" in settings.EMAIL_BACKEND:
            self.stdout.write(self.style.WARNING(
                "Sin SMTP configurado: el correo se guardó en "
                f"{settings.EMAIL_FILE_PATH}, no salió a internet."
            ))
        else:
            self.stdout.write(self.style.SUCCESS("Correo enviado."))
