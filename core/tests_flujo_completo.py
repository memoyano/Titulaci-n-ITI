"""Recorrido completo del proceso de titulación a través de las
pantallas, tal como lo haría cada rol: desde el registro del
estudiante hasta el acta de grado, para PIG y para Complexivo."""

from datetime import timedelta

from django.contrib.auth.models import Group, User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from titulacion.models import ActaFirmada, ActaGrado, Expediente
from titulacion.pdf_simple import pdf_de_texto


def cedula_con_verificador(nueve_digitos):
    """Completa una cédula ecuatoriana con su dígito verificador."""

    total = 0
    for posicion, digito in enumerate(nueve_digitos):
        valor = int(digito) * (2 if posicion % 2 == 0 else 1)
        total += valor - 9 if valor > 9 else valor

    return nueve_digitos + str((10 - total % 10) % 10)


CLAVE = "ClaveSegura2026!"


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class FlujoCompletoTests(TestCase):

    def setUp(self):

        self.hoy = timezone.localdate()

        self.usuarios = {}
        for nombre, rol in [
            ("titulacion", "TITULACION"),
            ("coordinador", "COORDINADOR"),
            ("secretaria", "SECRETARIA"),
        ]:
            usuario = User.objects.create_user(nombre, password=CLAVE)
            usuario.groups.add(Group.objects.get_or_create(name=rol)[0])
            self.usuarios[nombre] = usuario

        Group.objects.get_or_create(name="ESTUDIANTE")

    # ------------------------------------------------------------
    # Ayudas
    # ------------------------------------------------------------

    def entrar(self, usuario, clave=CLAVE):

        self.client.logout()
        respuesta = self.client.post(
            reverse("login"), {"username": usuario, "password": clave}
        )
        self.assertEqual(respuesta.status_code, 302, f"No pudo entrar {usuario}")

    def enviar(self, url, datos):
        """Envía un formulario y exige que se guarde (redirección)."""

        # Ejecuta los correos que se envían al confirmar la transacción.
        with self.captureOnCommitCallbacks(execute=True):
            respuesta = self.client.post(url, datos)

        if respuesta.status_code != 302:
            errores = ""
            if respuesta.context:
                for clave in ("form", "formulario"):
                    formulario = respuesta.context.get(clave)
                    if formulario is not None:
                        errores = formulario.errors.as_json()
            mensajes = [str(m) for m in respuesta.context.get("messages", [])] if respuesta.context else []
            self.fail(f"{url} no se guardó: {respuesta.status_code} {errores} {mensajes}")

        return respuesta

    def subir_acta(self, expediente, tipo):

        archivo = SimpleUploadedFile(
            f"acta_{tipo}.pdf",
            pdf_de_texto([f"Acta de {tipo} firmada"]),
            content_type="application/pdf",
        )
        self.enviar(
            reverse("subir_acta_firmada", args=[expediente.id, tipo]),
            {"archivo": archivo},
        )

        acta = expediente.acta_firmada(tipo.upper())
        self.assertIsNotNone(acta)
        respuesta = self.client.get(reverse("ver_acta_firmada", args=[acta.id]))
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta["Content-Type"], "application/pdf")
        self.assertTrue(b"".join(respuesta.streaming_content).startswith(b"%PDF-"))

    def ver(self, url):

        respuesta = self.client.get(url)
        self.assertEqual(respuesta.status_code, 200, url)
        return respuesta

    def crear_docente(self, usuario, nombres, apellidos):

        self.entrar("titulacion")
        self.enviar(reverse("crear_docente"), {
            "username": usuario,
            "first_name": nombres,
            "last_name": apellidos,
            "email": f"{usuario}@demo.local",
            "carrera": "Tecnología Superior en Desarrollo de Software",
            "disponible": "on",
        })
        # Primer ingreso: la contraseña es su usuario y debe cambiarla.
        self.entrar(usuario, usuario)
        self.assertRedirects(
            self.client.get(reverse("mis_tutorias")), reverse("cambiar_clave")
        )
        self.enviar(reverse("cambiar_clave"), {
            "old_password": usuario,
            "new_password1": CLAVE,
            "new_password2": CLAVE,
        })
        self.ver(reverse("mis_tutorias"))

        return User.objects.get(username=usuario)

    def registrar_e_inscribir(self, cedula, nombres, modalidad):

        self.client.logout()
        self.ver(reverse("registro_estudiante"))
        self.enviar(reverse("registro_estudiante"), {
            "tipo_identificacion": "CEDULA",
            "cedula": cedula,
            "nombres": nombres,
            "apellidos": "Prueba",
            "correo": f"{cedula}@demo.local",
            "correo_institucional": "",
            "celular": "0991234567",
            "carrera": "Tecnología Superior en Desarrollo de Software",
            "nivel": "4",
        })

        # Entra con su identificación y debe cambiar la clave.
        self.entrar(cedula, cedula)
        respuesta = self.client.get(reverse("dashboard"))
        self.assertRedirects(respuesta, reverse("cambiar_clave"))

        self.enviar(reverse("cambiar_clave"), {
            "old_password": cedula,
            "new_password1": CLAVE,
            "new_password2": CLAVE,
        })
        self.ver(reverse("dashboard"))

        self.ver(reverse("inscribir_estudiante"))
        self.enviar(reverse("inscribir_estudiante"), {
            "convocatoria": self.convocatoria_id,
            "modalidad": modalidad,
            "tema": "Plan aprobado en Emprendimiento 1",
        })

        # PIG: el plan llega aprobado desde Emprendimiento 1.
        # Complexivo: espera el tema que asigna el instituto.
        expediente = Expediente.objects.get(estudiante__cedula=cedula)
        self.assertEqual(
            expediente.estado,
            "PLAN_APROBADO" if modalidad == "PIG" else "OPCION_SELECCIONADA",
        )
        self.assertEqual(
            expediente.tema,
            "Plan aprobado en Emprendimiento 1" if modalidad == "PIG" else "",
        )
        self.ver(reverse("acta_seleccion", args=[expediente.id]))

        # Imprime el acta, la firma con el coordinador y la sube en PDF.
        self.subir_acta(expediente, "seleccion")
        return expediente

    def plan_e_idoneidad(self, expediente):

        self.entrar("coordinador")
        self.ver(reverse("detalle_expediente", args=[expediente.id]))

        if expediente.modalidad == "COMPLEXIVO":
            self.ver(reverse("registrar_tema", args=[expediente.id]))
            self.enviar(reverse("registrar_tema", args=[expediente.id]), {
                "tema": "Tema asignado por el instituto",
            })

        self.entrar("titulacion")
        self.enviar(reverse("verificar_aptitud", args=[expediente.id]), {
            "malla_cumplida": "on",
            "practicas_cumplidas": "on",
            "horas_practicas": "240",
            "vinculacion_cumplida": "on",
            "horas_vinculacion": "160",
            "idioma_a2": "on",
            "sin_deudas": "on",
            "observaciones": "",
        })

        expediente.refresh_from_db()
        self.assertEqual(expediente.estado, "IDONEO")

    def etapa(self, expediente, slug, datos):

        url = reverse("registrar_etapa", args=[expediente.id, slug])
        self.ver(url)
        self.enviar(url, datos)
        expediente.refresh_from_db()
        return expediente

    def acta_de_grado(self, expediente, presidente, vocal):

        self.entrar("titulacion")
        self.etapa(expediente, "tribunal", {
            "presidente": presidente.id,
            "vocal_1": vocal.id,
            "vocal_2": "",
            "fecha_defensa": self.hoy.isoformat(),
        })
        self.assertEqual(expediente.estado, "DEFENSA_PROGRAMADA")

        self.entrar("secretaria")
        self.etapa(expediente, "acta", {"nota_malla": "9", "nota_defensa": "8"})
        self.assertEqual(expediente.estado, "GRADUADO")

        respuesta = self.ver(reverse("acta_grado", args=[expediente.id]))
        self.assertContains(respuesta, presidente.last_name)

        # La Secretaría sube el acta de grado firmada (opcional).
        self.subir_acta(expediente, "grado")
        return ActaGrado.objects.get(expediente=expediente)

    # ------------------------------------------------------------
    # Recorridos
    # ------------------------------------------------------------

    def test_recorrido_completo_pig_y_complexivo(self):

        # 1. La Unidad abre la convocatoria y registra docentes.
        self.entrar("titulacion")
        self.enviar(reverse("crear_convocatoria"), {
            "nombre": "Convocatoria de prueba",
            "fecha_inicio": (self.hoy - timedelta(days=1)).isoformat(),
            "fecha_fin": (self.hoy + timedelta(days=60)).isoformat(),
        })
        from titulacion.models import Convocatoria
        self.convocatoria_id = Convocatoria.objects.get().id

        # Nace cerrada: sin abrirla nadie puede registrarse.
        self.client.logout()
        self.assertContains(
            self.client.get(reverse("registro_estudiante")), "convocatoria"
        )
        self.entrar("titulacion")
        self.enviar(
            reverse("cambiar_estado_convocatoria", args=[self.convocatoria_id]), {}
        )
        self.assertTrue(Convocatoria.objects.get().activa)

        tutor = self.crear_docente("doc_tutor", "Tania", "Torres")
        especialista = self.crear_docente("doc_esp", "Elena", "Espinoza")
        metodologico = self.crear_docente("doc_met", "Mario", "Mena")
        presidente = self.crear_docente("doc_pres", "Pedro", "Paredes")

        # 2. Dos estudiantes se registran solos y eligen su opción.
        pig = self.registrar_e_inscribir(
            cedula_con_verificador("171003407"), "Paula", "PIG"
        )
        complexivo = self.registrar_e_inscribir(
            cedula_con_verificador("171003408"), "Carlos", "COMPLEXIVO"
        )

        # 3-4. Plan aprobado e idoneidad.
        self.plan_e_idoneidad(pig)
        self.plan_e_idoneidad(complexivo)

        # ---------------- PIG ----------------

        # 5. Asignación de tutor con fecha límite.
        self.entrar("titulacion")
        self.ver(reverse("bandeja_tutores"))
        self.enviar(reverse("asignar_tutor", args=[pig.id]), {
            "tutor_asignado": tutor.id,
            "fecha_limite": (self.hoy + timedelta(days=180)).isoformat(),
            "justificacion": "Experiencia en el tema",
        })
        pig.refresh_from_db()
        self.assertEqual(pig.estado, "EN_DESARROLLO")

        # Prórroga.
        self.etapa(pig, "prorroga", {
            "fecha_limite": (self.hoy + timedelta(days=270)).isoformat(),
            "observacion": "",
        })
        self.assertEqual(pig.estado, "PRORROGA_1")

        # 6. El tutor califica; la Unidad asigna lectores.
        self.entrar("doc_tutor")
        self.ver(reverse("mis_tutorias"))
        self.etapa(pig, "nota-tutor", {"nota": "8"})
        self.assertEqual(pig.estado, "APROBADO_TUTOR")

        self.entrar("titulacion")
        self.etapa(pig, "lectores", {
            "especialista": especialista.id,
            "metodologico": metodologico.id,
        })
        self.assertEqual(pig.estado, "EN_LECTURA")

        self.entrar("doc_esp")
        self.etapa(pig, "nota-lector", {"nota": "9"})
        self.entrar("doc_met")
        self.etapa(pig, "nota-lector", {"nota": "7"})
        self.assertEqual(pig.estado, "APROBADO_LECTORES")

        # 7-8. Tribunal y acta de grado.
        acta = self.acta_de_grado(pig, presidente, tutor)
        self.assertEqual(str(acta.nota_trabajo), "8.00")
        self.assertEqual(str(acta.nota_grado), "8.33")

        # ---------------- COMPLEXIVO ----------------

        self.entrar("titulacion")
        self.etapa(complexivo, "nota-teorico", {"nota": "8.50"})
        self.assertEqual(complexivo.estado, "TEORICO_APROBADO")

        self.etapa(complexivo, "asesor", {
            "asesor": tutor.id,
            "fecha_limite": (self.hoy + timedelta(days=30)).isoformat(),
        })
        self.assertEqual(complexivo.estado, "ASESOR_ASIGNADO")

        acta = self.acta_de_grado(complexivo, presidente, especialista)
        self.assertEqual(str(acta.nota_grado), "8.50")

        # ---------------- Consultas ----------------

        self.entrar("titulacion")
        reporte = self.ver(reverse("reporte_seguimiento"))
        self.assertEqual(reporte.context["graduados"], 2)
        csv = self.client.get(reverse("reporte_seguimiento"), {"formato": "csv"})
        self.assertIn("Paula", csv.content.decode("utf-8"))

        for nombre in ("estudiantes", "convocatorias", "expedientes", "docentes"):
            self.ver(reverse(nombre))

        # El estudiante ve su expediente graduado y su acta.
        self.entrar(pig.estudiante.cedula)
        self.ver(reverse("detalle_expediente", args=[pig.id]))
        self.ver(reverse("acta_grado", args=[pig.id]))
        self.assertEqual(
            self.client.get(reverse("detalle_expediente", args=[complexivo.id])).status_code,
            403,
        )

        # Se enviaron correos (credenciales y cambios de estado).
        self.assertGreater(len(mail.outbox), 10)
