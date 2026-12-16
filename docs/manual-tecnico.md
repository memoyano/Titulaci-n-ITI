# SIGET-ITI — Manual Técnico del Sistema

27/11/2026 · Anaís Olivares y Cornelio Williams

## 1. Portada

| Dato | Valor |
| --- | --- |
| Sistema | SIGET-ITI — Sistema de Gestión del Proceso de Titulación del ITI |
| Documento | Manual Técnico / Manual de Soporte y Administración |
| Versión del documento | 1.2 |
| Fecha | 27/11/2026 |
| Responsable | Equipo de desarrollo (Anaís Olivares y Cornelio Williams) |
| Estado | Sistema completo para las 8 etapas del flujo v2; aún sin ambiente de producción |

> **IMPORTANTE:** Todo lo descrito se verificó contra el código fuente y la base de datos al 27/11/2026. Lo que no pudo verificarse está en la sección 31.

## 2. Control de versiones

| Versión | Fecha | Responsable | Cambio |
| --- | --- | --- | --- |
| 1.2 | 13/12/2026 | Equipo de desarrollo | Actas firmadas en PDF: modelo `ActaFirmada` (migración 0018), carpeta `archivos/` (`MEDIA_ROOT`, variable `SIGET_ARCHIVOS`), rutas `subir_acta_firmada` y `ver_acta_firmada` con descarga protegida; la idoneidad exige el acta de selección firmada; los respaldos guardan un `.zip` de las actas junto al `.bak`; 119 pruebas |
| 1.1 | 11/12/2026 | Equipo de desarrollo | El plan llega aprobado: se elimina `PLAN_NEGADO` (16 estados); el PIG escribe su tema al inscribirse y pasa a `PLAN_APROBADO`; vista `registrar_tema` (antes `registrar_resultado_plan`) para el tema del Complexivo y correcciones; migración 0017; botón para ver la contraseña (`static/js/ver_clave.js`); 105 pruebas |
| 1.0 | 27/11/2026 | Equipo de desarrollo | Flujo v2 (17 estados, 8 etapas); registro público del estudiante y cambio de contraseña obligatorio; etapas 5 a 8; tablas `titulacion_actagrado` y `titulacion_expediente_tribunal`; actas imprimibles; reporte de seguimiento; migraciones 0010 a 0016; acceso de docentes con contraseña temporal; cierre de sesión tras 10 minutos de inactividad; 98 pruebas |
| 0.2 | 17/10/2026 | Equipo de desarrollo | Campo `nivel` y control ≥ 3; tabla `titulacion_verificacionaptitud` (checklist de aptitud); migración 0009; 35 pruebas; código en GitHub |
| 0.1 | 17/10/2026 | Equipo de desarrollo | Primera versión: arquitectura en capas, SQL Server, 15 estados del expediente, historial y correos informativos |

## 3. Descripción técnica

SIGET-ITI es una aplicación web monolítica en Python/Django que genera el HTML en el servidor y guarda sus datos en SQL Server. No expone API pública, no tiene procesos batch ni contenedores, y su única integración externa es el envío de correo.

- **Propósito:** registrar el proceso de titulación de cada estudiante como un expediente que avanza por estados controlados, con trazabilidad completa y aviso por correo en cada cambio.
- **Componentes:** navegador del usuario; servidor Django (vistas, formularios, permisos, servicios de negocio, notificaciones); base de datos SQL Server; servidor de correo (SMTP) o carpeta local de correos.
- **Dependencias externas:** SQL Server con ODBC Driver 17; CDN de Bootstrap 5.3.3 para estilos; servidor SMTP opcional.
- **Flujo de información:** el navegador envía una petición HTTP → Django autentica y verifica el rol → la vista valida el formulario → el servicio aplica la regla de negocio dentro de una transacción → el modelo guarda en SQL Server y registra el historial → al confirmar la transacción se envía el correo y se registra su resultado → Django responde con HTML.

## 4. Arquitectura

SIGET-ITI es un monolito web en capas sobre el patrón MVT de Django, con el HTML generado en el servidor. Cada capa solo llama a la de abajo y la regla del equipo es mantener esa separación en todo cambio nuevo.

![Arquitectura: monolito en 4 capas](img/arquitectura.png)

| Capa | Archivos | Responsabilidad | Regla |
| --- | --- | --- | --- |
| Presentación | `config/urls.py`, `core/*views.py`, `core/forms.py`, `core/docentes_forms.py`, `core/middleware.py`, `templates/`, `core/context_processors.py` | Recibir la petición, validar la entrada, mostrar la respuesta | Las vistas no contienen reglas de negocio ni transacciones |
| Seguridad | `core/permisos.py` | Definir roles y qué puede hacer cada uno | Ninguna vista ni plantilla compara nombres de rol directamente |
| Negocio | `titulacion/services.py`, `Expediente.TRANSICIONES` en `titulacion/models.py`, `titulacion/notificaciones.py` | Aplicar las reglas del proceso, cambiar estados, notificar | Todo cambio de estado pasa por `services.cambiar_estado()` |
| Datos | `titulacion/models.py`, `titulacion/migrations/` | Persistir con el ORM de Django | El esquema solo cambia por migraciones |

**Secuencia de una operación típica** (Titulación declara idóneo un expediente):

1. El navegador envía `POST /expedientes/<id>/aptitud/` con la cookie de sesión y el token CSRF.
2. La vista `verificar_aptitud` comprueba el permiso con `puede_verificar_aptitud()` y valida `AptitudForm`.
3. El servicio `declarar_idoneidad()` abre una transacción, relee el expediente con bloqueo y llama a `cambiar_estado()`.
4. El modelo valida la transición PLAN\_APROBADO → IDONEO, guarda el estado y crea el registro en `titulacion_historialexpediente`.
5. Al confirmar la transacción, `notificaciones.py` envía el correo y guarda el resultado en `titulacion_correoenviado`.
6. La vista redirige al detalle con un mensaje de éxito.

## 5. Stack tecnológico

El sistema usa Python 3.12 con Django 5.2 sobre SQL Server 2017 Express; las versiones de librerías están fijadas en `requirements.txt`.

| Componente | Tecnología | Versión | Propósito |
| --- | --- | --- | --- |
| Lenguaje | Python | 3.12.10 | Lenguaje del backend |
| Framework web | Django | 5.2.18 | Rutas, vistas, ORM, autenticación, plantillas, migraciones, admin |
| Conector de BD | mssql-django | 1.8.0 | Motor de Django para SQL Server |
| Driver | pyodbc | 5.3.0 | Conexión ODBC desde Python |
| Driver del sistema | Microsoft ODBC Driver 17 for SQL Server | 17 | Driver ODBC instalado en Windows |
| Base de datos | Microsoft SQL Server Express | 2017 (14.0.2140.2) | Almacenamiento de datos; instancia `SQLEXPRESS` |
| Base alternativa | SQLite | Incluida en Python | Solo desarrollo, activable por variable de entorno |
| Utilidades | asgiref 3.12.1, sqlparse 0.6.0, pytz 2026.5, tzdata 2026.5 | — | Dependencias de Django y del conector |
| Frontend | Plantillas Django + HTML + CSS propio | — | Interfaz generada en el servidor |
| Estilos | Bootstrap (CDN jsDelivr) | 5.3.3 | Componentes visuales |
| Servidor web | Servidor de desarrollo de Django (`runserver`) | 5.2.18 | Único servidor configurado hoy |
| Sistema operativo | Windows 11 Enterprise (equipo de desarrollo) | — | Ambiente donde se verificó el sistema |
| Contenedores | — | — | No se utiliza Docker |

## 6. Estructura del proyecto

El código está en `SIGET-ITI/SIGET-ITI/` y se organiza en dos aplicaciones Django: `core` (presentación y permisos) y `titulacion` (dominio y negocio).

```text
SIGET-ITI/SIGET-ITI/
├── manage.py                  # Punto de entrada de comandos Django
├── requirements.txt           # Dependencias con versión fija
├── config/                    # Configuración del proyecto
│   ├── settings.py            # BD, correo, idioma, seguridad
│   ├── urls.py                # Todas las rutas del sistema
│   └── wsgi.py / asgi.py      # Entrada para servidores de producción
├── core/                      # Capa de presentación y seguridad
│   ├── views.py               # Panel, estudiantes, convocatorias, expedientes, plan e idoneidad
│   ├── cuentas_views.py       # Registro público del estudiante y cambio de contraseña
│   ├── etapas_views.py        # Tabla ETAPAS y vista genérica de las etapas 5 a 8
│   ├── actas_views.py         # Acta de selección y acta de grado imprimibles
│   ├── reportes_views.py      # Reporte de seguimiento y descarga CSV
│   ├── tutores_views.py       # Propuesta, bandeja, asignación de tutor, expedientes del docente
│   ├── docentes_views.py      # Gestión de docentes
│   ├── middleware.py          # Sesión vencida → aviso; cambio obligatorio de la contraseña temporal
│   ├── forms.py, docentes_forms.py  # Validación de entradas
│   ├── permisos.py            # Única definición de roles y permisos
│   ├── context_processors.py  # Rol y permisos disponibles en todas las plantillas
│   ├── management/commands/   # crear_demo, cargar_demo
│   ├── tests.py               # Pruebas de vistas y permisos
│   ├── tests_flujo_completo.py # Recorrido de todo el proceso por las pantallas
│   ├── tests_validaciones.py  # Datos incorrectos y reglas de cada etapa
│   └── tests_sesion.py        # Cierre de sesión por inactividad
├── titulacion/                # Capa de negocio y datos
│   ├── models.py              # Tablas, estados y transiciones
│   ├── services.py            # Operaciones de negocio con transacción
│   ├── notificaciones.py      # Correos informativos
│   ├── admin.py               # Panel de administración
│   ├── migrations/            # 0001 a 0018: historia del esquema
│   └── tests.py               # Pruebas de estados, servicios y correos
├── templates/                 # 21 pantallas HTML + base.html
│   ├── actas/                 # Actas imprimibles (A4)
│   └── correos/               # Cambio de estado y credenciales (HTML y texto)
├── static/css/styles.css      # Estilos con los colores del ITI (vino #AD1D43, plomo #495966)
├── static/js/sesion.js        # Aviso y cierre de sesión por inactividad
├── static/js/ver_clave.js     # Botón con forma de ojo para ver la contraseña
├── correos_enviados/          # Correos guardados en desarrollo (.log)
└── .venv/                     # Entorno virtual de Python (no versionar)
```

