from datetime import date

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase

from titulacion import services
from titulacion.models import (
    Convocatoria,
    Estudiante,
    Expediente,
    HistorialExpediente,
    VerificacionAptitud,
)


def crear_expediente(modalidad="PIG", estado="REGISTRADO"):

    numero = Estudiante.objects.count() + 1

    usuario = User.objects.create(username=f"alumno{numero}")

    estudiante = Estudiante.objects.create(
        usuario=usuario,
        cedula=f"{numero:010d}",
        nombres="Ana",
        apellidos="Morales",
        carrera="Desarrollo de Software",
        nivel=4,
        correo="ana@demo.local",
    )

    convocatoria = Convocatoria.objects.create(
        nombre="Convocatoria de prueba",
        fecha_inicio=date(2026, 1, 1),
        fecha_fin=date(2026, 12, 31),
    )

    return Expediente.objects.create(
        estudiante=estudiante,
        convocatoria=convocatoria,
        modalidad=modalidad,
        estado=estado,
    )



TODO_CUMPLIDO = {
    "malla_cumplida": True,
    "practicas_cumplidas": True,
    "vinculacion_cumplida": True,
    "idioma_a2": True,
    "sin_deudas": True,
}

class TransicionesExpedienteTests(TestCase):

    def recorrer(self, expediente, estados):

        for estado in estados:
            expediente.cambiar_estado(estado)

        expediente.refresh_from_db()

        return expediente

    def test_camino_feliz_proyecto_integrador(self):

        expediente = self.recorrer(crear_expediente(), [
            "PLAN_APROBADO",
            "APTO",
            "EN_DESARROLLO",
            "APROBADO_TUTOR",
            "EN_LECTURA",
            "APROBADO_LECTORES",
            "DEFENSA_PROGRAMADA",
            "GRADUADO",
        ])

        self.assertEqual(expediente.estado, "GRADUADO")
        self.assertTrue(expediente.finalizado)

    def test_camino_feliz_complexivo(self):

        expediente = self.recorrer(
            crear_expediente(modalidad="COMPLEXIVO"),
            [
                "PLAN_APROBADO",
                "APTO",
                "TEORICO_APROBADO",
                "DEFENSA_PROGRAMADA",
                "GRADUADO",
            ],
        )

        self.assertEqual(expediente.estado, "GRADUADO")

    def test_complexivo_aprueba_en_segunda_oportunidad(self):

        expediente = self.recorrer(
            crear_expediente(modalidad="COMPLEXIVO", estado="APTO"),
            ["SEGUNDA_OPORTUNIDAD", "TEORICO_APROBADO"],
        )

        self.assertEqual(expediente.estado, "TEORICO_APROBADO")

    def test_finales_sin_exito_cierran_el_proceso(self):

        casos = [
            ("REGISTRADO", "PIG", "PLAN_NEGADO"),
            ("PLAN_APROBADO", "PIG", "NO_APTO"),
            ("EN_DESARROLLO", "PIG", "CAMBIO_OPCION"),
            ("EN_DESARROLLO", "PIG", "REPROBADO"),
            ("EN_LECTURA", "PIG", "REPROBADO"),
            ("SEGUNDA_OPORTUNIDAD", "COMPLEXIVO", "REPROBADO"),
        ]

        for inicial, modalidad, final in casos:

            with self.subTest(inicial=inicial, final=final):

                expediente = crear_expediente(modalidad, inicial)
                expediente.cambiar_estado(final)

                self.assertTrue(expediente.finalizado)
                self.assertEqual(expediente.color_estado, "danger")

    def test_no_permite_saltar_etapas(self):

        expediente = crear_expediente()

        with self.assertRaises(ValidationError):
            expediente.cambiar_estado("APTO")

        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "REGISTRADO")

    def test_pig_no_usa_estados_del_complexivo(self):

        expediente = crear_expediente(estado="APTO")

        self.assertEqual(
            expediente.transiciones_permitidas(),
            ["EN_DESARROLLO"],
        )

    def test_complexivo_no_usa_estados_del_pig(self):

        expediente = crear_expediente(
            modalidad="COMPLEXIVO",
            estado="APTO",
        )

        self.assertNotIn(
            "EN_DESARROLLO",
            expediente.transiciones_permitidas(),
        )

    def test_cada_cambio_queda_en_el_historial(self):

        expediente = crear_expediente()
        coordinador = User.objects.create(username="coordinador")

        expediente.cambiar_estado(
            "PLAN_APROBADO",
            usuario=coordinador,
            observacion="Plan revisado",
        )

        cambio = HistorialExpediente.objects.get(expediente=expediente)

        self.assertEqual(cambio.estado_anterior, "REGISTRADO")
        self.assertEqual(cambio.estado_nuevo, "PLAN_APROBADO")
        self.assertEqual(cambio.usuario, coordinador)
        self.assertEqual(cambio.observacion, "Plan revisado")
        self.assertIsNotNone(cambio.fecha)


