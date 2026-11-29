"""Prueba de carga concurrente de SIGET-ITI con Locust.

Simula a los tres tipos de usuario trabajando a la vez: personal administrativo
(secretaría, titulación, coordinación), docentes y estudiantes. Cada usuario
virtual inicia sesión una vez y luego navega con pausas de 1 a 3 segundos,
como lo haría una persona.

Uso (contra el servidor local, con datos de demostración):
    set SIGET_CLAVE_DEMO=<clave de las cuentas demo>
    locust -f locustfile.py --host http://127.0.0.1:8000 --headless -u 50 -r 5 -t 60s

Solo hace lecturas e inicios de sesión: no modifica expedientes.
"""
import os
import random
import re

from locust import HttpUser, between, task

CLAVE = os.environ["SIGET_CLAVE_DEMO"]
ADMINISTRATIVOS = ["secretaria", "titulacion", "coordinador"]
DOCENTES = ["tutor", "tutor_carlos", "tutor_diego", "tutor_lucia", "tutor_maria", "demo_tutor"]
ESTUDIANTES = [f"alumno{n:02d}" for n in range(1, 13)] + ["demo_apto", "demo_desarrollo", "demo_complexivo"]
EXPEDIENTES = list(range(1, 15)) + list(range(20, 26))


class UsuarioSiget(HttpUser):
    abstract = True
    wait_time = between(1, 3)
    cuentas = []

    def on_start(self):
        self.client.get("/login/", name="/login/ [GET]")
        token = self.client.cookies.get("csrftoken")
        self.usuario = random.choice(self.cuentas)
        with self.client.post(
            "/login/",
            data={"username": self.usuario, "password": CLAVE, "csrfmiddlewaretoken": token},
            headers={"Referer": self.host + "/login/"},
            name="/login/ [POST]",
            catch_response=True,
        ) as r:
            if "/login/" in r.url:
                r.failure("No pudo iniciar sesión")

    def ver(self, url, nombre=None):
        with self.client.get(url, name=nombre or url, catch_response=True) as r:
            if r.status_code != 200:
                r.failure(f"HTTP {r.status_code}")
            elif "/login/" in r.url:
                r.failure("Sesión perdida: redirigió al login")


class Administrativo(UsuarioSiget):
    weight = 2
    cuentas = ADMINISTRATIVOS

    @task(3)
    def panel(self):
        self.ver("/")

    @task(3)
    def expedientes(self):
        self.ver("/expedientes/")

    @task(4)
    def detalle(self):
        self.ver(f"/expedientes/{random.choice(EXPEDIENTES)}/", "/expedientes/[id]/")

    @task(2)
    def convocatorias(self):
        self.ver("/convocatorias/")

    @task(1)
    def estudiantes(self):
        self.ver("/estudiantes/")

    @task(1)
    def docentes(self):
        # Solo la Unidad de Titulación gestiona docentes.
        if self.usuario == "titulacion":
            self.ver("/docentes/")

    @task(2)
    def reporte(self):
        self.ver("/reportes/seguimiento/")

    @task(1)
    def reporte_csv(self):
        self.ver("/reportes/seguimiento/?formato=csv", "/reportes/seguimiento/ [CSV]")

    @task(1)
    def asignaciones(self):
        # Solo la Unidad de Titulación asigna tutores.
        if self.usuario == "titulacion":
            self.ver("/tutores/asignaciones/")


class Docente(UsuarioSiget):
    weight = 2
    cuentas = DOCENTES

    @task(2)
    def panel(self):
        self.ver("/")

    @task(4)
    def mis_tutorias(self):
        self.ver("/tutores/mis-tutorias/")


class Estudiante(UsuarioSiget):
    weight = 6
    cuentas = ESTUDIANTES

    @task(3)
    def panel(self):
        self.ver("/")

    @task(3)
    def mis_expedientes(self):
        r = self.client.get("/expedientes/", name="/expedientes/")
        ids = re.findall(r"/expedientes/(\d+)/\"", r.text)
        if ids:
            self.ver(f"/expedientes/{random.choice(ids)}/", "/expedientes/[id]/ (propio)")

    @task(1)
    def mantener_sesion(self):
        with self.client.get("/sesion/mantener/", name="/sesion/mantener/", catch_response=True) as r:
            if r.status_code != 204:
                r.failure(f"HTTP {r.status_code}")