> **RIESGO:** En la carpeta también quedan `db.sqlite3`, `db.sqlite3.respaldo` y `datos_sqlite.json` de la migración a SQL Server. Contienen datos de usuarios, incluidos los hashes de contraseña, y están en una carpeta sincronizada con OneDrive. Ver sección 28.

## 7. Requisitos de infraestructura

Hoy solo existe el ambiente de desarrollo, en un equipo Windows. Los ambientes de QA y producción no están definidos; los valores de esas columnas son requisitos mínimos que deben confirmarse.

| Elemento | Desarrollo (verificado) | QA | Producción |
| --- | --- | --- | --- |
| Sistema operativo | Windows 11 Enterprise | Por definir | Por definir |
| Python | 3.12 | 3.12 | 3.12 |
| SQL Server | 2017 Express, instancia `SQLEXPRESS`, autenticación de Windows | Por definir | Por definir (Express limita la base a 10 GB y no incluye SQL Server Agent) |
| Driver ODBC | ODBC Driver 17 for SQL Server | Igual | Igual |
| Disco | \~58 MB del entorno virtual + base de datos | Por definir | Por definir |
| Puertos | 8000/TCP (servidor de desarrollo) | Por definir | 443/TCP detrás de un servidor web (por definir) |
| Salida a internet | CDN jsDelivr (estilos) y servidor SMTP si se configura | Igual | Igual |
| CPU / RAM | Información no identificada | Por definir | Por definir |

## 8. Instalación

La instalación en un equipo nuevo toma nueve pasos; todos los comandos se ejecutan desde la carpeta `SIGET-ITI/SIGET-ITI`.

1. **Preparar el equipo.** Instale Git, Python 3.12, SQL Server (Express o superior) y Microsoft ODBC Driver 17 for SQL Server. Clone el repositorio en una carpeta fuera de OneDrive: git clone https://github.com/AnySOlQ/SIGET-ITI.git
2. **Crear el entorno virtual** fuera de carpetas sincronizadas (OneDrive), para que no se copie entre equipos:

   ```bash
   py -3.12 -m venv .venv
   ```
3. **Instalar dependencias** con las versiones fijadas:

   ```bash
   .venv/Scripts/python.exe -m pip install -r requirements.txt
   ```
4. **Crear la base de datos** vacía en SQL Server (con intercalación en español):

   ```bash
   sqlcmd -S "localhost\SQLEXPRESS" -E -Q "CREATE DATABASE siget_iti COLLATE Modern_Spanish_CI_AS"
   ```
5. **Configurar variables de entorno** si no se usan los valores por defecto (sección 9).
6. **Crear las tablas** aplicando las migraciones:

   ```bash
   .venv/Scripts/python.exe manage.py migrate
   ```
7. **Cargar datos iniciales.** Cree un superusuario y, solo en desarrollo, los usuarios y datos de demostración:

   ```bash
   .venv/Scripts/python.exe manage.py createsuperuser
   .venv/Scripts/python.exe manage.py crear_demo
   .venv/Scripts/python.exe manage.py cargar_demo
   ```
8. **Iniciar el servicio:**

   ```bash
   .venv/Scripts/python.exe manage.py runserver 8000
   ```
9. **Validar:** abra `http://localhost:8000`, inicie sesión y ejecute las pruebas (sección 25):

   ```bash
   .venv/Scripts/python.exe manage.py check
   .venv/Scripts/python.exe manage.py test
   ```

> **ADVERTENCIA:** `crear_demo` y `cargar_demo` crean usuarios con una contraseña de demostración conocida, escrita en el código. Nunca los ejecute en producción.

> **NOTA:** No hay paso de compilación: Python se interpreta. Tampoco está configurado `collectstatic` (falta `STATIC_ROOT`), necesario para servir archivos estáticos en producción.

## 9. Configuración

Toda la configuración está en `config/settings.py`; la base de datos y el correo se ajustan con variables de entorno sin tocar el código.

| Variable | Valor por defecto | Uso |
| --- | --- | --- |
| `SIGET_DB_MOTOR` | `sqlserver` | `sqlite` usa el archivo `db.sqlite3` (solo desarrollo) |
| `SIGET_DB_NOMBRE` | `siget_iti` | Nombre de la base en SQL Server |
| `SIGET_DB_SERVIDOR` | `localhost\SQLEXPRESS` | Servidor e instancia |
| `SIGET_DB_PUERTO` | vacío | Puerto, si la instancia no usa el predeterminado |
| `SIGET_DB_USUARIO` | vacío | Usuario SQL; vacío = autenticación de Windows |
| `SIGET_DB_CLAVE` | vacío | `<VALOR_SECRETO>` |
| `SIGET_DB_DRIVER` | `ODBC Driver 17 for SQL Server` | Driver ODBC |
| `SIGET_EMAIL_SERVIDOR` | vacío | Servidor SMTP; vacío = los correos se guardan en `correos_enviados/` |
| `SIGET_EMAIL_PUERTO` | `587` | Puerto SMTP (con TLS) |
| `SIGET_EMAIL_USUARIO` | vacío | Cuenta SMTP |
| `SIGET_EMAIL_CLAVE` | vacío | `<VALOR_SECRETO>` |
| `SIGET_EMAIL_REMITENTE` | `SIGET-ITI <no-responder@siget-iti.local>` | Remitente de los correos |
| `SIGET_ARCHIVOS` | `archivos/` en la carpeta del proyecto | Carpeta de las actas firmadas en PDF (`MEDIA_ROOT`). En las pruebas automáticas se usa una carpeta temporal |

Otros parámetros fijos en `settings.py`:

| Parámetro | Valor | Observación |
| --- | --- | --- |
| `DEBUG` | `True` | Debe ser `False` en producción |
| `SECRET_KEY` | Escrita en el código | `<VALOR_SECRETO>`; debe moverse a una variable de entorno |
| `ALLOWED_HOSTS` | Vacío | Solo funciona en localhost; debe listar el dominio de producción |
| `LANGUAGE_CODE` / `TIME_ZONE` | `es` / `America/Guayaquil` | Fechas en hora de Ecuador; `USE_TZ = True` |
| `EMAIL_TIMEOUT` | 15 s | Solo con SMTP; `EMAIL_USE_TLS = True` |
| `LOGIN_URL` / `LOGIN_REDIRECT_URL` / `LOGOUT_REDIRECT_URL` | `login` / `dashboard` / `login` | Navegación de autenticación |
| `SESION_INACTIVIDAD_SEGUNDOS` / `SESSION_COOKIE_AGE` | 600 | La sesión vence tras 10 minutos sin peticiones |
| `SESSION_SAVE_EVERY_REQUEST` | `True` | Cada petición renueva los 10 minutos |
| `SESSION_EXPIRE_AT_BROWSER_CLOSE` | `True` | La sesión termina al cerrar el navegador |
| `ACTA_FIRMADA_MAXIMO_MB` | 5 | Tamaño máximo de un acta firmada |
| `MEDIA_URL` | No se define | Las actas no tienen URL pública: se entregan por `ver_acta_firmada`, que revisa permisos |

El lanzador del panel de vista previa del editor está en `tesis ITI/.claude/launch.json` y ejecuta `runserver 8000`.

## 10. Base de datos

La base `siget_iti` en SQL Server 2017 Express tiene 20 tablas: 10 del dominio de titulación y 10 propias de Django. No hay vistas, procedimientos almacenados, funciones, triggers ni jobs: toda la lógica vive en el código Python y el esquema se crea con las migraciones de Django.

- **Motor:** Microsoft SQL Server 2017 Express (14.0.2140.2), instancia `SQLEXPRESS`.
- **Intercalación:** `Modern_Spanish_CI_AS` (sin distinguir mayúsculas, con acentos).
- **Acceso:** autenticación de Windows por defecto; usuario SQL opcional por variables de entorno.
- **Claves primarias:** `id` autonumérico (`BIGINT IDENTITY`) en las tablas del dominio.
- **Borrado protegido:** todas las claves foráneas del dominio usan `PROTECT`: no se puede borrar un registro que otro use (por ejemplo, un expediente con historial).

