from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from titulacion import services
from titulacion.models import (
    ActaFirmada,
    Convocatoria,
    Estudiante,
    Expediente,
    HistorialExpediente,
    VerificacionAptitud,
)


def crear_expediente(modalidad="PIG", estado="OPCION_SELECCIONADA"):

    numero = Estudiante.objects.count() + 1

    usuario = User.objects.create(username=f"alumno{numero}")

    estudiante = Estudiante.objects.create(
        usuario=usuario,
        cedula=f"{numero:010d}",
        nombres="Ana",
        apellidos="Morales",
        carrera="Tecnología Superior en Desarrollo de Software",
        nivel=4,
        correo="ana@demo.local",
    )

    convocatoria = Convocatoria.objects.create(
        nombre="Convocatoria de prueba",
        fecha_inicio=date(2026, 1, 1),
        fecha_fin=date(2026, 12, 31),
    )

    expediente = Expediente.objects.create(
        estudiante=estudiante,
        convocatoria=convocatoria,
        modalidad=modalidad,
        estado=estado,
    )

    # Desde PLAN_APROBADO el estudiante ya subió su acta firmada.
    if estado != "OPCION_SELECCIONADA":
        con_acta_seleccion(expediente)

    return expediente


def con_acta_seleccion(expediente):

    return ActaFirmada.objects.create(
        expediente=expediente,
        tipo=ActaFirmada.SELECCION,
        archivo=f"actas_firmadas/{expediente.id}/seleccion_prueba.pdf",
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
            "IDONEO",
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
                "IDONEO",
                "TEORICO_APROBADO",
                "ASESOR_ASIGNADO",
                "DEFENSA_PROGRAMADA",
                "GRADUADO",
            ],
        )

        self.assertEqual(expediente.estado, "GRADUADO")

    def test_complexivo_aprueba_en_segunda_oportunidad(self):

        expediente = self.recorrer(
            crear_expediente(modalidad="COMPLEXIVO", estado="IDONEO"),
            ["SEGUNDA_OPORTUNIDAD", "TEORICO_APROBADO"],
        )

        self.assertEqual(expediente.estado, "TEORICO_APROBADO")

    def test_finales_sin_exito_cierran_el_proceso(self):

        casos = [
            ("PLAN_APROBADO", "PIG", "NO_IDONEO"),
            ("PRORROGA_2", "PIG", "REPROBADO"),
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
            expediente.cambiar_estado("IDONEO")

        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "OPCION_SELECCIONADA")

    def test_pig_no_usa_estados_del_complexivo(self):

        expediente = crear_expediente(estado="IDONEO")

        self.assertEqual(
            expediente.transiciones_permitidas(),
            ["EN_DESARROLLO"],
        )

    def test_complexivo_no_usa_estados_del_pig(self):

        expediente = crear_expediente(
            modalidad="COMPLEXIVO",
            estado="IDONEO",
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

        self.assertEqual(cambio.estado_anterior, "OPCION_SELECCIONADA")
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

        self.assertEqual(nuevo.estado, "OPCION_SELECCIONADA")
        self.assertEqual(
            list(nuevo.historial.values_list("estado_nuevo", flat=True)),
            ["OPCION_SELECCIONADA"],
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

    def test_pig_se_inscribe_con_su_plan_aprobado(self):

        expediente = crear_expediente()
        convocatoria = Convocatoria.objects.create(
            nombre="Abierta PIG",
            fecha_inicio=date(2000, 1, 1),
            fecha_fin=date(2100, 12, 31),
            activa=True,
        )

        nuevo = services.inscribir_estudiante(
            expediente.estudiante,
            convocatoria,
            "PIG",
            "  App de prácticas  ",
        )

        self.assertEqual(nuevo.estado, "PLAN_APROBADO")
        self.assertEqual(nuevo.tema, "App de prácticas")
        self.assertEqual(
            list(nuevo.historial.order_by("id").values_list(
                "estado_nuevo", "observacion"
            )),
            [
                ("OPCION_SELECCIONADA", "Selección de la opción de titulación."),
                ("PLAN_APROBADO", services.OBSERVACION_PLAN_PIG),
            ],
        )

    def test_pig_sin_tema_no_se_inscribe(self):

        expediente = crear_expediente()
        convocatoria = Convocatoria.objects.create(
            nombre="Abierta PIG",
            fecha_inicio=date(2000, 1, 1),
            fecha_fin=date(2100, 12, 31),
            activa=True,
        )

        with self.assertRaises(ValidationError):
            services.inscribir_estudiante(
                expediente.estudiante, convocatoria, "PIG", "   "
            )

        self.assertEqual(
            Expediente.objects.filter(
                estudiante=expediente.estudiante
            ).count(),
            1,
        )

    def test_el_plan_no_se_puede_negar(self):

        self.assertNotIn("PLAN_NEGADO", dict(Expediente.ESTADOS))
        self.assertEqual(
            Expediente.TRANSICIONES["OPCION_SELECCIONADA"],
            ["PLAN_APROBADO"],
        )

    def test_registrar_tema_exige_tema(self):

        expediente = crear_expediente(modalidad="COMPLEXIVO")

        with self.assertRaises(ValidationError):
            services.registrar_tema(expediente, "  ", None)

        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "OPCION_SELECCIONADA")

    def test_tema_del_complexivo_deja_el_plan_aprobado(self):

        expediente = services.registrar_tema(
            crear_expediente(modalidad="COMPLEXIVO"),
            "Caso práctico de redes",
            None,
        )

        self.assertEqual(expediente.tema, "Caso práctico de redes")
        self.assertEqual(expediente.estado, "PLAN_APROBADO")

    def test_corregir_tema_no_cambia_el_estado(self):

        expediente = crear_expediente(estado="IDONEO")
        expediente.tema = "Sitema web"
        expediente.save()
        historial = expediente.historial.count()

        services.registrar_tema(expediente, "Sistema web", None)

        expediente.refresh_from_db()
        self.assertEqual(expediente.tema, "Sistema web")
        self.assertEqual(expediente.estado, "IDONEO")
        self.assertEqual(expediente.historial.count(), historial)
        self.assertIn("Antes: «Sitema web»", expediente.observaciones)

    def test_no_se_corrige_tema_de_proceso_terminado(self):

        expediente = crear_expediente(estado="GRADUADO")
        expediente.tema = "Tema final"
        expediente.save()

        with self.assertRaises(ValidationError):
            services.registrar_tema(expediente, "Otro", None)

        expediente.refresh_from_db()
        self.assertEqual(expediente.tema, "Tema final")

    def test_idoneidad_solo_con_plan_aprobado(self):

        expediente = crear_expediente()

        with self.assertRaises(ValidationError):
            services.declarar_idoneidad(expediente, TODO_CUMPLIDO, None)

    def test_no_permite_dos_solicitudes_de_tutor(self):

        expediente = crear_expediente(estado="IDONEO")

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
            services.registrar_tema(
                expediente, "Sistema de titulación", None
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
                services.registrar_tema(
                    expediente, "", None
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
                services.registrar_tema(
                    expediente, "Tema", None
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
            services.registrar_tema(
                expediente, "Tema", None
            )

        self.assertEqual(len(mail.outbox), 0)
        self.assertIn(
            "no tiene correo",
            expediente.correos.get().error,
        )



class EtapasSeleccionEIdoneidadTests(TestCase):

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

    def test_cumple_todos_los_requisitos_es_idoneo(self):

        expediente = crear_expediente(estado="PLAN_APROBADO")
        titulacion = User.objects.create(username="titulacion")

        services.declarar_idoneidad(
            expediente,
            {**TODO_CUMPLIDO, "horas_practicas": 240, "horas_vinculacion": 96},
            titulacion,
        )

        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "IDONEO")

        verificacion = expediente.verificacion_aptitud
        self.assertTrue(verificacion.cumple_todo)
        self.assertEqual(verificacion.horas_vinculacion, 96)
        self.assertEqual(verificacion.verificado_por, titulacion)

    def test_falta_un_requisito_es_no_idoneo_y_queda_detallado(self):

        expediente = crear_expediente(estado="PLAN_APROBADO")

        services.declarar_idoneidad(
            expediente,
            {**TODO_CUMPLIDO, "idioma_a2": False},
            None,
            "Le falta el último test de idioma",
        )

        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "NO_IDONEO")

        cambio = expediente.historial.get()
        self.assertIn("Certificación de idioma nivel A2", cambio.observacion)
        self.assertIn("último test de idioma", cambio.observacion)

    def test_no_idoneo_sin_observacion_no_guarda_nada(self):

        expediente = crear_expediente(estado="PLAN_APROBADO")

        with self.assertRaises(ValidationError):
            services.declarar_idoneidad(
                expediente,
                {**TODO_CUMPLIDO, "sin_deudas": False},
                None,
            )

        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "PLAN_APROBADO")
        self.assertFalse(VerificacionAptitud.objects.exists())


def crear_docente(username):

    docente = User.objects.create(username=username)
    docente.groups.add(Group.objects.get_or_create(name="TUTOR")[0])

    return docente


class EtapasFlujoV2Tests(TestCase):
    """Etapas 5 a 8 del diagrama de flujo v2."""

    def setUp(self):

        self.unidad = User.objects.create(username="unidad")
        self.manana = timezone.localdate() + timedelta(days=1)

    # --- Complexivo ---

    def test_teorico_reprobado_habilita_segunda_oportunidad(self):

        expediente = crear_expediente("COMPLEXIVO", "IDONEO")

        services.registrar_nota_teorico(expediente, "6.5", self.unidad)
        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "SEGUNDA_OPORTUNIDAD")

        services.registrar_nota_teorico(expediente, "8", self.unidad)
        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "TEORICO_APROBADO")
        self.assertEqual(expediente.nota_teorico, Decimal("8.00"))

    def test_reprueba_las_dos_oportunidades_del_teorico(self):

        expediente = crear_expediente("COMPLEXIVO", "SEGUNDA_OPORTUNIDAD")

        services.registrar_nota_teorico(expediente, 5, self.unidad)

        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "REPROBADO")

    def test_nota_fuera_de_rango_no_se_guarda(self):

        expediente = crear_expediente("COMPLEXIVO", "IDONEO")

        with self.assertRaises(ValidationError):
            services.registrar_nota_teorico(expediente, 11, self.unidad)

        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "IDONEO")

    def test_camino_complexivo_con_servicios_hasta_el_acta(self):

        expediente = crear_expediente("COMPLEXIVO", "TEORICO_APROBADO")
        expediente.nota_teorico = Decimal("8.00")
        expediente.save()

        asesor = crear_docente("asesor")
        services.asignar_asesor(expediente, asesor, self.manana, self.unidad)

        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "ASESOR_ASIGNADO")
        self.assertEqual(expediente.asesor, asesor)

        tribunal = [crear_docente("presidente"), crear_docente("vocal")]
        services.registrar_tribunal(
            expediente, tribunal, timezone.localdate(), self.unidad
        )

        acta = services.registrar_acta_grado(expediente, "9", "8.5", None)

        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "GRADUADO")
        # Promedio de malla (9), teórico (8) y práctico (8.5).
        self.assertEqual(acta.nota_trabajo, Decimal("8.00"))
        self.assertEqual(acta.nota_grado, Decimal("8.50"))

    # --- PIG: plazos y prórrogas ---

    def test_prorrogas_corren_desde_la_fecha_vigente(self):

        expediente = crear_expediente("PIG", "EN_DESARROLLO")
        expediente.fecha_limite = date(2026, 12, 31)
        expediente.save()

        sugerida = services.fecha_prorroga_sugerida(expediente)
        self.assertEqual(sugerida, date(2027, 3, 31))

        services.registrar_prorroga(expediente, sugerida, self.unidad)
        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "PRORROGA_1")

        self.assertEqual(
            services.fecha_prorroga_sugerida(expediente), date(2027, 6, 30)
        )
        services.registrar_prorroga(expediente, date(2027, 6, 30), self.unidad)
        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "PRORROGA_2")
        self.assertEqual(expediente.fecha_limite, date(2027, 6, 30))

        with self.assertRaises(ValidationError):
            services.registrar_prorroga(expediente, date(2027, 9, 30), self.unidad)

    def test_prorroga_debe_ser_posterior_a_la_fecha_vigente(self):

        expediente = crear_expediente("PIG", "EN_DESARROLLO")
        expediente.fecha_limite = date(2026, 12, 31)
        expediente.save()

        with self.assertRaises(ValidationError):
            services.registrar_prorroga(expediente, date(2026, 12, 1), self.unidad)

    def test_sin_prorrogas_la_unidad_registra_reprobado(self):

        expediente = crear_expediente("PIG", "PRORROGA_2")

        services.reprobar_por_plazo(expediente, self.unidad)

        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "REPROBADO")
        self.assertEqual(
            expediente.historial.get().observacion,
            services.OBSERVACION_SIN_PRORROGAS,
        )

    def test_no_reprueba_por_plazo_si_quedan_prorrogas(self):

        expediente = crear_expediente("PIG", "PRORROGA_1")

        with self.assertRaises(ValidationError):
            services.reprobar_por_plazo(expediente, self.unidad)

    def test_sumar_meses_ajusta_fin_de_mes(self):

        self.assertEqual(services.sumar_meses(date(2026, 11, 30), 3), date(2027, 2, 28))
        self.assertEqual(services.sumar_meses(date(2026, 8, 31), 6), date(2027, 2, 28))

    # --- PIG: calificaciones ---

    def test_tutor_no_califica_con_la_fecha_vencida(self):

        expediente = crear_expediente("PIG", "EN_DESARROLLO")
        expediente.fecha_limite = timezone.localdate() - timedelta(days=1)
        expediente.save()

        with self.assertRaises(ValidationError):
            services.registrar_nota_tutor(expediente, 9, None)

    def test_camino_pig_con_servicios_hasta_el_acta(self):

        expediente = crear_expediente("PIG", "PRORROGA_1")
        expediente.fecha_limite = self.manana
        expediente.save()

        services.registrar_nota_tutor(expediente, "9", None)
        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "APROBADO_TUTOR")

        especialista = crear_docente("especialista")
        metodologico = crear_docente("metodologico")

        with self.assertRaises(ValidationError):
            services.asignar_lectores(
                expediente, especialista, especialista, self.unidad
            )

        services.asignar_lectores(
            expediente, especialista, metodologico, self.unidad
        )

        services.registrar_nota_lector(expediente, "8", especialista)
        expediente.refresh_from_db()
        # Falta la nota del otro lector: sigue en lectura.
        self.assertEqual(expediente.estado, "EN_LECTURA")

        with self.assertRaises(ValidationError):
            services.registrar_nota_lector(expediente, "8", self.unidad)

        services.registrar_nota_lector(expediente, "7", metodologico)
        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "APROBADO_LECTORES")

        services.registrar_tribunal(
            expediente, [crear_docente("presidente")], self.manana, self.unidad
        )

        # El acta se registra en la fecha de defensa, no antes.
        with self.assertRaises(ValidationError):
            services.registrar_acta_grado(expediente, "8", "9", None)

        expediente.refresh_from_db()
        expediente.fecha_defensa = timezone.localdate()
        expediente.save(update_fields=["fecha_defensa"])

        acta = services.registrar_acta_grado(expediente, "8", "10", None)

        # Promedio de malla (8), tutor (9) y defensa (10).
        self.assertEqual(acta.nota_grado, Decimal("9.00"))

    def test_un_lector_reprueba_y_el_proceso_termina(self):

        expediente = crear_expediente("PIG", "EN_LECTURA")
        expediente.lector_especialista = crear_docente("especialista")
        expediente.lector_metodologico = crear_docente("metodologico")
        expediente.save()

        services.registrar_nota_lector(expediente, "9", expediente.lector_especialista)
        services.registrar_nota_lector(expediente, "6.99", expediente.lector_metodologico)

        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "REPROBADO")


