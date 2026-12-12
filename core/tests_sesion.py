"""Cierre de sesión por 10 minutos de inactividad."""

from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import Group, User
from django.contrib.sessions.models import Session
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from titulacion.models import PerfilDocente

AVISO = "El tiempo de sesión ha expirado, por favor vuelva a iniciar sesión."


class CierrePorInactividadTests(TestCase):

    def setUp(self):

        self.usuario = User.objects.create_user("unidad", password="Clave2026!x")
        self.usuario.groups.add(Group.objects.create(name="TITULACION"))
        self.client.login(username="unidad", password="Clave2026!x")

    def vencer_sesion(self):
        """Simula que pasaron más de 10 minutos sin peticiones."""

        Session.objects.update(expire_date=timezone.now() - timedelta(seconds=1))

    def test_la_sesion_dura_diez_minutos_y_se_renueva_con_cada_peticion(self):

        self.assertEqual(settings.SESSION_COOKIE_AGE, 600)
        self.assertTrue(settings.SESSION_SAVE_EVERY_REQUEST)

        sesion = Session.objects.get()
        antes = sesion.expire_date

        self.client.get(reverse("dashboard"))

        sesion.refresh_from_db()
        self.assertGreaterEqual(sesion.expire_date, antes)
        restante = (sesion.expire_date - timezone.now()).total_seconds()
        self.assertTrue(590 <= restante <= 600, restante)

    def test_las_paginas_cargan_el_control_de_inactividad(self):

        for url in (reverse("dashboard"), reverse("expedientes")):
            respuesta = self.client.get(url)
            self.assertContains(respuesta, 'data-sesion-segundos="600"')
            self.assertContains(respuesta, "js/sesion.js")

    def test_el_inicio_de_sesion_no_carga_el_control(self):

        self.client.logout()

        self.assertNotContains(self.client.get(reverse("login")), "js/sesion.js")

    def test_renovar_la_sesion_mientras_se_trabaja(self):

        respuesta = self.client.get(reverse("mantener_sesion"))

        self.assertEqual(respuesta.status_code, 204)

    def test_sesion_vencida_lleva_al_inicio_con_el_aviso(self):

        self.vencer_sesion()

        respuesta = self.client.get(reverse("expedientes"), follow=True)

        self.assertEqual(
            respuesta.redirect_chain[0][0], f"{reverse('login')}?expirada=1"
        )
        self.assertContains(respuesta, AVISO)

    def test_renovar_una_sesion_vencida_no_la_revive(self):

        self.vencer_sesion()

        respuesta = self.client.get(reverse("mantener_sesion"))

        self.assertEqual(respuesta.status_code, 302)
        self.assertFalse(
            self.client.get(reverse("dashboard"), follow=True)
            .context["user"].is_authenticated
        )

    def test_aviso_del_navegador_cierra_la_sesion(self):

        respuesta = self.client.get(reverse("sesion_expirada"), follow=True)

        self.assertContains(respuesta, AVISO)
        self.assertEqual(Session.objects.count(), 0)

        # Ya no puede volver a entrar sin credenciales.
        respuesta = self.client.get(reverse("dashboard"))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("login"), respuesta["Location"])

    def test_cerrar_sesion_normal_no_muestra_el_aviso(self):

        self.client.post(reverse("logout"))

        respuesta = self.client.get(reverse("dashboard"), follow=True)

        self.assertNotContains(respuesta, AVISO)

    def test_vuelve_a_ingresar_despues_del_aviso(self):

        self.vencer_sesion()
        self.client.get(reverse("dashboard"))

        respuesta = self.client.post(
            f"{reverse('login')}?expirada=1",
            {"username": "unidad", "password": "Clave2026!x"},
        )

        self.assertRedirects(respuesta, reverse("dashboard"))

    def test_clave_temporal_no_impide_renovar_la_sesion(self):

        docente = User.objects.create_user("rpaz", password="rpaz")
        PerfilDocente.objects.create(usuario=docente, debe_cambiar_clave=True)
        self.client.force_login(docente)

        self.assertEqual(self.client.get(reverse("mantener_sesion")).status_code, 204)


class BotonVerClaveTests(TestCase):
    """El botón del ojo está en las pantallas que piden contraseña."""

    def test_login_carga_el_boton_para_ver_la_clave(self):

        respuesta = self.client.get(reverse("login"))

        self.assertContains(respuesta, "js/ver_clave.js")
        self.assertContains(respuesta, 'type="password"')

    def test_cambio_obligatorio_de_clave_carga_el_boton(self):

        docente = User.objects.create_user("rpaz", password="rpaz")
        docente.groups.add(Group.objects.create(name="TUTOR"))
        PerfilDocente.objects.create(usuario=docente, debe_cambiar_clave=True)
        self.client.login(username="rpaz", password="rpaz")

        respuesta = self.client.get(reverse("cambiar_clave"))

        self.assertContains(respuesta, "Estás usando la contraseña temporal")
        self.assertContains(respuesta, "js/ver_clave.js")
        self.assertContains(respuesta, 'type="password"', count=3)