### Tablas del dominio

| Tabla | Objetivo | Campos importantes | Restricciones e índices |
| --- | --- | --- | --- |
| `titulacion_estudiante` | Perfil académico del estudiante | `usuario_id`, `tipo_identificacion` (CEDULA / PASAPORTE), `cedula`, `nombres`, `apellidos`, `carrera` (18 carreras del ITI), `nivel`, `correo`, `correo_institucional`, `celular`, `debe_cambiar_clave` | `usuario_id` único (1 a 1 con `auth_user`); `cedula` única (hasta 20 caracteres); `nivel` entre 1 y 4, y la inscripción exige 3 o más |
| `titulacion_convocatoria` | Período de titulación | `nombre`, `fecha_inicio`, `fecha_fin`, `activa` | — |
| `titulacion_expediente` | Proceso de un estudiante en una convocatoria | `estudiante_id`, `convocatoria_id`, `modalidad` (PIG / COMPLEXIVO), `estado` (16 valores), `tema`, `observaciones`, `fecha_registro`, `fecha_limite`, `nota_teorico`, `asesor_id`, `nota_tutor`, `lector_especialista_id`, `lector_metodologico_id`, `nota_lector_especialista`, `nota_lector_metodologico`, `fecha_defensa` | Único por (`estudiante_id`, `convocatoria_id`): `unique_estudiante_convocatoria` |
| `titulacion_verificacionaptitud` | Declaración de idoneidad (etapa 4) | `expediente_id`, `malla_cumplida`, `practicas_cumplidas`, `horas_practicas`, `vinculacion_cumplida`, `horas_vinculacion`, `idioma_a2`, `sin_deudas`, `observaciones`, `verificado_por_id`, `fecha` | `expediente_id` único (una verificación por expediente); solo lectura en el admin |
| `titulacion_historialexpediente` | Trazabilidad: un registro por cambio de estado | `expediente_id`, `estado_anterior`, `estado_nuevo`, `fecha`, `usuario_id`, `observacion` | Solo lectura en el admin |
| `titulacion_correoenviado` | Constancia de cada correo informativo | `expediente_id`, `cambio_id`, `destinatarios`, `asunto`, `fecha`, `enviado`, `error` | Solo lectura en el admin |
| `titulacion_asignaciontutor` | Propuesta y asignación oficial del tutor (PIG) | `expediente_id`, `tutor_propuesto_id`, `justificacion_propuesta`, `tutor_asignado_id`, `estado` (SIN\_PROPUESTA / PENDIENTE / ASIGNADO), `fecha_propuesta`, `fecha_asignacion`, `asignado_por_id`, `justificacion` | `expediente_id` único (una por expediente); el modelo valida sus reglas al guardar |
| `titulacion_perfildocente` | Datos académicos y disponibilidad del docente | `usuario_id`, `carrera`, `especialidad`, `titulo_academico`, `disponible`, `debe_cambiar_clave`, `fecha_registro` | `usuario_id` único |
| `titulacion_expediente_tribunal` | Miembros del tribunal (etapa 7) | `expediente_id`, `user_id` | El primero registrado es el presidente |
| `titulacion_actafirmada` | Actas firmadas en PDF; cada subida es un registro y la más reciente es la vigente | `expediente_id`, `tipo` (SELECCION / GRADO), `archivo` (ruta `actas_firmadas/<expediente>/<tipo>_<fecha>.pdf` dentro de `MEDIA_ROOT`), `nombre_original`, `subida_por_id`, `fecha` | `PROTECT` hacia el expediente; orden por fecha descendente |
| `titulacion_actagrado` | Acta de grado (etapa 8) | `expediente_id`, `nota_malla`, `nota_trabajo`, `nota_defensa`, `nota_grado`, `registrada_por_id`, `fecha` | `expediente_id` único; `nota_grado` = promedio de las tres notas |

### Tablas de Django

| Tabla | Objetivo |
| --- | --- |
| `auth_user` | Usuarios, contraseñas (con hash), estado activo, superusuario |
| `auth_group`, `auth_user_groups` | Roles del sistema (un grupo por rol) y su asignación a usuarios |
| `auth_permission`, `auth_group_permissions`, `auth_user_user_permissions` | Permisos del admin de Django (la aplicación usa grupos, no estos permisos) |
| `django_session` | Sesiones activas |
| `django_admin_log` | Acciones hechas desde el panel de administración |
| `django_content_type` | Catálogo interno de modelos |
| `django_migrations` | Migraciones aplicadas (0001 a 0018 en `titulacion`) |

### Migraciones de la aplicación

| Migración | Cambio |
| --- | --- |
| 0001 a 0004 | Esquema inicial, asignación de tutor, justificación y perfil docente |
| 0005 | Datos: expedientes con tutor asignado pasan a desarrollo |
| 0006 | Estados del diagrama, campo `tema`, tabla de historial |
| 0007 | Datos: conversión de estados antiguos y historial inicial |
| 0008 | Tabla de correos enviados |
| 0009 | Campo `nivel` del estudiante (los existentes quedan en 3) y tabla de verificación de aptitud |
| 0010 | Campos del flujo v2: fecha límite, notas, asesor, lectores, tribunal, fecha de defensa y tabla del acta de grado |
| 0011 | Datos: renombra estados (REGISTRADO → OPCION\_SELECCIONADA, APTO → IDONEO, NO\_APTO → NO\_IDONEO, CAMBIO\_OPCION → REPROBADO) |
| 0012 | Registro del estudiante: tipo de identificación, correo institucional, celular, `debe_cambiar_clave` |
| 0013 | Datos: carrera de los estudiantes con el nombre oficial del ITI |
| 0014 | Nivel limitado de 1 a 4 |
| 0015 | Datos: carrera de los docentes con el nombre oficial del ITI |
| 0016 | Campo `debe_cambiar_clave` del docente; los docentes que no tenían contraseña reciben su usuario como contraseña temporal |
| 0017 | Se elimina el estado `PLAN_NEGADO`; un expediente que estuviera en él vuelve a `OPCION_SELECCIONADA` para registrar su tema |
| 0018 | Tabla `ActaFirmada` para las actas firmadas en PDF |

> **ADVERTENCIA:** Las migraciones de datos 0005 y 0007 no tienen reversa (`noop`). Para volver atrás hay que restaurar un respaldo.

## 11. Modelo de datos

El expediente es el centro del modelo: une estudiante y convocatoria, y de él cuelgan historial, correos y asignación de tutor. Solo se muestran relaciones verificadas en el código.

```mermaid
erDiagram
    AUTH_USER ||--o| ESTUDIANTE : "perfil_estudiante"
    AUTH_USER ||--o| PERFIL_DOCENTE : "perfil_docente"
    AUTH_USER }o--o{ AUTH_GROUP : "roles"
    ESTUDIANTE ||--o{ EXPEDIENTE : "tiene"
    CONVOCATORIA ||--o{ EXPEDIENTE : "agrupa"
    EXPEDIENTE ||--o| VERIFICACION_APTITUD : "etapa 4"
    EXPEDIENTE ||--o{ HISTORIAL_EXPEDIENTE : "registra cambios"
    EXPEDIENTE ||--o{ CORREO_ENVIADO : "notifica"
    HISTORIAL_EXPEDIENTE ||--o{ CORREO_ENVIADO : "origina"
    EXPEDIENTE ||--o| ASIGNACION_TUTOR : "tutor PIG"
    EXPEDIENTE ||--o| ACTA_GRADO : "etapa 8"
    EXPEDIENTE ||--o{ ACTA_FIRMADA : "PDF firmados"
    AUTH_USER |o--o{ ACTA_FIRMADA : "subida por"
    EXPEDIENTE }o--o{ AUTH_USER : "tribunal"
    AUTH_USER |o--o{ EXPEDIENTE : "asesor / lectores"
    AUTH_USER |o--o{ ASIGNACION_TUTOR : "tutor propuesto / asignado / asignado por"
    AUTH_USER |o--o{ HISTORIAL_EXPEDIENTE : "usuario que cambia"
    AUTH_USER |o--o{ VERIFICACION_APTITUD : "verificado por"
```

### Reglas de negocio en el modelo

