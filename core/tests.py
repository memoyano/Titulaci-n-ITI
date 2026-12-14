from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.core import mail
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from titulacion import services
from titulacion.models import (
    ActaFirmada,
    ActaGrado,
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

    def test_coordinador_registra_tema_asignado(self):

        coordinador = User.objects.create(username="coordinador")
        coordinador.groups.add(Group.objects.create(name="COORDINADOR"))
        self.client.force_login(coordinador)

        self.expediente.estado = "OPCION_SELECCIONADA"
        self.expediente.save()

        respuesta = self.client.post(
            reverse(
                "registrar_tema",
                args=[self.expediente.id],
            ),
            {
                "tema": "Sistema web de titulación",
            },
        )

        self.assertRedirects(
            respuesta,
            reverse("detalle_expediente", args=[self.expediente.id]),
        )

        self.expediente.refresh_from_db()
        self.assertEqual(self.expediente.estado, "PLAN_APROBADO")
        self.assertEqual(self.expediente.tema, "Sistema web de titulación")

    def test_titulacion_no_registra_tema(self):

        self.expediente.estado = "OPCION_SELECCIONADA"
        self.expediente.save()

        respuesta = self.client.get(
            reverse(
                "registrar_tema",
                args=[self.expediente.id],
            )
        )

        self.assertEqual(respuesta.status_code, 403)

    def test_no_apto_exige_observacion(self):

        self.expediente.estado = "PLAN_APROBADO"
        self.expediente.save()
        ActaFirmada.objects.create(
            expediente=self.expediente,
            tipo=ActaFirmada.SELECCION,
            archivo="actas_firmadas/prueba.pdf",
        )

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
        ActaFirmada.objects.create(
            expediente=self.expediente,
            tipo=ActaFirmada.SELECCION,
            archivo="actas_firmadas/prueba.pdf",
        )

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
        ActaFirmada.objects.create(
            expediente=self.expediente,
            tipo=ActaFirmada.SELECCION,
            archivo="actas_firmadas/prueba.pdf",
        )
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

        # Desde el plan aprobado tienen su acta de selección firmada,
        # y al repetir el comando no se duplican.
        self.assertEqual(
            ActaFirmada.objects.filter(expediente__convocatoria=convocatoria).count(),
            4,
        )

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


class ActasYReporteTests(TestCase):
    """Actas imprimibles y reporte de seguimiento."""

    def setUp(self):

        self.unidad = User.objects.create(username="unidad")
        self.unidad.groups.add(Group.objects.create(name="TITULACION"))

        self.alumno = User.objects.create(username="alumno")
        self.alumno.groups.add(Group.objects.create(name="ESTUDIANTE"))

        self.estudiante = Estudiante.objects.create(
            usuario=self.alumno,
            cedula="1710034065",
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

        self.expediente = Expediente.objects.create(
            estudiante=self.estudiante,
            convocatoria=self.convocatoria,
            modalidad="PIG",
            estado="OPCION_SELECCIONADA",
        )

    def test_estudiante_imprime_su_acta_de_seleccion(self):

        self.client.force_login(self.alumno)

        respuesta = self.client.get(
            reverse("acta_seleccion", args=[self.expediente.id])
        )

        self.assertContains(respuesta, "Acta de selección de la opción de titulación")
        self.assertContains(respuesta, "PROYECTO INTEGRADOR DE GRADO")
        self.assertContains(respuesta, "1710034065")

    def test_otro_estudiante_no_ve_el_acta(self):

        otro = User.objects.create(username="otro")
        otro.groups.add(Group.objects.get(name="ESTUDIANTE"))
        self.client.force_login(otro)

        respuesta = self.client.get(
            reverse("acta_seleccion", args=[self.expediente.id])
        )

        self.assertEqual(respuesta.status_code, 403)

    def test_acta_de_grado_solo_existe_cuando_se_registro(self):

        self.client.force_login(self.unidad)
        url = reverse("acta_grado", args=[self.expediente.id])

        self.assertEqual(self.client.get(url).status_code, 404)

        presidente = User.objects.create(username="presidente", first_name="Rosa", last_name="Paz")
        vocal = User.objects.create(username="vocal", first_name="Luis", last_name="Ayala")
        self.expediente.tribunal.add(presidente)
        self.expediente.tribunal.add(vocal)
        self.expediente.estado = "GRADUADO"
        self.expediente.fecha_defensa = date(2026, 12, 10)
        self.expediente.save()

        ActaGrado.objects.create(
            expediente=self.expediente,
            nota_malla=Decimal("9"),
            nota_trabajo=Decimal("8"),
            nota_defensa=Decimal("10"),
            nota_grado=Decimal("9.00"),
        )

        respuesta = self.client.get(url)

        self.assertContains(respuesta, "9,00")
        # El primero que se registró en el tribunal es el presidente.
        texto = respuesta.content.decode()
        self.assertLess(texto.index("Rosa Paz"), texto.index("Luis Ayala"))

    def test_reporte_cuenta_por_etapa_y_marca_plazos_vencidos(self):

        self.expediente.estado = "EN_DESARROLLO"
        self.expediente.fecha_limite = timezone.localdate() - timedelta(days=1)
        self.expediente.save()

        self.client.force_login(self.unidad)

        respuesta = self.client.get(reverse("reporte_seguimiento"))

        self.assertEqual(respuesta.context["total"], 1)
        self.assertEqual(respuesta.context["vencidos"], 1)
        etapa_5 = next(e for e in respuesta.context["por_etapa"] if e["numero"] == 5)
        self.assertEqual(etapa_5["total"], 1)

        filtrado = self.client.get(
            reverse("reporte_seguimiento"), {"modalidad": "COMPLEXIVO"}
        )
        self.assertEqual(filtrado.context["total"], 0)

    def test_reporte_se_descarga_para_excel(self):

        self.client.force_login(self.unidad)

        respuesta = self.client.get(
            reverse("reporte_seguimiento"), {"formato": "csv"}
        )

        contenido = respuesta.content.decode("utf-8")
        self.assertTrue(contenido.startswith("﻿Expediente;"))
        self.assertIn("Morales Ana", contenido)

    def test_estudiante_no_ve_el_reporte(self):

        self.client.force_login(self.alumno)

        self.assertEqual(
            self.client.get(reverse("reporte_seguimiento")).status_code, 403
        )


class CarreraDocenteTests(TestCase):

    def test_carrera_del_docente_se_elige_de_la_lista(self):

        from core.docentes_forms import DocenteForm

        datos = {
            "username": "docente1",
            "first_name": "Rosa",
            "last_name": "Paz",
            "email": "rosa@demo.local",
            "carrera": "Filosofía",
        }

        self.assertFalse(DocenteForm(datos).is_valid())

        datos["carrera"] = "Tecnología Superior en Desarrollo de Software"
        self.assertTrue(DocenteForm(datos).is_valid())

    def test_docente_con_carrera_anterior_se_puede_editar(self):

        from core.docentes_forms import DocenteForm

        usuario = User.objects.create(username="antiguo", email="a@demo.local")
        PerfilDocente.objects.create(usuario=usuario, carrera="Filosofia")

        formulario = DocenteForm(
            {
                "username": "antiguo",
                "first_name": "Ana",
                "last_name": "Vera",
                "email": "a@demo.local",
                "carrera": "Filosofia",
            },
            usuario_actual=usuario,
        )

        self.assertTrue(formulario.is_valid(), formulario.errors)


class AccesoDocenteTests(TestCase):
    """El docente creado desde Gestión de docentes puede ingresar:
    su primera contraseña es su usuario y debe cambiarla."""

    def setUp(self):

        self.unidad = User.objects.create_user("unidad", password="Clave2026!")
        self.unidad.groups.add(Group.objects.create(name="TITULACION"))

    def registrar(self):

        self.client.force_login(self.unidad)

        with self.captureOnCommitCallbacks(execute=True):
            respuesta = self.client.post(reverse("crear_docente"), {
                "username": "rpaz",
                "first_name": "Rosa",
                "last_name": "Paz",
                "email": "rosa@demo.local",
                "carrera": "",
                "disponible": "on",
            })

        self.assertRedirects(respuesta, reverse("docentes"))
        self.client.logout()

    def test_recibe_su_usuario_por_correo_sin_la_contrasena(self):

        self.registrar()

        self.assertEqual(len(mail.outbox), 1)
        correo = mail.outbox[0]
        self.assertEqual(correo.to, ["rosa@demo.local"])
        self.assertIn("Usuario: rpaz", correo.body)
        self.assertIn("su nombre de usuario", correo.body)

    def test_debe_cambiar_la_contrasena_en_el_primer_ingreso(self):

        self.registrar()

        self.assertTrue(
            self.client.login(username="rpaz", password="rpaz")
        )
        self.assertRedirects(
            self.client.get(reverse("mis_tutorias")), reverse("cambiar_clave")
        )
        self.assertContains(
            self.client.get(reverse("cambiar_clave")), "nombre de usuario"
        )

        self.client.post(reverse("cambiar_clave"), {
            "old_password": "rpaz",
            "new_password1": "OtraClave2026!",
            "new_password2": "OtraClave2026!",
        })

        self.assertEqual(
            self.client.get(reverse("mis_tutorias")).status_code, 200
        )
        self.assertFalse(
            PerfilDocente.objects.get(usuario__username="rpaz").debe_cambiar_clave
        )


# ==========================================
# ACTAS FIRMADAS: QUIÉN SUBE Y QUIÉN VE
# ==========================================

from django.core.files.uploadedfile import SimpleUploadedFile

from titulacion.pdf_simple import pdf_de_texto


class ActasFirmadasVistasTests(TestCase):

    def setUp(self):

        Group.objects.get_or_create(name="ESTUDIANTE")

        self.convocatoria = Convocatoria.objects.create(
            nombre="Convocatoria de prueba",
            fecha_inicio=date(2026, 1, 1),
            fecha_fin=date(2026, 12, 31),
        )

        self.alumno, self.expediente = self.crear_alumno("alumno", "0900000001")
        self.otro, _ = self.crear_alumno("otro", "0900000002")

        self.titulacion = self.crear_usuario("titulacion", "TITULACION")
        self.coordinador = self.crear_usuario("coordinador", "COORDINADOR")
        self.secretaria = self.crear_usuario("secretaria", "SECRETARIA")

    def crear_usuario(self, nombre, rol):
        usuario = User.objects.create(username=nombre)
        usuario.groups.add(Group.objects.get_or_create(name=rol)[0])
        return usuario

    def crear_alumno(self, nombre, cedula):
        usuario = self.crear_usuario(nombre, "ESTUDIANTE")
        estudiante = Estudiante.objects.create(
            usuario=usuario, cedula=cedula, nombres="Ana", apellidos="Morales",
            carrera="Tecnología Superior en Desarrollo de Software",
            nivel=4, correo=f"{nombre}@demo.local",
        )
        expediente = Expediente.objects.create(
            estudiante=estudiante, convocatoria=self.convocatoria,
            modalidad="PIG", estado="PLAN_APROBADO", tema="Tema",
        )
        return usuario, expediente

    def subir(self, tipo="seleccion", nombre="acta.pdf", contenido=None):
        archivo = SimpleUploadedFile(
            nombre,
            contenido if contenido is not None else pdf_de_texto(["Acta"]),
            content_type="application/pdf",
        )
        return self.client.post(
            reverse("subir_acta_firmada", args=[self.expediente.id, tipo]),
            {"archivo": archivo},
            follow=True,
        )

    def test_estudiante_sube_su_acta_y_titulacion_puede_declarar(self):

        self.client.force_login(self.titulacion)
        respuesta = self.client.get(
            reverse("verificar_aptitud", args=[self.expediente.id]), follow=True
        )
        self.assertContains(respuesta, "Falta el acta de selección firmada")

        self.client.force_login(self.alumno)
        respuesta = self.subir()
        self.assertContains(respuesta, "Acta firmada subida correctamente")
        self.assertContains(respuesta, "Ver PDF firmado")

        self.client.force_login(self.titulacion)
        respuesta = self.client.get(
            reverse("verificar_aptitud", args=[self.expediente.id])
        )
        self.assertEqual(respuesta.status_code, 200)

    def test_archivo_que_no_es_pdf_muestra_error(self):

        self.client.force_login(self.alumno)
        respuesta = self.subir(nombre="foto.png", contenido=b"\x89PNG")
        self.assertContains(respuesta, "formato PDF")
        self.assertFalse(self.expediente.actas_firmadas.exists())

    def test_otros_roles_no_suben_el_acta_de_seleccion(self):

        for usuario in (self.otro, self.coordinador, self.titulacion, self.secretaria):
            self.client.force_login(usuario)
            self.assertEqual(self.subir().status_code, 403, usuario.username)

        self.assertFalse(self.expediente.actas_firmadas.exists())

    def test_estudiante_no_sube_el_acta_de_grado(self):

        self.client.force_login(self.alumno)
        self.assertEqual(self.subir("grado").status_code, 403)

    def test_solo_quien_ve_el_expediente_descarga_el_pdf(self):

        self.client.force_login(self.alumno)
        self.subir()
        acta = self.expediente.acta_firmada("SELECCION")
        url = reverse("ver_acta_firmada", args=[acta.id])

        for usuario, codigo in (
            (self.alumno, 200),
            (self.coordinador, 200),
            (self.titulacion, 200),
            (self.otro, 403),
        ):
            self.client.force_login(usuario)
            self.assertEqual(self.client.get(url).status_code, codigo, usuario.username)

        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 302)

    def test_boton_de_idoneidad_deshabilitado_sin_acta(self):

        self.client.force_login(self.titulacion)
        respuesta = self.client.get(
            reverse("detalle_expediente", args=[self.expediente.id])
        )
        self.assertContains(respuesta, 'title="Falta el acta de selección firmada"')
        self.assertContains(respuesta, "El estudiante aún no sube el acta firmada")


    def test_expediente_que_ya_paso_la_idoneidad_no_la_pide(self):

        self.expediente.estado = "IDONEO"
        self.expediente.save()

        self.client.force_login(self.titulacion)
        respuesta = self.client.get(
            reverse("detalle_expediente", args=[self.expediente.id])
        )
        self.assertContains(respuesta, "Sin subir")
        self.assertNotContains(respuesta, "Es obligatoria para declarar la idoneidad")


class RespaldoDeActasFirmadasTests(TestCase):
    """El .zip de la carpeta de actas acompaña al .bak y se restaura con él."""

    def test_zip_de_actas_se_crea_y_se_restaura(self):

        import tempfile
        from pathlib import Path

        from django.test import override_settings

        from core import respaldos

        with tempfile.TemporaryDirectory() as temporal:
            archivos = Path(temporal) / "archivos"
            (archivos / "actas_firmadas" / "7").mkdir(parents=True)
            pdf = archivos / "actas_firmadas" / "7" / "seleccion.pdf"
            pdf.write_bytes(pdf_de_texto(["Acta"]))
            bak = Path(temporal) / "siget_iti_20261213_120000.bak"

            with override_settings(MEDIA_ROOT=archivos):
                archivo_zip = respaldos.respaldar_archivos(bak)
                self.assertEqual(archivo_zip, bak.with_suffix(".zip"))

                pdf.unlink()
                (archivos / "basura.txt").write_text("x")

                self.assertTrue(respaldos.restaurar_archivos(bak))
                self.assertTrue(pdf.is_file())
                self.assertFalse((archivos / "basura.txt").exists())

                # Un respaldo sin .zip no toca los archivos actuales.
                self.assertFalse(
                    respaldos.restaurar_archivos(Path(temporal) / "otro.bak")
                )
                self.assertTrue(pdf.is_file())

