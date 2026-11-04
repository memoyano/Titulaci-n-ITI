from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.core import mail
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from titulacion import services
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
            carrera="Tecnología Superior en Desarrollo de Software",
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
            estado="IDONEO",
        )

        self.client.force_login(self.titulacion)

    def test_asignar_tutor_pasa_expediente_a_desarrollo(self):

        respuesta = self.client.post(
            reverse("asignar_tutor", args=[self.expediente.id]),
            {
                "tutor_asignado": self.tutor.id,
                "fecha_limite": "2099-06-30",
                "justificacion": "",
            },
        )

        self.assertRedirects(respuesta, reverse("bandeja_tutores"))

        self.expediente.refresh_from_db()
        self.assertEqual(self.expediente.estado, "EN_DESARROLLO")
        self.assertEqual(self.expediente.fecha_limite, date(2099, 6, 30))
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

        self.expediente.estado = "OPCION_SELECCIONADA"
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

        self.expediente.estado = "OPCION_SELECCIONADA"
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

    def test_declarar_idoneidad_marca_idoneo(self):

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
        self.assertEqual(self.expediente.estado, "IDONEO")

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
            "IDONEO",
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
            "demo_registrado": "OPCION_SELECCIONADA",
            "demo_plan": "PLAN_APROBADO",
            "demo_apto": "IDONEO",
            "demo_desarrollo": "EN_DESARROLLO",
            "demo_complexivo": "IDONEO",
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


