from datetime import date

from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse

from titulacion.models import (
    AsignacionTutor,
    Convocatoria,
    Estudiante,
    Expediente,
    PerfilDocente,
)


class FlujoExpedienteVistasTests(TestCase):

    def setUp(self):

        self.titulacion = User.objects.create(username="titulacion")
        self.titulacion.groups.add(
            Group.objects.create(name="TITULACION")
        )

        self.tutor = User.objects.create(username="tutor")
        self.tutor.groups.add(Group.objects.create(name="TUTOR"))
        PerfilDocente.objects.create(usuario=self.tutor)

        alumno = User.objects.create(username="alumno")

        estudiante = Estudiante.objects.create(
            usuario=alumno,
            cedula="0900000001",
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

        self.expediente = Expediente.objects.create(
            estudiante=estudiante,
            convocatoria=convocatoria,
            modalidad="PIG",
            estado="APTO",
        )

        self.client.force_login(self.titulacion)

    def test_asignar_tutor_pasa_expediente_a_desarrollo(self):

        respuesta = self.client.post(
            reverse("asignar_tutor", args=[self.expediente.id]),
            {"tutor_asignado": self.tutor.id, "justificacion": ""},
        )

        self.assertRedirects(respuesta, reverse("bandeja_tutores"))

        self.expediente.refresh_from_db()
        self.assertEqual(self.expediente.estado, "EN_DESARROLLO")
        self.assertEqual(
            self.expediente.asignacion_tutor.estado,
            "ASIGNADO",
        )

        cambio = self.expediente.historial.get()
        self.assertEqual(cambio.usuario, self.titulacion)
        self.assertIn("Tutor asignado", cambio.observacion)

    def test_coordinador_registra_resultado_del_plan(self):

        coordinador = User.objects.create(username="coordinador")
        coordinador.groups.add(Group.objects.create(name="COORDINADOR"))
        self.client.force_login(coordinador)

        self.expediente.estado = "REGISTRADO"
        self.expediente.save()

        respuesta = self.client.post(
            reverse(
                "registrar_resultado_plan",
                args=[self.expediente.id],
            ),
            {
                "tema": "Sistema web de titulación",
                "resultado": "PLAN_APROBADO",
                "observacion": "",
            },
        )

        self.assertRedirects(
            respuesta,
            reverse("detalle_expediente", args=[self.expediente.id]),
        )

        self.expediente.refresh_from_db()
        self.assertEqual(self.expediente.estado, "PLAN_APROBADO")
        self.assertEqual(self.expediente.tema, "Sistema web de titulación")

    def test_titulacion_no_registra_resultado_del_plan(self):

        self.expediente.estado = "REGISTRADO"
        self.expediente.save()

        respuesta = self.client.get(
            reverse(
                "registrar_resultado_plan",
                args=[self.expediente.id],
            )
        )

        self.assertEqual(respuesta.status_code, 403)

    def test_no_apto_exige_observacion(self):

        self.expediente.estado = "PLAN_APROBADO"
        self.expediente.save()

        respuesta = self.client.post(
            reverse("verificar_aptitud", args=[self.expediente.id]),
            {
                "malla_cumplida": "on",
                "practicas_cumplidas": "on",
                "vinculacion_cumplida": "on",
                "sin_deudas": "on",
                "observaciones": "",
            },
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertTrue(
            respuesta.context["formulario"].errors.get("observaciones")
        )

        self.expediente.refresh_from_db()
        self.assertEqual(self.expediente.estado, "PLAN_APROBADO")

    def test_verificar_aptitud_declara_apto(self):

        self.expediente.estado = "PLAN_APROBADO"
        self.expediente.save()

        respuesta = self.client.post(
            reverse("verificar_aptitud", args=[self.expediente.id]),
            {
                "malla_cumplida": "on",
                "practicas_cumplidas": "on",
                "horas_practicas": "240",
                "vinculacion_cumplida": "on",
                "horas_vinculacion": "96",
                "idioma_a2": "on",
                "sin_deudas": "on",
                "observaciones": "Cumple todo",
            },
        )

        self.assertRedirects(
            respuesta,
            reverse("detalle_expediente", args=[self.expediente.id]),
        )

        self.expediente.refresh_from_db()
        self.assertEqual(self.expediente.estado, "APTO")

    def test_estudiante_de_segundo_nivel_ve_aviso_y_no_formulario(self):

        estudiante = self.expediente.estudiante
        estudiante.nivel = 2
        estudiante.save()
        estudiante.usuario.groups.add(
            Group.objects.create(name="ESTUDIANTE")
        )
        self.client.force_login(estudiante.usuario)

        respuesta = self.client.get(reverse("inscribir_estudiante"))

        self.assertContains(respuesta, "tercer nivel")
        self.assertNotContains(respuesta, "Confirmar inscripción")

    def test_detalle_muestra_historial(self):

        self.expediente.estado = "PLAN_APROBADO"
        self.expediente.save()
        self.expediente.cambiar_estado(
            "APTO",
            usuario=self.titulacion,
            observacion="Cumple requisitos",
        )

        respuesta = self.client.get(
            reverse("detalle_expediente", args=[self.expediente.id])
        )

        self.assertContains(respuesta, "Historial del proceso")
        self.assertContains(respuesta, "Cumple requisitos")


class PermisosTests(TestCase):

    def crear_usuario(self, username, *roles):

        usuario = User.objects.create(username=username)

        for rol in roles:
            grupo, _ = Group.objects.get_or_create(name=rol)
            usuario.groups.add(grupo)

        return usuario

    def test_rol_con_varios_grupos_usa_prioridad(self):

        from core.permisos import obtener_rol

        usuario = self.crear_usuario("docente", "TUTOR", "COORDINADOR")

        self.assertEqual(obtener_rol(usuario), "COORDINADOR")

    def test_superusuario_no_es_estudiante(self):

        from core.permisos import es_estudiante

        usuario = self.crear_usuario("admin", "ESTUDIANTE")
        usuario.is_superuser = True

        self.assertFalse(es_estudiante(usuario))

    def test_acceso_por_rol_a_cada_seccion(self):

        # (rol, nombre de la URL, ¿puede entrar?)
        casos = [
            ("ESTUDIANTE", "estudiantes", False),
            ("ESTUDIANTE", "docentes", False),
            ("ESTUDIANTE", "bandeja_tutores", False),
            ("ESTUDIANTE", "expedientes", True),
            ("SECRETARIA", "estudiantes", True),
            ("SECRETARIA", "crear_convocatoria", False),
            ("COORDINADOR", "bandeja_tutores", False),
            ("TITULACION", "docentes", True),
            ("TITULACION", "bandeja_tutores", True),
            ("TITULACION", "crear_convocatoria", True),
            ("TUTOR", "mis_tutorias", True),
            ("TUTOR", "expedientes", False),
        ]

        for rol, url, permitido in casos:

            with self.subTest(rol=rol, url=url):

                usuario = self.crear_usuario(f"{rol}_{url}", rol)
                self.client.force_login(usuario)

                respuesta = self.client.get(reverse(url))

                self.assertEqual(
                    respuesta.status_code,
                    200 if permitido else 403,
                )

    def test_menu_muestra_solo_secciones_permitidas(self):

        usuario = self.crear_usuario("secretaria", "SECRETARIA")
        self.client.force_login(usuario)

        respuesta = self.client.get(reverse("dashboard"))

        self.assertContains(respuesta, reverse("estudiantes"))
        self.assertNotContains(respuesta, reverse("bandeja_tutores"))
        self.assertNotContains(respuesta, reverse("docentes"))


class PrepararDemoTests(TestCase):

    def test_prepara_datos_y_se_puede_repetir(self):

        from io import StringIO

        from django.core import mail
        from django.core.management import call_command

        from titulacion.models import CorreoEnviado

        for _ in range(2):
            with self.captureOnCommitCallbacks(execute=True):
                call_command(
                    "preparar_demo",
                    correo="demo@gmail.com",
                    stdout=StringIO(),
                )

        convocatoria = Convocatoria.objects.get(
            nombre="Convocatoria DEMO 2026-2027"
        )
        self.assertTrue(convocatoria.activa)

        estados = dict(
            Expediente.objects.filter(
                convocatoria=convocatoria
            ).values_list("estudiante__usuario__username", "estado")
        )

        self.assertEqual(estados, {
            "demo_registrado": "REGISTRADO",
            "demo_plan": "PLAN_APROBADO",
            "demo_apto": "APTO",
            "demo_desarrollo": "EN_DESARROLLO",
            "demo_complexivo": "APTO",
        })

        self.assertEqual(
            Estudiante.objects.get(usuario__username="demo_nivel2").nivel,
            2,
        )
        self.assertEqual(
            Estudiante.objects.get(usuario__username="demo_nuevo").correo,
            "demo+nuevo@gmail.com",
        )

        # Preparar la demo no envía correos.
        self.assertEqual(len(mail.outbox), 0)
        self.assertFalse(CorreoEnviado.objects.exists())