# ==========================================
# ACTAS FIRMADAS
# ==========================================

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings

from titulacion.models import ActaGrado
from titulacion.pdf_simple import pdf_de_texto


def pdf_subido(nombre="acta.pdf", contenido=None):
    return SimpleUploadedFile(
        nombre,
        contenido if contenido is not None else pdf_de_texto(["Acta firmada"]),
        content_type="application/pdf",
    )


class ActasFirmadasServiciosTests(TestCase):

    def test_sin_acta_de_seleccion_no_se_declara_idoneidad(self):

        expediente = crear_expediente()
        expediente.estado = "PLAN_APROBADO"
        expediente.save()

        with self.assertRaisesMessage(ValidationError, "acta de selección firmada"):
            services.declarar_idoneidad(expediente, TODO_CUMPLIDO, None)

        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "PLAN_APROBADO")

    def test_subir_acta_de_seleccion_y_reemplazarla(self):

        expediente = crear_expediente()

        primera = services.subir_acta_firmada(
            expediente, ActaFirmada.SELECCION, pdf_subido("v1.pdf"), None
        )
        segunda = services.subir_acta_firmada(
            expediente, ActaFirmada.SELECCION, pdf_subido("v2.pdf"), None
        )

        self.assertEqual(expediente.actas_firmadas.count(), 2)
        self.assertEqual(expediente.acta_firmada(ActaFirmada.SELECCION), segunda)
        self.assertNotEqual(primera.archivo.name, "")
        self.assertTrue(segunda.archivo.name.endswith(".pdf"))
        self.assertEqual(segunda.nombre_original, "v2.pdf")

    def test_solo_acepta_pdf(self):

        expediente = crear_expediente()

        for archivo in (
            pdf_subido("foto.jpg"),
            pdf_subido("falso.pdf", b"no soy un pdf"),
        ):
            with self.assertRaises(ValidationError):
                services.subir_acta_firmada(
                    expediente, ActaFirmada.SELECCION, archivo, None
                )

        self.assertFalse(expediente.actas_firmadas.exists())

    @override_settings(ACTA_FIRMADA_MAXIMO_MB=0)
    def test_rechaza_archivo_mas_grande_que_el_maximo(self):

        expediente = crear_expediente()

        with self.assertRaisesMessage(ValidationError, "máximo"):
            services.subir_acta_firmada(
                expediente, ActaFirmada.SELECCION, pdf_subido(), None
            )

    def test_acta_de_seleccion_no_se_cambia_despues_de_la_idoneidad(self):

        expediente = crear_expediente(estado="IDONEO")

        with self.assertRaises(ValidationError):
            services.subir_acta_firmada(
                expediente, ActaFirmada.SELECCION, pdf_subido(), None
            )

    def test_acta_de_grado_solo_con_el_acta_registrada(self):

        expediente = crear_expediente(estado="DEFENSA_PROGRAMADA")

        with self.assertRaises(ValidationError):
            services.subir_acta_firmada(
                expediente, ActaFirmada.GRADO, pdf_subido(), None
            )

        expediente.estado = "GRADUADO"
        expediente.save()
        ActaGrado.objects.create(
            expediente=expediente, nota_malla=9, nota_trabajo=9,
            nota_defensa=9, nota_grado=9,
        )

        acta = services.subir_acta_firmada(
            expediente, ActaFirmada.GRADO, pdf_subido(), None
        )
        self.assertEqual(expediente.acta_firmada(ActaFirmada.GRADO), acta)