class EtapasVistasTests(TestCase):
    """Pantallas de las etapas 5 a 8."""

    def setUp(self):

        self.unidad = User.objects.create(username="unidad")
        self.unidad.groups.add(Group.objects.create(name="TITULACION"))

        self.grupo_docentes = Group.objects.create(name="TUTOR")
        self.tutor = self.crear_docente("tutor")
        self.otro_docente = self.crear_docente("otro")

        estudiante = Estudiante.objects.create(
            usuario=User.objects.create(username="alumno"),
            cedula="0900000009",
            nombres="Ana",
            apellidos="Morales",
            carrera="Tecnología Superior en Desarrollo de Software",
            nivel=4,
            correo="ana@demo.local",
        )

        self.convocatoria = Convocatoria.objects.create(
            nombre="Convocatoria de prueba",
            fecha_inicio=date(2026, 1, 1),
            fecha_fin=date(2026, 12, 31),
        )

        self.estudiante = estudiante

    def crear_docente(self, username):

        docente = User.objects.create(username=username)
        docente.groups.add(self.grupo_docentes)
        PerfilDocente.objects.create(usuario=docente)

        return docente

    def crear_expediente(self, modalidad, estado, **campos):

        return Expediente.objects.create(
            estudiante=self.estudiante,
            convocatoria=self.convocatoria,
            modalidad=modalidad,
            estado=estado,
            **campos,
        )

    def url(self, expediente, slug):
        return reverse("registrar_etapa", args=[expediente.id, slug])

    def test_unidad_registra_nota_del_teorico(self):

        expediente = self.crear_expediente("COMPLEXIVO", "IDONEO")
        self.client.force_login(self.unidad)

        detalle = self.client.get(
            reverse("detalle_expediente", args=[expediente.id])
        )
        self.assertContains(detalle, self.url(expediente, "nota-teorico"))

        respuesta = self.client.post(
            self.url(expediente, "nota-teorico"), {"nota": "8.25"}
        )

        self.assertRedirects(
            respuesta, reverse("detalle_expediente", args=[expediente.id])
        )
        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "TEORICO_APROBADO")

    def test_nota_invalida_muestra_el_error_sin_guardar(self):

        expediente = self.crear_expediente("COMPLEXIVO", "IDONEO")
        self.client.force_login(self.unidad)

        respuesta = self.client.post(
            self.url(expediente, "nota-teorico"), {"nota": "12"}
        )

        self.assertEqual(respuesta.status_code, 200)
        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "IDONEO")

    def test_prorroga_propone_tres_meses_desde_la_fecha_vigente(self):

        expediente = self.crear_expediente(
            "PIG", "EN_DESARROLLO", fecha_limite=date(2026, 12, 31)
        )
        self.client.force_login(self.unidad)

        respuesta = self.client.get(self.url(expediente, "prorroga"))

        self.assertContains(respuesta, 'value="2027-03-31"')

    def test_solo_el_tutor_asignado_califica(self):

        expediente = self.crear_expediente(
            "PIG",
            "EN_DESARROLLO",
            fecha_limite=timezone.localdate() + timedelta(days=30),
        )
        AsignacionTutor.objects.create(
            expediente=expediente,
            tutor_asignado=self.tutor,
            asignado_por=self.unidad,
            fecha_asignacion=timezone.now(),
            estado="ASIGNADO",
        )

        self.client.force_login(self.otro_docente)
        self.assertEqual(
            self.client.get(self.url(expediente, "nota-tutor")).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(
                reverse("detalle_expediente", args=[expediente.id])
            ).status_code,
            403,
        )

        self.client.force_login(self.tutor)
        mis_expedientes = self.client.get(reverse("mis_tutorias"))
        self.assertContains(mis_expedientes, self.url(expediente, "nota-tutor"))

        self.client.post(self.url(expediente, "nota-tutor"), {"nota": "9"})

        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "APROBADO_TUTOR")

    def test_lector_ve_el_expediente_y_registra_su_nota(self):

        especialista = self.crear_docente("especialista")
        expediente = self.crear_expediente(
            "PIG",
            "EN_LECTURA",
            lector_especialista=especialista,
            lector_metodologico=self.otro_docente,
        )

        self.client.force_login(especialista)

        detalle = self.client.get(
            reverse("detalle_expediente", args=[expediente.id])
        )
        self.assertContains(detalle, self.url(expediente, "nota-lector"))

        self.client.post(self.url(expediente, "nota-lector"), {"nota": "8"})

        expediente.refresh_from_db()
        self.assertEqual(expediente.nota_lector_especialista, Decimal("8.00"))

        # Ya registró su nota: la acción desaparece.
        detalle = self.client.get(
            reverse("detalle_expediente", args=[expediente.id])
        )
        self.assertNotContains(detalle, self.url(expediente, "nota-lector"))

    def test_tribunal_no_repite_docentes(self):

        expediente = self.crear_expediente("COMPLEXIVO", "ASESOR_ASIGNADO")
        self.client.force_login(self.unidad)

        respuesta = self.client.post(self.url(expediente, "tribunal"), {
            "presidente": self.tutor.id,
            "vocal_1": self.tutor.id,
            "fecha_defensa": "2099-01-15",
        })

        self.assertEqual(respuesta.status_code, 200)
        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "ASESOR_ASIGNADO")

        self.client.post(self.url(expediente, "tribunal"), {
            "presidente": self.tutor.id,
            "vocal_1": self.otro_docente.id,
            "fecha_defensa": "2099-01-15",
        })

        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "DEFENSA_PROGRAMADA")
        self.assertEqual(expediente.tribunal.count(), 2)

    def test_secretaria_registra_el_acta(self):

        secretaria = User.objects.create(username="secretaria")
        secretaria.groups.add(Group.objects.create(name="SECRETARIA"))

        expediente = self.crear_expediente(
            "COMPLEXIVO",
            "DEFENSA_PROGRAMADA",
            nota_teorico=Decimal("8"),
            fecha_defensa=timezone.localdate(),
        )

        self.client.force_login(self.unidad)
        self.assertEqual(
            self.client.get(self.url(expediente, "acta")).status_code, 403
        )

        self.client.force_login(secretaria)
        formulario = self.client.get(self.url(expediente, "acta"))
        self.assertContains(formulario, "Nota del componente práctico")

        self.client.post(self.url(expediente, "acta"), {
            "nota_malla": "9",
            "nota_defensa": "10",
        })

        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "GRADUADO")
        self.assertEqual(expediente.acta_grado.nota_grado, Decimal("9.00"))

    def test_etapa_fuera_de_su_estado_redirige_al_detalle(self):

        expediente = self.crear_expediente("PIG", "IDONEO")
        self.client.force_login(self.unidad)

        respuesta = self.client.get(self.url(expediente, "lectores"))

        self.assertRedirects(
            respuesta, reverse("detalle_expediente", args=[expediente.id])
        )