- **Transiciones:** `Expediente.TRANSICIONES` define qué estado puede seguir a cada uno; `cambiar_estado()` rechaza cualquier otro cambio y crea el registro de historial.
- **Modalidad:** los estados `SOLO_PIG` no se ofrecen al Complexivo y viceversa.
- **Nivel mínimo:** `Estudiante.NIVEL_MINIMO_TITULACION = 3`; `puede_iniciar_titulacion` lo evalúa y `services.inscribir_estudiante()` rechaza a quien no lo cumpla.
- **Aptitud:** `VerificacionAptitud.REQUISITOS` lista los cinco requisitos; `cumple_todo` es verdadero solo si todos están marcados y de eso depende IDONEO o NO\_IDONEO. Las horas son informativas.
- **Plazos:** `PLAZO_PIG` = EN\_DESARROLLO, PRORROGA\_1, PRORROGA\_2. La fecha límite inicial es de 6 meses y cada prórroga suma 3 meses (`MESES_PRORROGA`) a la fecha vigente; el tutor no puede calificar después de la fecha límite.
- **Notas:** `NOTA_MINIMA = 7` sobre 10 para teórico, tutor y lectores; la nota del trabajo es la del tutor (PIG) o la del teórico (Complexivo).
- **Actas firmadas:** solo PDF (se revisa la cabecera `%PDF-`) de hasta 5 MB. El estudiante sube la de selección en OPCION\_SELECCIONADA o PLAN\_APROBADO; `services.declarar_idoneidad()` la exige. La Secretaría sube la de grado en GRADUADO con acta registrada (opcional). Reemplazar crea una versión nueva y conserva las anteriores.
- **Acta de grado:** solo en DEFENSA\_PROGRAMADA y en la fecha de defensa o después; `nota_grado` es el promedio de malla, trabajo y defensa.
- **Asignación de tutor:** solo expedientes PIG en Idóneo o posterior; los tutores deben pertenecer al grupo TUTOR; el estado de la asignación debe ser coherente con sus campos. Se valida en `AsignacionTutor.clean()`, que se ejecuta en cada `save()`.

## 12. APIs y rutas HTTP

SIGET-ITI no expone una API REST ni JSON: sus 34 rutas devuelven páginas HTML (y descargas CSV y PDF) y se definen en `config/urls.py`. Todas, salvo `/login/` y `/registro/`, exigen sesión iniciada (`@login_required`); los formularios POST exigen token CSRF.

**Autenticación común:** cookie de sesión de Django (`sessionid`), guardada en la tabla `django_session`. **Headers:** los del navegador; no se usan headers propios.

**Códigos HTTP comunes:** `200` página mostrada · `302` redirección (a `/login/` sin sesión, o tras guardar con éxito) · `403` rol no autorizado (`PermissionDenied`) · `404` registro inexistente · `405` método no permitido.

| Método | Ruta | Nombre | Vista | Rol autorizado | Parámetros |
| --- | --- | --- | --- | --- | --- |
| GET, POST | `/login/` | `login` | `LoginView` de Django | Público | `username`, `password` |
| POST | `/logout/` | `logout` | `LogoutView` de Django | Con sesión | — |
| GET, POST | `/registro/` | `registro_estudiante` | `cuentas_views.registro_estudiante` | Público (con convocatoria vigente) | `tipo_identificacion`, `cedula`, `nombres`, `apellidos`, `correo`, `correo_institucional`, `celular`, `carrera`, `nivel` |
| GET, POST | `/cambiar-clave/` | `cambiar_clave` | `cuentas_views.cambiar_clave` | Con sesión | `old_password`, `new_password1`, `new_password2` |
| GET | `/sesion/mantener/` | `mantener_sesion` | `cuentas_views.mantener_sesion` | Con sesión | — (responde 204; renueva la sesión mientras el usuario trabaja) |
| GET | `/sesion/expirada/` | `sesion_expirada` | `cuentas_views.sesion_expirada` | Público | — (cierra la sesión y lleva a `/login/?expirada=1`) |
| GET, POST | `/admin/` | — | Admin de Django | Personal staff / superusuario | — |
| GET | `/` | `dashboard` | `views.dashboard` | Con sesión | — |
| GET | `/estudiantes/` | `estudiantes` | `views.lista_estudiantes` | Coordinador, Titulación, Secretaría | — |
| GET | `/convocatorias/` | `convocatorias` | `views.lista_convocatorias` | Coordinador, Titulación, Secretaría; Estudiante (solo abiertas) | — |
| GET, POST | `/convocatorias/nueva/` | `crear_convocatoria` | `views.crear_convocatoria` | Titulación | `nombre`, `fecha_inicio`, `fecha_fin` |
| GET, POST | `/convocatorias/<id>/editar/` | `editar_convocatoria` | `views.editar_convocatoria` | Titulación | Igual que crear |
| POST | `/convocatorias/<id>/estado/` | `cambiar_estado_convocatoria` | `views.cambiar_estado_convocatoria` | Titulación | — (alterna abierta/cerrada; GET → 405) |
| GET | `/convocatorias/<id>/inscritos/` | `inscritos_convocatoria` | `views.inscritos_convocatoria` | Coordinador, Titulación, Secretaría | — |
| GET | `/expedientes/` | `expedientes` | `views.lista_expedientes` | Coordinador, Titulación, Secretaría; Estudiante (solo propios) | Query: `estado`, `modalidad`, `convocatoria` |
| GET, POST | `/expedientes/inscripcion/` | `inscribir_estudiante` | `views.inscribir_estudiante` | Estudiante | `convocatoria`, `modalidad`, `tema` (obligatorio en PIG) |
| GET | `/expedientes/<id>/` | `detalle_expediente` | `views.detalle_expediente` | Coordinador, Titulación, Secretaría; Estudiante (propio) | — |
| GET, POST | `/expedientes/<id>/tema/` | `registrar_tema` | `views.registrar_tema` | Coordinador | `tema` |
| GET, POST | `/expedientes/<id>/aptitud/` | `verificar_aptitud` | `views.verificar_aptitud` (declaración de idoneidad) | Titulación | `malla_cumplida`, `practicas_cumplidas`, `horas_practicas`, `vinculacion_cumplida`, `horas_vinculacion`, `idioma_a2`, `sin_deudas`, `observaciones` |
| GET, POST | `/expedientes/<id>/proponer-tutor/` | `proponer_tutor` | `tutores_views.proponer_tutor` | Estudiante (propio; ajeno → 404) | `tutor_propuesto`, `justificacion_propuesta` |
| GET | `/tutores/asignaciones/` | `bandeja_tutores` | `tutores_views.bandeja_tutores` | Titulación | — |
| GET, POST | `/expedientes/<id>/asignar-tutor/` | `asignar_tutor` | `tutores_views.asignar_tutor` | Titulación | `tutor_asignado`, `fecha_limite`, `justificacion` |
| GET | `/tutores/mis-tutorias/` | `mis_tutorias` | `tutores_views.mis_tutorias` | Docente (tutor, asesor, lector o tribunal) | — |
| GET, POST | `/expedientes/<id>/etapa/<slug>/` | `registrar_etapa` | `etapas_views.registrar_etapa` | Según la etapa (tabla siguiente) | Según la etapa |
| GET | `/expedientes/<id>/acta-seleccion/` | `acta_seleccion` | `actas_views.acta_seleccion` | Quien puede ver el expediente | — |
| GET | `/expedientes/<id>/acta-grado/` | `acta_grado` | `actas_views.acta_grado` | Quien puede ver el expediente (404 si no hay acta) | — |
| POST | `/expedientes/<id>/actas-firmadas/<tipo>/` | `subir_acta_firmada` | `actas_views.subir_acta_firmada` | `seleccion`: el estudiante dueño; `grado`: Secretaría | `archivo` (multipart, PDF ≤ 5 MB) |
| GET | `/actas-firmadas/<id>/` | `ver_acta_firmada` | `actas_views.ver_acta_firmada` | Quien puede ver el expediente (otro estudiante → 403) | — (devuelve el PDF) |
| GET | `/reportes/seguimiento/` | `reporte_seguimiento` | `reportes_views.reporte_seguimiento` | Coordinador, Titulación, Secretaría | Query: `convocatoria`, `carrera`, `modalidad`, `formato=csv` |
| GET | `/docentes/` | `docentes` | `docentes_views.lista_docentes` | Titulación | Query: `buscar` |
| GET, POST | `/docentes/nuevo/` | `crear_docente` | `docentes_views.crear_docente` | Titulación | `username`, `first_name`, `last_name`, `email`, `carrera`, `especialidad`, `titulo_academico`, `disponible` |
| GET, POST | `/docentes/<id>/editar/` | `editar_docente` | `docentes_views.editar_docente` | Titulación | Igual que crear (sin cambiar `username`) |

### Etapas 5 a 8 (`<slug>` de `registrar_etapa`)

Cada etapa se declara una sola vez en el diccionario `ETAPAS` de `core/etapas_views.py`: estados en que aplica, modalidad, quién puede, formulario y servicio. `acciones_disponibles()` usa la misma tabla para mostrar los botones del detalle del expediente.

| Slug | Etapa | Estados | Modalidad | Quién | Campos | Servicio |
| --- | --- | --- | --- | --- | --- | --- |
| `nota-teorico` | 5 | IDONEO, SEGUNDA\_OPORTUNIDAD | Complexivo | Titulación | `nota` | `registrar_nota_teorico` |
| `asesor` | 5 | TEORICO\_APROBADO | Complexivo | Titulación | `asesor`, `fecha_limite` | `asignar_asesor` |
| `prorroga` | 5 | EN\_DESARROLLO, PRORROGA\_1 | PIG | Titulación | `fecha_limite`, `observacion` | `registrar_prorroga` |
| `reprobar-plazo` | 5 | PRORROGA\_2 | PIG | Titulación | `observacion` | `reprobar_por_plazo` |
| `nota-tutor` | 6 | PLAZO\_PIG | PIG | Tutor del expediente | `nota` | `registrar_nota_tutor` |
| `lectores` | 6 | APROBADO\_TUTOR | PIG | Titulación | `especialista`, `metodologico` | `asignar_lectores` |
| `nota-lector` | 6 | EN\_LECTURA | PIG | Lector sin nota registrada | `nota` | `registrar_nota_lector` |
| `tribunal` | 7 | APROBADO\_LECTORES, ASESOR\_ASIGNADO | Ambas | Titulación | `presidente`, `vocal_1`, `vocal_2`, `fecha_defensa` | `registrar_tribunal` |
| `acta` | 8 | DEFENSA\_PROGRAMADA | Ambas | Secretaría | `nota_malla`, `nota_defensa` | `registrar_acta_grado` |