class ServiciosTests(TestCase):

    def test_inscripcion_registra_el_inicio_del_historial(self):

        expediente = crear_expediente()
        convocatoria = Convocatoria.objects.create(
            nombre="Abierta",
            fecha_inicio=date(2000, 1, 1),
            fecha_fin=date(2100, 12, 31),
            activa=True,
        )

        nuevo = services.inscribir_estudiante(
            expediente.estudiante,
            convocatoria,
            "COMPLEXIVO",
        )

        self.assertEqual(nuevo.estado, "REGISTRADO")
        self.assertEqual(
            list(nuevo.historial.values_list("estado_nuevo", flat=True)),
            ["REGISTRADO"],
        )

    def test_no_inscribe_en_convocatoria_cerrada(self):

        expediente = crear_expediente()
        convocatoria = Convocatoria.objects.create(
            nombre="Cerrada",
            fecha_inicio=date(2026, 1, 1),
            fecha_fin=date(2026, 12, 31),
            activa=False,
        )

        with self.assertRaises(ValidationError):
            services.inscribir_estudiante(
                expediente.estudiante,
                convocatoria,
                "PIG",
            )

    def test_resultado_del_plan_exige_tema(self):

        expediente = crear_expediente()

        with self.assertRaises(ValidationError):
            services.registrar_resultado_plan(
                expediente, "  ", True, None
            )

        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "REGISTRADO")

    def test_resultado_del_plan_guarda_tema_y_estado(self):

        expediente = services.registrar_resultado_plan(
            crear_expediente(), "Sistema de titulación", False, None
        )

        self.assertEqual(expediente.tema, "Sistema de titulación")
        self.assertEqual(expediente.estado, "PLAN_NEGADO")

    def test_aptitud_solo_con_plan_aprobado(self):

        expediente = crear_expediente()

        with self.assertRaises(ValidationError):
            services.verificar_aptitud(expediente, TODO_CUMPLIDO, None)

    def test_no_permite_dos_solicitudes_de_tutor(self):

        expediente = crear_expediente(estado="APTO")

        services.proponer_tutor(expediente, None, "")

        with self.assertRaises(ValidationError):
            services.proponer_tutor(expediente, None, "")