class RegistroEstudianteTests(TestCase):
    """Etapa 1: el estudiante se registra y cambia la clave temporal."""

    CEDULA = "1710034065"

    def setUp(self):

        hoy = timezone.localdate()

        Convocatoria.objects.create(
            nombre="Convocatoria abierta",
            fecha_inicio=hoy - timedelta(days=1),
            fecha_fin=hoy + timedelta(days=30),
            activa=True,
        )

    def datos(self, **cambios):

        return {
            "tipo_identificacion": "CEDULA",
            "cedula": self.CEDULA,
            "nombres": "Ana Lucía",
            "apellidos": "Morales Vera",
            "correo": "ana@demo.local",
            "correo_institucional": "",
            "celular": "0991234567",
            "carrera": "Tecnología Superior en Desarrollo de Software",
            "nivel": "3",
            **cambios,
        }

    def test_registro_crea_cuenta_y_envia_credenciales(self):

        with self.captureOnCommitCallbacks(execute=True):
            respuesta = self.client.post(reverse("registro_estudiante"), self.datos())

        self.assertRedirects(respuesta, reverse("login"))

        estudiante = Estudiante.objects.get(cedula=self.CEDULA)
        self.assertTrue(estudiante.debe_cambiar_clave)
        self.assertEqual(estudiante.usuario.username, self.CEDULA)
        self.assertTrue(estudiante.usuario.check_password(self.CEDULA))
        self.assertTrue(
            estudiante.usuario.groups.filter(name="ESTUDIANTE").exists()
        )

        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["ana@demo.local"])
        self.assertIn(self.CEDULA, mail.outbox[0].body)
        self.assertIn("http://testserver/login/", mail.outbox[0].body)

    def test_cedula_invalida_no_registra(self):

        respuesta = self.client.post(
            reverse("registro_estudiante"), self.datos(cedula="1710034066")
        )

        self.assertContains(respuesta, "El número de cédula no es válido.")
        self.assertFalse(Estudiante.objects.exists())

    def test_pasaporte_no_valida_digito_de_cedula(self):

        self.client.post(
            reverse("registro_estudiante"),
            self.datos(tipo_identificacion="PASAPORTE", cedula="ab123456"),
        )

        self.assertTrue(Estudiante.objects.filter(cedula="AB123456").exists())

    def test_no_permite_registrar_la_misma_identificacion(self):

        self.client.post(reverse("registro_estudiante"), self.datos())
        respuesta = self.client.post(reverse("registro_estudiante"), self.datos())

        self.assertContains(respuesta, "Ya existe una cuenta")
        self.assertEqual(Estudiante.objects.count(), 1)

    def test_sin_convocatoria_vigente_no_hay_registro(self):

        Convocatoria.objects.update(activa=False)

        respuesta = self.client.post(reverse("registro_estudiante"), self.datos())

        self.assertContains(respuesta, "no hay una convocatoria")
        self.assertFalse(Estudiante.objects.exists())

    def test_primer_ingreso_obliga_a_cambiar_la_clave(self):

        self.client.post(reverse("registro_estudiante"), self.datos())

        self.client.login(username=self.CEDULA, password=self.CEDULA)

        self.assertRedirects(
            self.client.get(reverse("dashboard")), reverse("cambiar_clave")
        )

        # La nueva contraseña no puede ser la identificación.
        respuesta = self.client.post(reverse("cambiar_clave"), {
            "old_password": self.CEDULA,
            "new_password1": self.CEDULA,
            "new_password2": self.CEDULA,
        })
        self.assertEqual(respuesta.status_code, 200)

        self.client.post(reverse("cambiar_clave"), {
            "old_password": self.CEDULA,
            "new_password1": "Titulacion#2026",
            "new_password2": "Titulacion#2026",
        })

        estudiante = Estudiante.objects.get(cedula=self.CEDULA)
        self.assertFalse(estudiante.debe_cambiar_clave)
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)

    def test_carrera_fuera_de_la_lista_no_se_acepta(self):

        respuesta = self.client.post(
            reverse("registro_estudiante"), self.datos(carrera="Sistemas")
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(Estudiante.objects.exists())

    def test_cedula_valida(self):

        self.assertTrue(services.cedula_valida("1710034065"))
        self.assertFalse(services.cedula_valida("1710034066"))
        self.assertFalse(services.cedula_valida("9910034065"))
        self.assertFalse(services.cedula_valida("17100340"))