> **NOTA:** El superusuario pasa todas las verificaciones de rol, excepto las exclusivas del Estudiante (inscribirse, proponer tutor) y del docente (Mis expedientes, notas de tutor y lector).

## 13. Integraciones

La única integración externa es el correo saliente; no hay conexión con sistemas del ITI (se trabaja con datos de prueba por decisión de la dueña del proceso).

| Aspecto | Correo informativo |
| --- | --- |
| Sistema | Servidor SMTP (por definir; por ejemplo, la cuenta institucional) |
| Objetivo | Avisar al estudiante cada cambio de estado; enviar el usuario al estudiante que se registra y al docente que registra Titulación; avisar a Titulación cuando el tutor aprueba el proyecto |
| Método | SMTP con TLS, puerto 587 por defecto (`EmailMultiAlternatives` de Django: HTML + texto) |
| Autenticación | Usuario y clave SMTP por variables de entorno |
| Datos enviados | Nombre del estudiante, convocatoria, opción, estado, fecha, observación, tema, tutor o asesor, fecha límite, fecha de defensa, tribunal y notas según la etapa. El correo de acceso indica el usuario y cuál es la contraseña temporal (identificación o nombre de usuario), sin escribirla |
| Datos recibidos | Ninguno |
| Frecuencia | Uno por cambio de estado |
| Timeout | 15 s |
| Reintentos | No hay reintento automático |
| Manejo de errores | El correo se envía tras confirmar la transacción (`transaction.on_commit`); un fallo no revierte el proceso, se registra en `titulacion_correoenviado` (`enviado = 0`, `error`) y se escribe en el log |
| Sin SMTP configurado | Se guarda como archivo `.log` (formato de correo) en `correos_enviados/` |

CDN de Bootstrap: los estilos se descargan de `cdn.jsdelivr.net` en el navegador del usuario; si falla, la aplicación funciona sin formato.

## 14. Servicios

El sistema corre como un único proceso Django; no hay servicios en segundo plano, colas ni tareas programadas.

| Servicio | Propósito | Puerto | Dependencias | Inicio | Estado esperado |
| --- | --- | --- | --- | --- | --- |
| Aplicación Django (`runserver`) | Atiende las peticiones web | 8000/TCP | Python, SQL Server, ODBC 17 | `manage.py runserver 8000` | Responde 200 en `/login/` |
| SQL Server (`MSSQL$SQLEXPRESS`) | Base de datos | Dinámico por defecto en instancias con nombre (no verificado) | Servicio de Windows | Automático con Windows | Servicio en ejecución |
| SQL Server Browser | Resolver la instancia por nombre desde otros equipos | 1434/UDP | — | Detenido hoy | Necesario solo para conexiones remotas por nombre |

- **Iniciar / detener la aplicación:** ejecutar `runserver`; detener con Ctrl+C en su consola.
- **Validar:** abrir `http://localhost:8000/login/`.
- **SQL Server:** `Get-Service 'MSSQL$SQLEXPRESS'`; reiniciar con `Restart-Service 'MSSQL$SQLEXPRESS'` (PowerShell como administrador).
- **Logs:** ver sección 16.

### Capa de servicios de negocio

Toda operación que cambia datos pasa por `titulacion/services.py`. Las funciones que modifican un registro existente abren una transacción y lo releen con bloqueo (`select_for_update`) y lanza `ValidationError` si una regla no se cumple.

| Función | Qué hace | Tablas que escribe |
| --- | --- | --- |
| `crear_convocatoria`, `alternar_convocatoria` | Crea cerrada; abre o cierra | `convocatoria` |
| `registrar_estudiante` | Exige convocatoria vigente, valida la cédula (módulo 10), crea el usuario (usuario = clave temporal = identificación), grupo ESTUDIANTE y perfil con `debe_cambiar_clave`; envía las credenciales | `auth_user`, `auth_user_groups`, `estudiante` |
| `perfil_con_clave_temporal`, `cambiar_clave_temporal` | Detectan y quitan la marca de cambio obligatorio del estudiante o del docente | `estudiante`, `perfildocente` |
| `inscribir_estudiante` | Exige nivel ≥ 3, revalida la convocatoria, crea el expediente en OPCION\_SELECCIONADA, historial y correo. En PIG exige el tema y pasa de inmediato a PLAN\_APROBADO («Plan aprobado en la asignatura Emprendimiento 1.») | `expediente`, `historialexpediente`, `correoenviado` |
| `cambiar_estado` | Único punto de cambio de estado: valida, guarda historial, programa el correo | `expediente`, `historialexpediente`, `correoenviado` |
| `registrar_tema` | Etapa 3: en OPCION\_SELECCIONADA guarda el tema y pasa a PLAN\_APROBADO; en otro estado no final solo corrige el tema y lo anota en `observaciones`. El plan no se niega | `expediente`, `historialexpediente`, `correoenviado` |
| `declarar_idoneidad` | Etapa 4: guarda el checklist en `verificacionaptitud` y declara IDONEO solo si cumple los cinco requisitos; si no, NO\_IDONEO con los pendientes en el historial | `expediente`, `historialexpediente`, `correoenviado` |
| `proponer_tutor` | Crea la solicitud de tutor | `asignaciontutor` |
| `asignar_tutor` | Asigna el tutor oficial con su fecha límite y pasa a EN\_DESARROLLO | `asignaciontutor`, `expediente`, `historialexpediente`, `correoenviado` |
| `registrar_nota_teorico`, `asignar_asesor` | Etapa 5 del Complexivo: nota con dos oportunidades; asesor y fecha del componente práctico | `expediente`, `historialexpediente`, `correoenviado` |
| `registrar_prorroga`, `reprobar_por_plazo` | Etapa 5 del PIG: hasta dos prórrogas posteriores a la fecha vigente; reprobado al vencer la segunda | `expediente`, `historialexpediente`, `correoenviado` |
| `registrar_nota_tutor`, `asignar_lectores`, `registrar_nota_lector` | Etapa 6 del PIG: nota del tutor dentro del plazo; dos lectores distintos entre sí y del tutor; cambia de estado cuando están las dos notas | `expediente`, `historialexpediente`, `correoenviado` |
| `registrar_tribunal` | Etapa 7: miembros sin repetir y fecha de defensa no pasada | `expediente`, `expediente_tribunal`, `historialexpediente`, `correoenviado` |
| `registrar_acta_grado` | Etapa 8: calcula la nota de grado y pasa a GRADUADO | `actagrado`, `expediente`, `historialexpediente`, `correoenviado` |
| `registrar_docente`, `actualizar_docente` | Crea el usuario con su nombre de usuario como contraseña temporal, grupo TUTOR, perfil con `debe_cambiar_clave` y envía el correo de acceso; o lo actualiza | `auth_user`, `auth_user_groups`, `perfildocente` |

## 15. Docker / Contenedores

No aplica: el proyecto no tiene `Dockerfile` ni `docker-compose`. Información no identificada en el código proporcionado.

## 16. Logs y monitoreo

El sistema no tiene configuración de logging propia (`LOGGING` no está definido en `settings.py`) ni herramienta de monitoreo: los registros salen por la consola del proceso y la trazabilidad funcional vive en la base de datos.

| Fuente | Ubicación | Contenido | Rotación |
| --- | --- | --- | --- |
| Consola de `runserver` | Salida estándar del proceso | Una línea por petición: fecha, método, ruta, código HTTP, tamaño; errores 500 con traza | Ninguna (no se guarda en archivo) |
| Errores de correo | Salida de error del proceso (logger `titulacion.notificaciones`) | Traza del fallo de envío | Ninguna |
| Historial funcional | Tabla `titulacion_historialexpediente` | Cada cambio de estado con fecha, usuario y observación | Permanente |
| Correos | Tabla `titulacion_correoenviado` | Cada envío con destinatarios, asunto, enviado sí/no y error | Permanente |
| Acciones del admin | Tabla `django_admin_log` | Altas, cambios y bajas hechas desde `/admin/` | Permanente |
| SQL Server | `ERRORLOG` de la instancia (`...\MSSQL14.SQLEXPRESS\MSSQL\Log`) | Arranque, errores, respaldos | La gestiona SQL Server |

**Cómo detectar problemas:**

- **Errores de aplicación:** líneas con código `500` en la consola; con `DEBUG = True` el navegador muestra la traza.
- **Correos fallidos:**

  ```sql
  SELECT fecha, destinatarios, asunto, error
  FROM titulacion_correoenviado
  WHERE enviado = 0
  ORDER BY fecha DESC;
  ```
