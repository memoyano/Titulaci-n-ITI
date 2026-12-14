
"""
Configuración principal de SIGET-ITI.

Sistema de Gestión y Seguimiento del Proceso de Titulación.
Desarrollado con Django 5.2.

Entorno de desarrollo local.
"""

import os
import sys
import tempfile

from django.core.exceptions import ImproperlyConfigured
from pathlib import Path


# ==========================================
# RUTAS DEL PROYECTO
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent


# ==========================================
# SEGURIDAD
# ==========================================

# Modo servidor: servidor/iniciar_servidor.ps1 define SIGET_DEBUG=0.
# Sin esa variable se trabaja en modo desarrollo, como siempre.
DEBUG = os.environ.get('SIGET_DEBUG', '1') != '0'

# En el servidor la clave viene de la variable SIGET_SECRET_KEY,
# que genera servidor/instalar_servidor.ps1 (no se guarda en Git).
SECRET_KEY = os.environ.get('SIGET_SECRET_KEY', '')

if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured(
            'Falta la variable SIGET_SECRET_KEY para el modo servidor.'
        )
    # Clave solo para desarrollo local.
    SECRET_KEY = 'django-insecure-kf@s!u4u55&&f3_$p9v2p*i0)!y3e-!dzdi(m6&ycrh2*dn*16'

# Hosts desde los que se acepta el sistema, separados por coma.
# Ej. para probar en la red local: SIGET_HOSTS=192.168.100.65
ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get('SIGET_HOSTS', '').split(',')
    if host.strip()
]

# El propio equipo siempre puede entrar.
ALLOWED_HOSTS += ['localhost', '127.0.0.1', '[::1]']


# ==========================================
# APLICACIONES INSTALADAS
# ==========================================

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Aplicaciones de SIGET-ITI
    'core',
    'titulacion',
]


# ==========================================
# MIDDLEWARE
# ==========================================

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    # Sirve los archivos estáticos cuando no hay modo desarrollo.
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'core.middleware.SesionExpiradaMiddleware',
    'core.middleware.CambioClaveObligatorioMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]


# ==========================================
# CONFIGURACIÓN DE RUTAS
# ==========================================

ROOT_URLCONF = 'config.urls'


# ==========================================
# PLANTILLAS HTML
# ==========================================

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',

        'DIRS': [
            BASE_DIR / 'templates',
        ],

        'APP_DIRS': True,

        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'core.context_processors.permisos_usuario',
            ],
        },
    },
]


# ==========================================
# SERVIDOR WSGI
# ==========================================

WSGI_APPLICATION = 'config.wsgi.application'


# ==========================================
# BASE DE DATOS
# ==========================================

# SQL Server es el motor principal del sistema.
# Los datos de conexión se leen de variables de entorno;
# los valores por defecto apuntan a la instancia local
# SQLEXPRESS con autenticación de Windows.
#
# Para usar SQLite temporalmente: SIGET_DB_MOTOR=sqlite

SIGET_DB_MOTOR = os.environ.get('SIGET_DB_MOTOR', 'sqlserver')

if SIGET_DB_MOTOR == 'sqlite':

    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

else:

    DATABASES = {
        'default': {
            'ENGINE': 'mssql',
            'NAME': os.environ.get('SIGET_DB_NOMBRE', 'siget_iti'),
            'HOST': os.environ.get(
                'SIGET_DB_SERVIDOR',
                r'localhost\SQLEXPRESS',
            ),
            'PORT': os.environ.get('SIGET_DB_PUERTO', ''),

            # Sin usuario se usa autenticación de Windows.
            'USER': os.environ.get('SIGET_DB_USUARIO', ''),
            'PASSWORD': os.environ.get('SIGET_DB_CLAVE', ''),

            'OPTIONS': {
                'driver': os.environ.get(
                    'SIGET_DB_DRIVER',
                    'ODBC Driver 17 for SQL Server',
                ),
            },
        }
    }


# ==========================================
# VALIDACIÓN DE CONTRASEÑAS
# ==========================================

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# ==========================================
# IDIOMA Y ZONA HORARIA
# ==========================================

LANGUAGE_CODE = 'es'

TIME_ZONE = 'America/Guayaquil'

USE_I18N = True

USE_TZ = True


# ==========================================
# ARCHIVOS ESTÁTICOS
# ==========================================

STATIC_URL = 'static/'

STATICFILES_DIRS = [
    BASE_DIR / 'static',
]

# Destino de "manage.py collectstatic" en el servidor.
STATIC_ROOT = BASE_DIR / 'staticfiles'


# ==========================================
# ARCHIVOS SUBIDOS (ACTAS FIRMADAS EN PDF)
# ==========================================

# No se publican con una URL directa: se descargan por una vista
# que revisa quién puede ver el expediente. Por eso no hay MEDIA_URL.
MEDIA_ROOT = Path(os.environ.get('SIGET_ARCHIVOS', BASE_DIR / 'archivos'))

# Las pruebas automáticas escriben sus PDF en una carpeta temporal.
if 'test' in sys.argv:
    MEDIA_ROOT = Path(tempfile.gettempdir()) / 'siget_iti_pruebas_archivos'

# Tamaño máximo de un acta firmada.
ACTA_FIRMADA_MAXIMO_MB = 5


# ==========================================
# CLAVES PRIMARIAS
# ==========================================

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# ==========================================
# AUTENTICACIÓN
# ==========================================

LOGIN_URL = 'login'

LOGIN_REDIRECT_URL = 'dashboard'

LOGOUT_REDIRECT_URL = 'login'

# La sesión se cierra tras 10 minutos sin uso: cada petición la renueva
# (SESSION_SAVE_EVERY_REQUEST) y static/js/sesion.js avisa al usuario.
SESION_INACTIVIDAD_SEGUNDOS = 10 * 60

SESSION_COOKIE_AGE = SESION_INACTIVIDAD_SEGUNDOS

SESSION_SAVE_EVERY_REQUEST = True

# Además, la sesión termina al cerrar el navegador.
SESSION_EXPIRE_AT_BROWSER_CLOSE = True


# ==========================================
# CORREO ELECTRÓNICO
# ==========================================

# Cada cambio de etapa envía un correo informativo
# al estudiante (requisito obligatorio del proceso).
#
# Sin servidor SMTP configurado, los correos se guardan
# como archivos .eml en la carpeta "correos_enviados"
# para revisarlos durante el desarrollo.
#
# Para enviar correos reales, definir:
#   SIGET_EMAIL_SERVIDOR, SIGET_EMAIL_PUERTO,
#   SIGET_EMAIL_USUARIO, SIGET_EMAIL_CLAVE

SIGET_EMAIL_SERVIDOR = os.environ.get('SIGET_EMAIL_SERVIDOR', '')

if SIGET_EMAIL_SERVIDOR:

    EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
    EMAIL_HOST = SIGET_EMAIL_SERVIDOR
    EMAIL_PORT = int(os.environ.get('SIGET_EMAIL_PUERTO', '587'))
    EMAIL_HOST_USER = os.environ.get('SIGET_EMAIL_USUARIO', '')
    EMAIL_HOST_PASSWORD = os.environ.get('SIGET_EMAIL_CLAVE', '')
    EMAIL_USE_TLS = True
    EMAIL_TIMEOUT = 15

else:

    EMAIL_BACKEND = 'django.core.mail.backends.filebased.EmailBackend'
    EMAIL_FILE_PATH = BASE_DIR / 'correos_enviados'

DEFAULT_FROM_EMAIL = os.environ.get(
    'SIGET_EMAIL_REMITENTE',
    'SIGET-ITI <no-responder@siget-iti.local>',
)
