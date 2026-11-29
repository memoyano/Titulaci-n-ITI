"""Datos incorrectos en los formularios y reglas: el sistema los
rechaza con un mensaje y no guarda nada."""

from datetime import date, timedelta

from django.contrib.auth.models import Group, User
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core.docentes_forms import DocenteForm
from core.forms import (
    ActaGradoForm,
    ConvocatoriaForm,
    RegistroEstudianteForm,
    TribunalForm,
)
from titulacion import services
from titulacion.models import Convocatoria, Estudiante, Expediente


class FormulariosRechazanDatosIncorrectosTests(TestCase):

    def test_convocatoria_con_fechas_invertidas(self):

        formulario = ConvocatoriaForm({
            "nombre": "Prueba",
            "fecha_inicio": "2026-12-10",
            "fecha_fin": "2026-12-01",
        })

        self.assertFalse(formulario.is_valid())
        self.assertIn("fecha_fin", formulario.errors)

    def test_registro_con_celular_nivel_y_correo_invalidos(self):

        formulario = RegistroEstudianteForm({
            "tipo_identificacion": "CEDULA",
            "cedula": "1710034065",
            "nombres": "Ana",
            "apellidos": "Prueba",
            "correo": "no-es-correo",
            "celular": "099-ABC",
            "carrera": "Tecnología Superior en Desarrollo de Software",
            "nivel": "5",
        })

        self.assertFalse(formulario.is_valid())
        for campo in ("correo", "celular", "nivel"):
            self.assertIn(campo, formulario.errors)

    def test_registro_sin_campos_obligatorios(self):

        formulario = RegistroEstudianteForm({})

        self.assertFalse(formulario.is_valid())
        for campo in ("cedula", "nombres", "apellidos", "correo", "carrera", "nivel"):
            self.assertIn(campo, formulario.errors)

    def test_docente_con_usuario_o_correo_repetido(self):

        User.objects.create(username="rpaz", email="rosa@demo.local")

        formulario = DocenteForm({
            "username": "RPAZ",
            "first_name": "Rosa",
            "last_name": "Paz",
            "email": "ROSA@demo.local",
            "carrera": "",
        })

        self.assertFalse(formulario.is_valid())
        self.assertIn("username", formulario.errors)
        self.assertIn("email", formulario.errors)

    def test_notas_fuera_de_rango_en_el_acta(self):

        for nota in ("10.5", "-1", "abc"):
            formulario = ActaGradoForm({"nota_malla": nota, "nota_defensa": "8"})
            self.assertFalse(formulario.is_valid(), nota)

    def test_tribunal_sin_presidente(self):

        formulario = TribunalForm({"fecha_defensa": "2026-12-10"})

        self.assertFalse(formulario.is_valid())
        self.assertIn("presidente", formulario.errors)


class ReglasDeEtapasTests(TestCase):

    def setUp(self):

        self.hoy = timezone.localdate()
        grupo_docente = Group.objects.create(name="TUTOR")

        self.unidad = User.objects.create(username="unidad")
        self.docentes = []
        for nombre in ("d1", "d2", "d3"):
            docente = User.objects.create(username=nombre)
            docente.groups.add(grupo_docente)
            self.docentes.append(docente)

        alumno = User.objects.create(username="alumno")
        estudiante = Estudiante.objects.create(
            usuario=alumno, cedula="1710034065", nombres="Ana",
            apellidos="Prueba", carrera="Tecnología Superior en Desarrollo de Software",
            nivel=4, correo="ana@demo.local",
        )
        convocatoria = Convocatoria.objects.create(
            nombre="C", fecha_inicio=date(2026, 1, 1), fecha_fin=date(2026, 12, 31)
        )
        self.expediente = Expediente.objects.create(
            estudiante=estudiante, convocatoria=convocatoria,
            modalidad="COMPLEXIVO", estado="TEORICO_APROBADO",
        )

    def test_asesor_con_fecha_pasada(self):

        with self.assertRaises(ValidationError):
            services.asignar_asesor(
                self.expediente, self.docentes[0],
                self.hoy - timedelta(days=1), self.unidad,
            )

        self.expediente.refresh_from_db()
        self.assertEqual(self.expediente.estado, "TEORICO_APROBADO")

    def test_asesor_que_no_es_docente(self):

        with self.assertRaises(ValidationError):
            services.asignar_asesor(
                self.expediente, self.unidad,
                self.hoy + timedelta(days=10), self.unidad,
            )

    def test_tribunal_con_fecha_pasada(self):

        self.expediente.estado = "ASESOR_ASIGNADO"
        self.expediente.save()

        with self.assertRaises(ValidationError):
            services.registrar_tribunal(
                self.expediente, self.docentes[:2],
                self.hoy - timedelta(days=1), self.unidad,
            )

        self.assertEqual(self.expediente.tribunal.count(), 0)

    def test_acta_antes_de_la_defensa(self):

        self.expediente.estado = "DEFENSA_PROGRAMADA"
        self.expediente.nota_teorico = 8
        self.expediente.fecha_defensa = self.hoy + timedelta(days=5)
        self.expediente.save()

        with self.assertRaises(ValidationError):
            services.registrar_acta_grado(self.expediente, 9, 9, self.unidad)

        self.expediente.refresh_from_db()
        self.assertEqual(self.expediente.estado, "DEFENSA_PROGRAMADA")

    def test_lectores_repetidos_o_iguales_al_tutor(self):

        self.expediente.modalidad = "PIG"
        self.expediente.estado = "APROBADO_TUTOR"
        self.expediente.save()
        from titulacion.models import AsignacionTutor
        AsignacionTutor.objects.create(
            expediente=self.expediente, tutor_asignado=self.docentes[0],
            estado="ASIGNADO", asignado_por=self.unidad,
            fecha_asignacion=timezone.now(),
        )

        for especialista, metodologico in (
            (self.docentes[1], self.docentes[1]),
            (self.docentes[0], self.docentes[1]),
        ):
            with self.assertRaises(ValidationError):
                services.asignar_lectores(
                    self.expediente, especialista, metodologico, self.unidad
                )

        self.expediente.refresh_from_db()
        self.assertEqual(self.expediente.estado, "APROBADO_TUTOR")


class CambioDeClaveTests(TestCase):

    def setUp(self):

        self.usuario = User.objects.create_user("persona", password="ClaveActual2026!")
        self.client.force_login(self.usuario)

    def test_contrasena_actual_incorrecta_o_nuevas_distintas(self):

        for datos in (
            {"old_password": "otra", "new_password1": "Nueva2026!x", "new_password2": "Nueva2026!x"},
            {"old_password": "ClaveActual2026!", "new_password1": "Nueva2026!x", "new_password2": "Distinta2026!"},
            {"old_password": "ClaveActual2026!", "new_password1": "123", "new_password2": "123"},
        ):
            respuesta = self.client.post(reverse("cambiar_clave"), datos)
            self.assertEqual(respuesta.status_code, 200)

        self.usuario.refresh_from_db()
        self.assertTrue(self.usuario.check_password("ClaveActual2026!"))


class AccionesPorRolTests(TestCase):
    """Un rol no puede enviar acciones de otro rol aunque escriba
    la dirección a mano."""

    def test_estudiante_no_puede_enviar_acciones_del_personal(self):

        alumno = User.objects.create(username="alumno")
        alumno.groups.add(Group.objects.create(name="ESTUDIANTE"))
        self.client.force_login(alumno)

        for nombre in ("crear_convocatoria", "crear_docente"):
            self.assertEqual(self.client.post(reverse(nombre), {}).status_code, 403)

        self.assertEqual(Convocatoria.objects.count(), 0)