- **Caída de la aplicación:** `/login/` no responde o el proceso terminó.
- **Problemas de conexión a la BD:** errores `pyodbc` / `OperationalError` en la consola.
- **Lentitud o consumo:** no hay métricas; usar el Administrador de tareas de Windows y las vistas de SQL Server (sección 21).

## 17. Seguridad

La seguridad se apoya en los mecanismos estándar de Django y en un control de roles centralizado en `core/permisos.py`; la configuración actual es de desarrollo y no es apta para producción.

- **Autenticación:** usuario y contraseña (`LoginView` de Django). Las contraseñas se guardan con hash; se aplican los cuatro validadores de contraseña de Django (similitud con el usuario, longitud mínima, contraseñas comunes, solo numéricas).
- **Autorización:** cada vista verifica el rol en el servidor con funciones de `core/permisos.py` y responde 403 si no corresponde. Los roles son grupos de Django: ESTUDIANTE, COORDINADOR, TITULACION, TUTOR, LECTOR, SECRETARIA. El menú usa los mismos permisos (`core/context_processors.py`), pero ocultar un menú no es la protección: la vista siempre valida.
- **Acceso a datos propios:** un estudiante solo ve sus expedientes; los filtros se aplican en la consulta.
- **Archivos subidos:** las actas firmadas se guardan fuera de `static/` con un nombre que pone el sistema, no se publican con URL directa y se descargan por una vista que aplica `puede_ver_expediente`. Solo se acepta PDF verificado por contenido y de hasta 5 MB. La carpeta `archivos/` está en `.gitignore` porque contiene datos personales.
- **Sesiones:** sesión en base de datos; el cierre de sesión es por POST.
- **Cierre por inactividad (10 minutos):**
  - En el servidor, la sesión vence a los 600 s sin peticiones (`SESSION_COOKIE_AGE`) y cada petición la renueva (`SESSION_SAVE_EVERY_REQUEST`).
  - En el navegador, `static/js/sesion.js` (incluido por `templates/sesion_inactividad.html` en `base.html` y en las actas) cuenta el tiempo desde la última renovación, compartido entre pestañas con `localStorage`. Mientras el usuario hace clic, escribe o se desplaza, llama a `/sesion/mantener/` como máximo una vez por minuto. Si ya pasaron los 10 minutos, el siguiente clic o tecla se bloquea, muestra «El tiempo de sesión ha expirado, por favor vuelva a iniciar sesión.» y lleva a `/sesion/expirada/`, que cierra la sesión.
  - Si la petición llega con la cookie de una sesión vencida (por ejemplo, sin JavaScript), `SesionExpiradaMiddleware` lleva a `/login/?expirada=1`, donde se muestra el mismo aviso.
- **CSRF:** todos los formularios POST llevan token; el middleware `CsrfViewMiddleware` está activo, igual que `XFrameOptionsMiddleware` (clickjacking).
- **Validación de entradas:** formularios de Django; filtros GET validados contra listas cerradas; consultas solo por ORM (sin SQL armado a mano).
- **Integridad:** transacciones y bloqueo de filas en las operaciones de negocio; claves únicas en BD; `PROTECT` en las claves foráneas.
- **Auditoría:** historial de estados y registro de correos, ambos de solo lectura en el admin.
- **Secretos:** las credenciales de BD y correo se leen de variables de entorno. La `SECRET_KEY` sigue escrita en el código.
- **Cifrado en tránsito:** el servidor de desarrollo usa HTTP sin cifrar; producción requiere HTTPS. El correo usa TLS.

> **RIESGO:** `DEBUG = True`, `SECRET_KEY` en el código y `ALLOWED_HOSTS` vacío. `manage.py check --deploy` debe pasar sin advertencias antes de cualquier despliegue.

## 18. Backup y recuperación

No existe una política de respaldo automatizada: solo hay un respaldo manual de SQL Server tomado el 17/10/2026 antes de la migración de estados. La base usa el modelo de recuperación `SIMPLE` (sin respaldos de log) y ocupa 16 MB.