class NotificacionesTests(TestCase):

    def test_todos_los_estados_tienen_mensaje(self):

        from titulacion.notificaciones import MENSAJES

        self.assertEqual(
            set(MENSAJES),
            set(dict(Expediente.ESTADOS)),
        )

    def test_cambio_de_etapa_envia_correo_al_estudiante(self):

        from django.core import mail

        expediente = crear_expediente()

        with self.captureOnCommitCallbacks(execute=True):
            services.registrar_resultado_plan(
                expediente, "Sistema de titulación", True, None
            )

        self.assertEqual(len(mail.outbox), 1)

        correo = mail.outbox[0]
        self.assertEqual(correo.to, ["ana@demo.local"])
        self.assertIn("Plan aprobado", correo.subject)
        self.assertIn("Sistema de titulación", correo.body)
        self.assertEqual(correo.alternatives[0][1], "text/html")

        registro = expediente.correos.get()
        self.assertTrue(registro.enviado)
        self.assertEqual(registro.cambio.estado_nuevo, "PLAN_APROBADO")

    def test_cambio_revertido_no_envia_correo(self):

        from django.core import mail

        expediente = crear_expediente()

        with self.captureOnCommitCallbacks(execute=True):
            with self.assertRaises(ValidationError):
                services.registrar_resultado_plan(
                    expediente, "", True, None
                )

        self.assertEqual(len(mail.outbox), 0)
        self.assertFalse(expediente.correos.exists())

    def test_aprobado_por_tutor_alerta_a_titulacion(self):

        from django.contrib.auth.models import Group
        from django.core import mail

        titulacion = User.objects.create(
            username="titulacion",
            email="titulacion@demo.local",
        )
        titulacion.groups.add(Group.objects.create(name="TITULACION"))

        expediente = crear_expediente(estado="EN_DESARROLLO")

        with self.captureOnCommitCallbacks(execute=True):
            services.cambiar_estado(expediente, "APROBADO_TUTOR")

        self.assertEqual(
            mail.outbox[0].to,
            ["ana@demo.local", "titulacion@demo.local"],
        )

    def test_fallo_de_envio_no_detiene_el_proceso(self):

        from unittest import mock

        expediente = crear_expediente()

        with mock.patch(
            "titulacion.notificaciones.EmailMultiAlternatives.send",
            side_effect=OSError("Servidor de correo caído"),
        ):
            with self.captureOnCommitCallbacks(execute=True):
                services.registrar_resultado_plan(
                    expediente, "Tema", True, None
                )

        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "PLAN_APROBADO")

        registro = expediente.correos.get()
        self.assertFalse(registro.enviado)
        self.assertIn("Servidor de correo caído", registro.error)

    def test_estudiante_sin_correo_queda_registrado(self):

        from django.core import mail

        expediente = crear_expediente()
        expediente.estudiante.correo = ""
        expediente.estudiante.save()

        with self.captureOnCommitCallbacks(execute=True):
            services.registrar_resultado_plan(
                expediente, "Tema", False, None
            )

        self.assertEqual(len(mail.outbox), 0)
        self.assertIn(
            "no tiene correo",
            expediente.correos.get().error,
        )



class EtapasUnoYDosTests(TestCase):

    def test_nivel_menor_a_tres_no_puede_inscribirse(self):

        expediente = crear_expediente()
        estudiante = expediente.estudiante
        estudiante.nivel = 2
        estudiante.save()

        convocatoria = Convocatoria.objects.create(
            nombre="Abierta",
            fecha_inicio=date(2000, 1, 1),
            fecha_fin=date(2100, 12, 31),
            activa=True,
        )

        with self.assertRaises(ValidationError):
            services.inscribir_estudiante(estudiante, convocatoria, "PIG")

        self.assertFalse(
            Expediente.objects.filter(convocatoria=convocatoria).exists()
        )

    def test_cumple_todos_los_requisitos_es_apto(self):

        expediente = crear_expediente(estado="PLAN_APROBADO")
        titulacion = User.objects.create(username="titulacion")

        services.verificar_aptitud(
            expediente,
            {**TODO_CUMPLIDO, "horas_practicas": 240, "horas_vinculacion": 96},
            titulacion,
        )

        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "APTO")

        verificacion = expediente.verificacion_aptitud
        self.assertTrue(verificacion.cumple_todo)
        self.assertEqual(verificacion.horas_vinculacion, 96)
        self.assertEqual(verificacion.verificado_por, titulacion)

    def test_falta_un_requisito_es_no_apto_y_queda_detallado(self):

        expediente = crear_expediente(estado="PLAN_APROBADO")

        services.verificar_aptitud(
            expediente,
            {**TODO_CUMPLIDO, "idioma_a2": False},
            None,
            "Le falta el último test de idioma",
        )

        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "NO_APTO")

        cambio = expediente.historial.get()
        self.assertIn("Certificación de idioma nivel A2", cambio.observacion)
        self.assertIn("último test de idioma", cambio.observacion)

    def test_no_apto_sin_observacion_no_guarda_nada(self):

        expediente = crear_expediente(estado="PLAN_APROBADO")

        with self.assertRaises(ValidationError):
            services.verificar_aptitud(
                expediente,
                {**TODO_CUMPLIDO, "sin_deudas": False},
                None,
            )

        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "PLAN_APROBADO")
        self.assertFalse(VerificacionAptitud.objects.exists())