| Qué respaldar | Cómo | Frecuencia recomendada |
| --- | --- | --- |
| Base `siget_iti` | `BACKUP DATABASE` completo a un archivo `.bak` | Diaria, y siempre antes de un despliegue o migración |
| Código fuente | Repositorio GitHub privado [AnySOlQ/SIGET-ITI](https://github.com/AnySOlQ/SIGET-ITI), rama `main` | En cada cambio |
| Configuración | Valores de las variables de entorno, en un gestor de secretos | En cada cambio |
| Actas firmadas (`archivos/`) | `manage.py respaldar_base` crea un `.zip` con el mismo nombre que el `.bak`; `restaurar_base` lo usa si está junto al `.bak` | Con cada respaldo de la base |
| `correos_enviados/` | Copia de carpeta (solo desarrollo) | No requerido |

Respaldo existente: `C:\Program Files\Microsoft SQL Server\MSSQL14.SQLEXPRESS\MSSQL\Backup\siget_iti_antes_estados.bak`.

**Tomar un respaldo:**

```bash
sqlcmd -S "localhost\SQLEXPRESS" -E -Q "BACKUP DATABASE siget_iti TO DISK = N'siget_iti_AAAAMMDD.bak' WITH INIT, CHECKSUM"
```

Sin ruta, el archivo queda en la carpeta `Backup` de la instancia. SQL Server Express no incluye SQL Server Agent, así que la frecuencia diaria debe programarse con el Programador de tareas de Windows.

**Validar un respaldo:**

```bash
sqlcmd -S "localhost\SQLEXPRESS" -E -Q "RESTORE VERIFYONLY FROM DISK = N'siget_iti_AAAAMMDD.bak'"
```

**Restaurar** (detenga antes la aplicación):

```bash
sqlcmd -S "localhost\SQLEXPRESS" -E -Q "ALTER DATABASE siget_iti SET SINGLE_USER WITH ROLLBACK IMMEDIATE; RESTORE DATABASE siget_iti FROM DISK = N'siget_iti_AAAAMMDD.bak' WITH REPLACE; ALTER DATABASE siget_iti SET MULTI_USER"
```

> **ADVERTENCIA:** `WITH REPLACE` sobrescribe la base actual. Se pierden los datos registrados después del respaldo.

**Recuperación ante desastre (equipo perdido):** instale el stack (sección 8, pasos 1 a 3), restaure el último `.bak`, configure las variables de entorno, ejecute `manage.py migrate` (no aplica nada si el respaldo ya tenía todas las migraciones), inicie el servicio y valide con el checklist de la sección 25. La retención de respaldos no está definida.

## 19. Mantenimiento

### Mantenimiento preventivo

| Tarea | Frecuencia sugerida | Cómo |
| --- | --- | --- |
| Respaldo de la base | Diaria | Sección 18 |
| Revisar correos no enviados | Semanal | Consulta de la sección 16 |
| Limpiar sesiones vencidas | Semanal | `manage.py clearsessions` |
| Estadísticas e índices | Mensual | `EXEC sp_updatestats;` en `siget_iti` |
| Espacio en disco | Mensual | Tamaño de la base (límite de 10 GB en Express) y carpeta `Backup` |
| Dependencias | Trimestral | Revisar actualizaciones de seguridad de Django 5.2 y `mssql-django` |
| Pruebas | En cada cambio | `manage.py test` (119 pruebas) |

### Mantenimiento correctivo

1. **Diagnosticar** con la consola de la aplicación, el `ERRORLOG` de SQL Server y la tabla `titulacion_correoenviado`.
2. **Recuperar** el servicio (sección 22).
3. **Corregir datos** solo desde el admin o con un respaldo previo; nunca editar `historialexpediente` ni `correoenviado`.
4. **Escalar** al equipo de desarrollo si el problema está en el código.

## 20. Troubleshooting

| Problema | Síntoma | Causa probable | Validación | Solución | Escalamiento |
| --- | --- | --- | --- | --- | --- |
| La app no inicia | `No Python at ...` al ejecutar | `.venv` creado en otro equipo | `type .venv\pyvenv.cfg` muestra otra ruta | Recrear el `.venv` (sección 8, pasos 2 y 3) | — |
| BD no disponible | Error `pyodbc` / `OperationalError` | Servicio `MSSQL$SQLEXPRESS` detenido | `Get-Service 'MSSQL$SQLEXPRESS'` | Iniciar el servicio | DBA |
| Driver no encontrado | `Data source name not found` | Falta ODBC Driver 17 | `Get-OdbcDriver` | Instalar el driver o ajustar `SIGET_DB_DRIVER` | Infraestructura |
| Login de BD falla | `Login failed for user` | El usuario de Windows no tiene acceso a la base | `sqlcmd -E -Q "SELECT SUSER_SNAME()"` | Conceder acceso o usar `SIGET_DB_USUARIO` | DBA |
| Error 400 Bad Request | Toda página responde 400 | Dominio no incluido en `ALLOWED_HOSTS` | Revisar la URL usada | Agregar el dominio a `ALLOWED_HOSTS` | Desarrollo |
| Páginas sin estilo | Sin colores ni formato | Sin acceso al CDN, o estáticos no servidos | Consola del navegador | Restaurar acceso; en producción configurar estáticos | Infraestructura |
| Usuario recibe 403 | «Acceso prohibido» | Rol faltante o incorrecto | Grupos del usuario en `/admin/` | Asignar el grupo correcto | — |
| Docente no puede entrar | Login rechazado | Ya cambió la contraseña temporal y la olvidó | `/admin/` → usuario | Asignar una nueva contraseña desde el admin | — |
| Correos no llegan | «No enviado» en el historial | SMTP mal configurado o caído | Consulta de la sección 16 | Corregir variables `SIGET_EMAIL_*` | Infraestructura |
| Correos no salen y no hay error | Archivos en `correos_enviados/` | `SIGET_EMAIL_SERVIDOR` vacío | Variable de entorno | Configurar SMTP | — |
| No aparece el formulario de registro | «No hay una convocatoria de titulación abierta» | Ninguna convocatoria abierta con hoy dentro del período | Convocatorias | Abrir la convocatoria | — |
| La Secretaría no puede guardar el acta | «El acta se registra en la fecha de defensa…» | Aún no llega la fecha de defensa | `fecha_defensa` del expediente | Registrar el acta ese día o después | — |
| No se puede borrar un registro | `ProtectedError` | Claves foráneas `PROTECT` | Registros relacionados | Es intencional: no se borra trazabilidad | Desarrollo |
| Cambio de estado rechazado | «No se puede pasar de X a Y» | Transición no permitida | `Expediente.TRANSICIONES` | Seguir el flujo del diagrama | Desarrollo |
| Puerto ocupado | `Error: That port is already in use` | Otro proceso en 8000 | `netstat -ano` | Detener el proceso o usar otro puerto | — |

## 21. Rendimiento

No hay métricas ni límites de rendimiento definidos; con 16 MB de datos el sistema no presenta problemas en desarrollo. Para revisar la base:

```sql
-- Consultas más costosas en CPU
SELECT TOP 10 total_worker_time / execution_count AS cpu_promedio, execution_count, SUBSTRING(t.text, 1, 200) AS consulta
FROM sys.dm_exec_query_stats s CROSS APPLY sys.dm_exec_sql_text(s.sql_handle) t
ORDER BY cpu_promedio DESC;

-- Bloqueos activos
SELECT session_id, blocking_session_id, wait_type, wait_time FROM sys.dm_exec_requests WHERE blocking_session_id <> 0;

-- Conexiones abiertas a la base
SELECT COUNT(*) FROM sys.dm_exec_sessions WHERE database_id = DB_ID('siget_iti');
```

Las operaciones de negocio usan `select_for_update` (bloqueo de fila) dentro de transacciones cortas; un bloqueo prolongado indicaría una transacción que no terminó. CPU, RAM y disco del servidor se revisan con las herramientas de Windows.

## 22. Procedimientos de recuperación

| Escenario | Diagnóstico y validación | Acción y recuperación | Validación posterior | Escalamiento |
| --- | --- | --- | --- | --- |
| Aplicación caída | `/login/` no responde; el proceso no está en ejecución | Revisar la última traza en consola; reiniciar con `runserver` | `/login/` responde 200 | Desarrollo si vuelve a caer |
| Base de datos no disponible | Errores `pyodbc`; servicio detenido | `Start-Service 'MSSQL$SQLEXPRESS'`; si la base está dañada, restaurar respaldo | `manage.py check` y abrir un expediente | DBA |
| Disco lleno | Errores de escritura en SQL Server | Liberar espacio; mover respaldos antiguos | Nuevo respaldo exitoso | Infraestructura |
| Error de autenticación masivo | Nadie puede iniciar sesión | Revisar conexión a BD y tabla `django_session`; `SECRET_KEY` cambiada invalida las sesiones | Login de un usuario de prueba | Desarrollo |
| Integración de correo caída | Correos «No enviado» | Verificar servidor SMTP y credenciales; el proceso sigue funcionando | Nuevo cambio de estado con correo «Enviado» | Infraestructura |

> **NOTA:** Los correos fallidos no se reenvían solos; hoy no existe función de reenvío (ver recomendaciones).

## 23. Despliegue

No existe un ambiente de producción ni un proceso de despliegue definido. Este es el procedimiento mínimo que corresponde a la tecnología usada; requiere antes resolver los puntos críticos de la sección 28 (`DEBUG`, `SECRET_KEY`, `ALLOWED_HOSTS`, servidor de aplicación y archivos estáticos).

1. **Preparación:** confirmar la versión a desplegar y que `manage.py test` pase completo.
2. **Backup:** tomar un respaldo de `siget_iti` (sección 18) y anotar su nombre.
3. **Versionado:** identificar la versión del código (commit y etiqueta en el repositorio GitHub).
4. **Deploy del código:** copiar el código nuevo e instalar dependencias con `pip install -r requirements.txt`.
5. **Migraciones:** revisar qué se aplicará y aplicarlo:

   ```bash
   .venv/Scripts/python.exe manage.py showmigrations titulacion
   .venv/Scripts/python.exe manage.py migrate
   ```
6. **Verificación de seguridad:** `manage.py check --deploy` sin advertencias.
7. **Reinicio** del proceso de la aplicación.
8. **Smoke test:** checklist de la sección 25.

## 24. Rollback

Se ejecuta rollback cuando, tras un despliegue, el smoke test falla o aparecen errores que impiden operar.

- **Prerrequisitos:** el respaldo tomado en el paso 2 del despliegue y la versión anterior del código.
- **Procedimiento:**
  1. Detener la aplicación.
  2. Restaurar el código de la versión anterior.
  3. Restaurar la base desde el respaldo (sección 18). Es obligatorio si se aplicaron migraciones de datos: 0005 y 0007 no se pueden revertir con `migrate`.
  4. Iniciar la aplicación.
- **Validación:** checklist de la sección 25 y `showmigrations` coherente con el código restaurado.
- **Riesgos:** se pierden los datos registrados entre el respaldo y el rollback, y los correos ya enviados en ese lapso no se pueden deshacer.

## 25. QA y pruebas

El proyecto tiene 119 pruebas automatizadas de Django que se ejecutan contra una base temporal en SQL Server (`test_siget_iti`), creada y borrada en cada corrida. No hay pruebas de API (no existe API) ni de rendimiento. Además, la versión 1.0 se verificó abriendo 12 915 páginas con los 36 usuarios de los datos de desarrollo, sin errores 500, y se probaron en el navegador el primer ingreso del docente y el cierre por inactividad (clic, tecla, uso antes de los 10 minutos y sesión vencida en el servidor).

```bash
.venv/Scripts/python.exe manage.py test
```

| Archivo | Grupo | Qué cubre |
| --- | --- | --- |
| `titulacion/tests.py` | `TransicionesExpedienteTests` | Caminos PIG y Complexivo, segunda oportunidad, estados finales, saltos prohibidos, separación por modalidad, historial |
| `titulacion/tests.py` | `ServiciosTests` | Inscripción, convocatoria cerrada, PIG inscrito con plan aprobado y tema obligatorio, tema del Complexivo, corrección de tema, el plan no se niega, idoneidad, solicitud de tutor única |
| `titulacion/tests.py` | `EtapasSeleccionEIdoneidadTests` | Nivel menor a 3 rechazado, checklist completo e incompleto |
| `titulacion/tests.py` | `EtapasFlujoV2Tests` | Teórico, asesor, prórrogas, plazo vencido, tutor, lectores, tribunal, acta y nota de grado |
| `titulacion/tests.py` | `NotificacionesTests` | Un mensaje por estado, envío tras confirmar, alerta a Titulación, fallos registrados |
| `core/tests.py` | `FlujoExpedienteVistasTests`, `EtapasVistasTests` | Pantallas de cada etapa y botones según rol y estado |
| `core/tests.py` | `PermisosTests`, `PrepararDemoTests` | Matriz de acceso por rol, menú, reinicio de la demo |
| `core/tests.py` | `RegistroEstudianteTests` | Registro, cédula inválida, sin convocatoria, cambio de contraseña obligatorio |
| `core/tests.py` | `ActasYReporteTests`, `CarreraDocenteTests` | Actas, acceso a actas ajenas, reporte, CSV, carrera del docente |
| `core/tests.py` | `AccesoDocenteTests` | Correo de acceso del docente y cambio de contraseña obligatorio |
| `core/tests_validaciones.py` | 4 grupos | Datos incorrectos en formularios, reglas de fechas, lectores y acta, cambio de clave, acciones de otro rol |
| `core/tests_sesion.py` | `CierrePorInactividadTests` | 10 minutos, renovación, aviso, cierre de sesión y nuevo ingreso |
| `core/tests_flujo_completo.py` | `FlujoCompletoTests` | Todo el proceso por las pantallas, de la convocatoria al acta de grado, para PIG y Complexivo, incluidos los correos |

### Checklist posterior al despliegue

- [ ] `manage.py check` sin errores.
- [ ] `manage.py showmigrations` sin migraciones pendientes.
- [ ] `/login/` responde y permite iniciar sesión con un usuario de prueba.
- [ ] El menú muestra las opciones correctas para Estudiante, Coordinador y Titulación.
- [ ] Abrir **Expedientes** y el detalle de uno: se ve el historial.
- [ ] Realizar un cambio de estado de prueba: aparece en el historial y el correo figura «Enviado».
- [ ] Los estilos cargan (Bootstrap y `styles.css`).
- [ ] Sin errores 500 en la consola.

## 26. Dependencias

| Dependencia | Tipo | Versión | Uso | Criticidad | Impacto si falla |
| --- | --- | --- | --- | --- | --- |
| Python | Runtime | 3.12.10 | Ejecuta la aplicación | Crítica | El sistema no inicia |
| Django | Framework | 5.2.18 | Todo el backend | Crítica | El sistema no inicia |
| mssql-django | Librería | 1.8.0 | Conexión Django ↔ SQL Server | Crítica | Sin acceso a datos |
| pyodbc | Librería | 5.3.0 | Driver Python ODBC | Crítica | Sin acceso a datos |
| ODBC Driver 17 for SQL Server | Driver del SO | 17 | Conexión a SQL Server | Crítica | Sin acceso a datos |
| SQL Server Express | Base de datos | 2017 (14.0.2140.2) | Almacenamiento | Crítica | Sistema inoperable |
| Servidor SMTP | Servicio externo | Por definir | Correos informativos | Alta | El proceso avanza, pero el estudiante no recibe avisos |
| CDN jsDelivr (Bootstrap 5.3.3) | Servicio externo | 5.3.3 | Estilos | Baja | Páginas sin formato |
| asgiref, sqlparse, pytz, tzdata | Librerías | 3.12.1, 0.6.0, 2026.5, 2026.5 | Soporte de Django y del conector | Media | Fallos de arranque o de zona horaria |

> **NOTA:** `mssql-django` 2.x exige Django 6; el proyecto fija la serie 1.x para seguir en Django 5.2.

## 27. Limitaciones conocidas

- Las actas usan un formato propio hasta recibir el formato oficial del ITI; la ciudad está fija en «Quito».
- Solo se registra la nota final de cada rúbrica; las rúbricas no se cargan en el sistema.
- El perfil del estudiante duplica nombres y correo que ya están en `auth_user`. Los estudiantes migrados quedaron con nivel 3 por defecto.
- La verificación de aptitud y las demás decisiones no se pueden corregir desde la interfaz.
- No hay recuperación de contraseña desde la pantalla de inicio: el Administrador asigna una nueva.
- No hay reenvío de correos fallidos.
- El panel de control muestra cifras globales a todos los roles.
- Dos expedientes demo (#1 y #7) están en «En desarrollo con tutor» sin tutor asignado, heredado de los datos de prueba.
- Sin archivos estáticos para producción (`STATIC_ROOT`) ni servidor de aplicación.

## 28. Auditoría técnica

### Crítico

- **Configuración de desarrollo:** `DEBUG = True`, `SECRET_KEY` en el código, `ALLOWED_HOSTS` vacío.
- **Datos sensibles fuera de la base:** `datos_sqlite.json`, `db.sqlite3` y `db.sqlite3.respaldo` contienen usuarios y hashes de contraseña en una carpeta sincronizada con OneDrive. Ya están excluidos de Git, pero siguen en disco.

> **NOTA:** El riesgo de no tener control de versiones quedó resuelto el 17/10/2026: el código está en el repositorio privado [AnySOlQ/SIGET-ITI](https://github.com/AnySOlQ/SIGET-ITI).

### Alto

- **Sin respaldos programados** y un solo respaldo manual en el mismo equipo (punto único de falla).
- **Contraseña de demostración escrita en el código** (`crear_demo`, `cargar_demo`).
- **Sin servidor de aplicación ni HTTPS** para producción.

### Medio

- Sin configuración de logging ni rotación; los errores solo se ven en consola.
- Correos fallidos sin reintento ni reenvío.
- `.venv` dentro de OneDrive: se sincroniza y se rompe al cambiar de equipo.
- Datos de estudiante duplicados entre `titulacion_estudiante` y `auth_user`.
- El grupo LECTOR existe sin uso: los lectores se eligen entre los docentes (grupo TUTOR).

### Bajo

- Dependencia de CDN para los estilos.
- El panel muestra cifras globales a todos los roles.

## 29. Recomendaciones

| Prioridad | Problema | Recomendación | Beneficio | Riesgo |
| --- | --- | --- | --- | --- |
| 1 | Archivos con datos sensibles | Eliminar o mover fuera de OneDrive `datos_sqlite.json` y los `db.sqlite3*` | Elimina exposición de hashes | Perder el respaldo SQLite (ya existe el `.bak`) |
| 2 | Configuración insegura | Leer `SECRET_KEY`, `DEBUG` y `ALLOWED_HOSTS` de variables de entorno | Apto para desplegar | Ninguno |
| 3 | Sin respaldos | Tarea programada diaria con `sqlcmd` y copia fuera del equipo | Recuperación ante pérdida | Espacio en disco |
| 4 | Contraseña olvidada | Restablecimiento de contraseña por correo | Menos trabajo para el Administrador | Requiere SMTP |
| 5 | Correos sin reenvío | Acción de reenvío para registros con `enviado = 0` | Cumple el requisito obligatorio de correos | Duplicados si se reenvía dos veces |
| 6 | Logs solo en consola | Configurar `LOGGING` a archivo con rotación | Diagnóstico posterior | Ninguno |
| 7 | Despliegue | Definir servidor (p. ej. Azure, mencionado por la docente), servidor de aplicación y estáticos | Sistema accesible para el ITI | Costo del crédito Azure |
| Hecho | Sin control de versiones | Repositorio GitHub privado con `.gitignore` | Historial y trabajo en equipo demostrable | — |

## 30. Glosario técnico

| Término | Significado |
| --- | --- |
| Expediente | Registro del proceso de un estudiante en una convocatoria; tiene un estado |
| Transición | Cambio permitido de un estado a otro, definido en `Expediente.TRANSICIONES` |
| PIG | Proyecto Integrador de Grado |
| MVT | Modelo–Vista–Plantilla: patrón de Django (datos, lógica de petición, HTML) |
| ORM | Capa de Django que traduce clases Python a tablas y consultas SQL |
| Migración | Archivo que crea o modifica tablas, o transforma datos, de forma versionada |
| Servicio | Función de `titulacion/services.py` que aplica una regla de negocio en una transacción |
| `select_for_update` | Bloqueo de fila mientras dura la transacción, para evitar dos cambios simultáneos |
| `on_commit` | Acción que se ejecuta solo si la transacción se confirma (usada para el correo) |
| Context processor | Función que agrega datos (rol, permisos) a todas las plantillas |
| CSRF | Ataque que envía formularios desde otro sitio; Django lo bloquea con un token |
| `PROTECT` | Regla de clave foránea que impide borrar un registro referenciado |
| ODBC | Estándar de conexión a bases de datos usado para llegar a SQL Server |
| SMTP | Protocolo de envío de correo |

## 31. Anexos e información pendiente de validación

### Comandos rápidos

| Tarea | Comando |
| --- | --- |
| Iniciar | `.venv/Scripts/python.exe manage.py runserver 8000` |
| Verificar configuración | `.venv/Scripts/python.exe manage.py check` |
| Ver migraciones | `.venv/Scripts/python.exe manage.py showmigrations` |
| Aplicar migraciones | `.venv/Scripts/python.exe manage.py migrate` |
| Pruebas | `.venv/Scripts/python.exe manage.py test` |
| Crear administrador | `.venv/Scripts/python.exe manage.py createsuperuser` |
| Limpiar sesiones | `.venv/Scripts/python.exe manage.py clearsessions` |
| Usar SQLite temporalmente (PowerShell) | `$env:SIGET_DB_MOTOR = 'sqlite'` |
| Estado de SQL Server | `Get-Service 'MSSQL$SQLEXPRESS'` |

### Ejemplo de variables para SMTP (PowerShell)

```text
$env:SIGET_EMAIL_SERVIDOR = 'smtp.ejemplo.edu.ec'
$env:SIGET_EMAIL_PUERTO = '587'
$env:SIGET_EMAIL_USUARIO = 'notificaciones@ejemplo.edu.ec'
$env:SIGET_EMAIL_CLAVE = '<VALOR_SECRETO>'
$env:SIGET_EMAIL_REMITENTE = 'SIGET-ITI <notificaciones@ejemplo.edu.ec>'
```

### Información pendiente de validación

| Pendiente | Dónde obtenerlo |
| --- | --- |
| Infraestructura de QA y producción (servidor, SO, CPU, RAM, dominio, puertos) | TI del ITI / decisión de despliegue (Azure fue sugerido por la docente) |
| Servidor SMTP y cuenta remitente oficial | TI del ITI |
| Servidor de aplicación y web para producción | Equipo de desarrollo |
| Política de retención de respaldos | Unidad de Titulación / TI |
| Repositorio GitHub oficial | Docente asesora (indicó que compartiría uno; mientras tanto el código está en AnySOlQ/SIGET-ITI, privado) |
| Puerto TCP de la instancia SQL Server | Administrador de configuración de SQL Server |
| Gestor de base definitivo de la institución | ITI (la docente pidió un diseño independiente del gestor) |
| Formato oficial del acta de selección y del acta de grado | Docente asesora / Unidad de Titulación |
