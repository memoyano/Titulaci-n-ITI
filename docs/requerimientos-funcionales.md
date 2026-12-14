# SIGET-ITI — Especificación de Requerimientos Funcionales

17/10/2026 · Anaís Olivares y Cornelio Williams

## 1. Información general

| Dato | Valor |
| --- | --- |
| Proyecto | Desarrollo de una aplicación web para la gestión del proceso de titulación del Instituto Tecnológico Internacional Universitario ITI |
| Sistema | SIGET-ITI |
| Documento | Especificación de Requerimientos Funcionales |
| Versión | 0.1 |
| Autores | Anaís Olivares y Cornelio Williams |
| Dueña del proceso | Docente asesora, en representación de la Unidad de Titulación del ITI |
| Estado | Borrador para revisión de la docente asesora |

> **NOTA:** La docente indicó que enviaría un formato oficial de requerimiento funcional. Al no recibirlo, este documento sigue una estructura estándar (identificador, actor, descripción, entradas, salidas, reglas, prioridad) y se adaptará cuando llegue el formato.

### Control de versiones

| Versión | Fecha | Autor | Cambio |
| --- | --- | --- | --- |
| 0.1 | 17/10/2026 | Anaís Olivares y Cornelio Williams | Primera versión, a partir de la asesoría del 11/10/2026 y del diagrama de flujo con actores |

## 2. Introducción

Este documento define qué debe hacer SIGET-ITI para automatizar el proceso de titulación del ITI por el camino feliz, desde el registro del estudiante en la convocatoria hasta la emisión del acta de grado.

### 2.1 Propósito

Establecer un acuerdo verificable entre la dueña del proceso y el equipo de desarrollo sobre las funciones del sistema, sus reglas y su prioridad. Cada requerimiento tiene un identificador que se usa en el diseño, las pruebas y la defensa.

### 2.2 Problema

El ITI no tiene automatizado el proceso de titulación: no hay trazabilidad, los datos están dispersos y no se puede saber en qué estado está el proceso de cada estudiante.

### 2.3 Alcance

**Incluye:** registro en la convocatoria y elección de opción; aprobación del plan; verificación de aptitud; desarrollo del Proyecto Integrador (tutor, plazos, prórrogas, rúbricas, lectores) y del Examen Complexivo (notas del teórico); defensa, nota de grado y acta; correos informativos en cada etapa; reportes para autoridades.

**No incluye**, por decisión de la dueña del proceso:

- Conexión con los sistemas académicos del ITI: se trabaja con datos de prueba.
- Carga de otros archivos (documento de tesis, rúbricas). Las actas firmadas sí se suben (ver 8.1).
- Bitácora de tutorías.
- Emisión e impresión de títulos y registro en el sistema nacional.

### 2.4 Fuentes

- Asesoría del componente práctico del 11/10/2026 (transcripción completa).
- Diagrama de flujo con actores del proceso de titulación (`diagrama_flujo_titulacion_detallado`).
- Versión actual del sistema SIGET-ITI.

### 2.5 Definiciones

| Término | Significado |
| --- | --- |
| Convocatoria | Período de titulación, nombrado por período académico (por ejemplo, 2026-2027) |
| Expediente | Registro del proceso de un estudiante en una convocatoria |
| PIG | Proyecto Integrador de Grado |
| Complexivo | Examen Complexivo: componente teórico y componente práctico |
| Aptitud | Etapa en la que la Unidad de Titulación verifica que el estudiante cumple los requisitos |
| Rúbrica | Instrumento de calificación por indicadores que llena el tutor o el lector |
| Camino feliz | Flujo en el que cada paso termina bien; solo se controlan los casos básicos por nota |
| RF / RN / RNF | Requerimiento funcional / Regla de negocio / Requerimiento no funcional |

## 3. Actores

Siete actores intervienen en el proceso, los mismos carriles del diagrama de flujo. Todos los actores humanos ingresan con usuario y contraseña.

| Actor | Responsabilidad en el proceso | Etapas |
| --- | --- | --- |
| Estudiante | Se registra en la convocatoria, elige su opción de titulación y consulta el avance de su expediente | 1, 3A |
| Coordinador de carrera | Registra el tema y el resultado del plan (aprobado o negado) | 1 |
| Unidad de Titulación | Gestiona convocatorias y docentes; verifica la aptitud; asigna tutor y lectores; registra plazos, prórrogas y notas del teórico; fija la fecha de defensa | 2, 3A, 3B, 4 |
| Docente tutor | Acompaña el Proyecto Integrador y califica su rúbrica | 3A |
| Docentes lectores | Lector especialista (de la carrera) y lector metodológico (formato); califican su rúbrica | 3A |
| Secretaría de carrera | Registra las notas el día de la defensa y obtiene el acta de grado | 4 |
| Sistema | Valida reglas, guarda la trazabilidad, envía correos, calcula la nota de grado y genera las actas | Todas |

Además existe el rol **Administrador**, que crea usuarios y asigna roles; no participa en las decisiones del proceso.

## 4. Requerimientos funcionales

Son 27 requerimientos, agrupados por etapa del diagrama de flujo. Cada uno indica su actor, entradas, resultado, reglas de negocio (sección 5), prioridad y estado actual de implementación.

### 4.1 Acceso y administración

#### RF-01 Iniciar y cerrar sesión

| Campo | Detalle |
| --- | --- |
| Actor | Todos los actores humanos |
| Descripción | El sistema permite ingresar con usuario y contraseña y cerrar la sesión de forma segura |
| Entradas | Usuario, contraseña |
| Resultado | Acceso al panel con las opciones de su rol; al cerrar sesión vuelve a la pantalla de ingreso |
| Prioridad | Alta |
| Estado | Implementado (falta recuperación de contraseña) |

#### RF-02 Controlar el acceso por rol

| Campo | Detalle |
| --- | --- |
| Actor | Sistema |
| Descripción | Cada pantalla y acción solo está disponible para los roles autorizados; el estudiante solo ve sus propios expedientes |
| Entradas | Usuario autenticado y su rol |
| Resultado | Menú según el rol; acceso denegado a lo no autorizado |
| Prioridad | Alta |
| Estado | Implementado |

#### RF-03 Gestionar convocatorias

| Campo | Detalle |
| --- | --- |
| Actor | Unidad de Titulación |
| Descripción | Crear, editar, abrir y cerrar convocatorias, y consultar los inscritos de cada una |
| Entradas | Nombre del período académico, fecha de inicio, fecha de fin |
| Resultado | Convocatoria registrada; queda cerrada hasta que se abra |
| Reglas | RN-03, RN-04 |
| Prioridad | Alta |
| Estado | Implementado |

#### RF-04 Gestionar docentes

| Campo | Detalle |
| --- | --- |
| Actor | Unidad de Titulación |
| Descripción | Registrar y editar docentes con su carrera, especialidad, título y disponibilidad para tutorías o lecturas |
| Entradas | Usuario, nombres, apellidos, correo, carrera, especialidad, título académico, disponibilidad |
| Resultado | Docente disponible en las listas de selección de tutor y lectores |
| Reglas | RN-18 |
| Prioridad | Alta |
| Estado | Parcial (el docente se crea sin contraseña y aún no tiene forma de activar su acceso) |

#### RF-05 Mantener los datos del estudiante

| Campo | Detalle |
| --- | --- |
| Actor | Administrador |
| Descripción | Registrar a cada estudiante con cédula, apellidos, nombres, carrera, nivel y correo. Son datos de prueba, porque no hay conexión con el sistema académico del ITI |
| Entradas | Cédula, apellidos, nombres, carrera, nivel, correo |
| Resultado | Estudiante habilitado para usar el sistema |
| Prioridad | Alta |
| Estado | Implementado (desde el panel de administración) |

#### RF-06 Consultar expedientes

| Campo | Detalle |
| --- | --- |
| Actor | Coordinador, Unidad de Titulación, Secretaría; Estudiante (solo los suyos) |
| Descripción | Listar expedientes con filtros y ver el detalle de cada uno: datos, etapa, estado, tema, tutor e historial |
| Entradas | Filtros: estado, modalidad, convocatoria |
| Resultado | Lista y detalle del expediente |
| Prioridad | Alta |
| Estado | Implementado |

### 4.2 Etapa 1: Registro en la convocatoria

Ocurre en Emprendimiento Tecnológico 1 (tercer nivel) y termina con el plan aprobado o negado.

#### RF-07 Mostrar los datos del estudiante y validar su nivel

| Campo | Detalle |
| --- | --- |
| Actor | Estudiante, Sistema |
| Descripción | Al ingresar al registro, el sistema muestra cédula, apellidos y nombres, carrera y nivel, y verifica que el nivel sea 3 o mayor |
| Entradas | Usuario autenticado |
| Resultado | Con nivel ≥ 3 habilita el registro; con nivel 1 o 2 informa que aún no puede registrarse |
| Reglas | RN-01 |
| Prioridad | Alta |
| Estado | Implementado |

#### RF-08 Registrarse en la convocatoria y elegir la opción de titulación

| Campo | Detalle |
| --- | --- |
| Actor | Estudiante |
| Descripción | El estudiante elige una convocatoria abierta y su opción: Proyecto Integrador de Grado o Examen Complexivo |
| Entradas | Convocatoria, opción de titulación |
| Resultado | Expediente creado en estado «Registrado en la convocatoria»; correo de confirmación |
| Reglas | RN-01, RN-02, RN-03, RN-14, RN-15 |
| Prioridad | Alta |
| Estado | Implementado |

#### RF-09 Generar y enviar el acta de selección de opción

| Campo | Detalle |
| --- | --- |
| Actor | Sistema |
| Descripción | Al registrarse, el sistema genera el formato del acta de selección de opción de titulación con los datos del estudiante y lo envía por correo. El correo dice, por ejemplo: «Estimado/a…, usted se ha registrado en la convocatoria 2026-2027 y ha seleccionado…» |
| Entradas | Datos del expediente |
| Resultado | Acta en formato imprimible adjunta al correo de registro |
| Reglas | RN-14 |
| Prioridad | Media |
| Estado | Pendiente (el correo de registro ya se envía; falta el acta) |

#### RF-10 Registrar el tema y el resultado del plan

| Campo | Detalle |
| --- | --- |
| Actor | Coordinador de carrera |
| Descripción | Al final del módulo, el Coordinador registra, estudiante por estudiante, el tema del trabajo y si el plan quedó aprobado o negado |
| Entradas | Tema, resultado (aprobado / negado), observación opcional |
| Resultado | Expediente en «Plan aprobado» (pasa a la etapa 2) o «Plan negado» (fin en la convocatoria); correo al estudiante |
| Reglas | RN-05, RN-14, RN-15, RN-16 |
| Prioridad | Alta |
| Estado | Implementado |

### 4.3 Etapa 2: Aptitud

Ocurre al iniciar Emprendimiento Tecnológico 2, normalmente en el módulo 2. La verificación es manual: la Unidad de Titulación revisa cada requisito en el sistema académico o en la documentación y lo marca en SIGET-ITI.

#### RF-11 Buscar al estudiante registrado

| Campo | Detalle |
| --- | --- |
| Actor | Unidad de Titulación |
| Descripción | Encontrar al estudiante por número de cédula o en el listado de registrados de la convocatoria |
| Entradas | Cédula, o filtros de convocatoria y estado |
| Resultado | Expediente del estudiante listo para verificar |
| Prioridad | Media |
| Estado | Parcial (hay listado con filtros; falta la búsqueda por cédula) |

#### RF-12 Verificar los requisitos de aptitud

| Campo | Detalle |
| --- | --- |
| Actor | Unidad de Titulación |
| Descripción | Marcar con una casilla cada requisito cumplido, con el número de horas al lado cuando aplique, y registrar una observación |
| Entradas | Malla cumplida hasta el primer módulo de cuarto nivel; prácticas preprofesionales (y horas); vinculación con la sociedad (y horas, 96 en la carrera); certificación de idioma A2; sin deudas con la institución; observación |
| Resultado | «Apto» si cumple los cinco requisitos (pasa a la etapa 3) o «No apto» (fin del proceso; el retiro de la asignatura ocurre fuera del sistema). Se guarda la fecha de la verificación y se envía un correo con el resultado |
| Reglas | RN-06, RN-14, RN-15, RN-16 |
| Prioridad | Alta |
| Estado | Implementado |

### 4.4 Etapa 3A: Desarrollo del Proyecto Integrador de Grado

Es el camino largo: tutor, plazo de 6 meses con hasta dos prórrogas, rúbrica del tutor y revisión de dos lectores. Cada calificación controla el avance con nota mínima de 7.

#### RF-13 Proponer tutor

| Campo | Detalle |
| --- | --- |
| Actor | Estudiante |
| Descripción | El estudiante puede sugerir un docente tutor con una justificación, o dejar la decisión a la Unidad de Titulación |
| Entradas | Docente propuesto (opcional), justificación |
| Resultado | Solicitud pendiente en la bandeja de Titulación |
| Reglas | RN-07, RN-18 |
| Prioridad | Baja |
| Estado | Implementado (propuesta del equipo; no se mencionó en la asesoría, debe validarse) |

#### RF-14 Asignar tutor y fecha límite de entrega

| Campo | Detalle |
| --- | --- |
| Actor | Unidad de Titulación |
| Descripción | Buscar al docente en una lista y asignarlo como tutor. El sistema registra la fecha y hora de asignación y calcula la fecha límite de entrega: 6 meses después |
| Entradas | Docente tutor, observación opcional |
| Resultado | Expediente «En desarrollo con tutor»; correo al estudiante con el tutor asignado y la fecha de entrega |
| Reglas | RN-07, RN-08, RN-14, RN-15 |
| Prioridad | Alta |
| Estado | Parcial (la asignación funciona; falta la fecha límite) |

#### RF-15 Registrar prórrogas y cambio de opción

| Campo | Detalle |
| --- | --- |
| Actor | Unidad de Titulación |
| Descripción | Si el estudiante no entregó a tiempo, registrar una prórroga de 3 meses con su nueva fecha. Si tras la segunda prórroga no entrega, registrar que debe cambiar de opción de titulación |
| Entradas | Expediente, decisión (prórroga o cambio de opción) |
| Resultado | Nueva fecha límite y correo; o expediente en «Debe cambiar de opción de titulación» |
| Reglas | RN-09, RN-14, RN-15 |
| Prioridad | Media |
| Estado | Pendiente |

#### RF-16 Calificar la rúbrica del tutor

| Campo | Detalle |
| --- | --- |
| Actor | Docente tutor |
| Descripción | Al terminar el proyecto, el tutor ingresa a la rúbrica y califica cada indicador |
| Entradas | Calificación por indicador |
| Resultado | Nota del tutor calculada; con nota ≥ 7 el expediente pasa a «Aprobado por el tutor»; con menos, termina por esta vía |
| Reglas | RN-10, RN-14, RN-15 |
| Prioridad | Alta |
| Estado | Pendiente (indicadores de la rúbrica por definir) |

#### RF-17 Alertar a la Unidad de Titulación del proyecto finalizado

| Campo | Detalle |
| --- | --- |
| Actor | Sistema |
| Descripción | Cuando el tutor aprueba el proyecto, el sistema envía un correo de alerta a la Unidad de Titulación |
| Entradas | Cambio a «Aprobado por el tutor» |
| Resultado | Correo a Titulación y al estudiante |
| Reglas | RN-14 |
| Prioridad | Media |
| Estado | Parcial (el correo ya está programado; se activará con RF-16) |

#### RF-18 Asignar docentes lectores

| Campo | Detalle |
| --- | --- |
| Actor | Unidad de Titulación |
| Descripción | Buscar y asignar un lector especialista (de la carrera) y un lector metodológico (revisa el formato) |
| Entradas | Lector especialista, lector metodológico |
| Resultado | Expediente «En revisión de lectores»; correo al estudiante. La revisión y las correcciones ocurren fuera del sistema |
| Reglas | RN-17, RN-18, RN-14, RN-15 |
| Prioridad | Alta |
| Estado | Pendiente |

#### RF-19 Calificar la rúbrica de cada lector

| Campo | Detalle |
| --- | --- |
| Actor | Docentes lectores |
| Descripción | Cada lector califica su rúbrica por indicadores |
| Entradas | Calificación por indicador, por lector |
| Resultado | Si ambas notas son ≥ 7, «Aprobado por los lectores»; si alguna es menor, el proceso termina por esta vía |
| Reglas | RN-10, RN-11, RN-14, RN-15 |
| Prioridad | Alta |
| Estado | Pendiente |

### 4.5 Etapa 3B: Examen Complexivo

Es el camino corto: el tema del componente práctico ya quedó aprobado en la etapa 1, y aquí solo se registra la nota del componente teórico.

#### RF-20 Registrar la nota del componente teórico (primera oportunidad)

| Campo | Detalle |
| --- | --- |
| Actor | Unidad de Titulación |
| Descripción | Registrar, de forma opcional, la fecha del examen teórico y luego la nota obtenida |
| Entradas | Fecha del examen (opcional), nota |
| Resultado | Con nota ≥ 7, «Componente teórico aprobado»; con menos, «Segunda oportunidad del teórico»; correo al estudiante |
| Reglas | RN-10, RN-12, RN-14, RN-15 |
| Prioridad | Alta |
| Estado | Pendiente (los estados ya existen) |

#### RF-21 Registrar la nota de la segunda oportunidad

| Campo | Detalle |
| --- | --- |
| Actor | Unidad de Titulación |
| Descripción | Registrar la nota del examen teórico rendido en segunda oportunidad |
| Entradas | Fecha del examen (opcional), nota |
| Resultado | Con nota ≥ 7, «Componente teórico aprobado»; con menos, fin del proceso por esta vía; correo al estudiante |
| Reglas | RN-10, RN-12, RN-14, RN-15 |
| Prioridad | Alta |
| Estado | Pendiente |

### 4.6 Etapa 4: Defensa y cierre

Es común a las dos opciones: se fija la defensa, se registran las notas y el sistema emite el acta de grado.

#### RF-22 Fijar la fecha de la defensa

| Campo | Detalle |
| --- | --- |
| Actor | Unidad de Titulación |
| Descripción | Registrar la fecha, hora y modalidad (virtual o presencial) de la defensa, cuando el proyecto fue aprobado por los lectores o el componente teórico fue aprobado |
| Entradas | Fecha y hora, modalidad |
| Resultado | Expediente «Defensa programada»; correo al estudiante con la fecha |
| Reglas | RN-11, RN-14, RN-15 |
| Prioridad | Alta |
| Estado | Pendiente |

#### RF-23 Registrar las notas de grado

| Campo | Detalle |
| --- | --- |
| Actor | Secretaría de carrera |
| Descripción | El día de la defensa, registrar tres notas: promedio de la malla curricular, nota del trabajo y nota de la defensa. La nota del trabajo se precarga: en el PIG sale de tutor y lectores; en el Complexivo, del componente teórico |
| Entradas | Promedio de malla, nota de la defensa (la del trabajo viene precargada) |
| Resultado | Notas guardadas y visibles en el expediente |
| Reglas | RN-13, RN-15 |
| Prioridad | Alta |
| Estado | Pendiente |

#### RF-24 Calcular la nota de grado y generar el acta de grado

| Campo | Detalle |
| --- | --- |
| Actor | Sistema |
| Descripción | Calcular la nota de grado con las tres notas y generar el acta de grado con el formato del ITI o una propuesta del equipo |
| Entradas | Notas de RF-23 |
| Resultado | Nota de grado, acta de grado imprimible, expediente «Graduado» y correo final con el acta |
| Reglas | RN-13, RN-14, RN-15 |
| Prioridad | Alta |
| Estado | Pendiente (fórmula y formato por confirmar) |

### 4.7 Requerimientos transversales

#### RF-25 Enviar correos informativos en cada etapa

| Campo | Detalle |
| --- | --- |
| Actor | Sistema |
| Descripción | Enviar un correo informativo al estudiante después de cada cambio de etapa, como respaldo de su proceso. La docente lo definió como no negociable |
| Entradas | Cada cambio de estado del expediente |
| Resultado | Correo con la etapa, el estado, la fecha y la observación; constancia de envío o del error |
| Reglas | RN-14 |
| Prioridad | Alta |
| Estado | Implementado (en desarrollo los correos se guardan como archivos; falta configurar el servidor de correo) |

#### RF-26 Registrar la trazabilidad del proceso

| Campo | Detalle |
| --- | --- |
| Actor | Sistema |
| Descripción | Guardar cada cambio de estado con fecha y hora del sistema, usuario responsable y observación, y mostrarlo como historial del expediente |
| Entradas | Cada cambio de estado |
| Resultado | Historial consultable y no editable |
| Reglas | RN-15, RN-16 |
| Prioridad | Alta |
| Estado | Implementado |

#### RF-27 Generar reportes para autoridades

| Campo | Detalle |
| --- | --- |
| Actor | Unidad de Titulación, Coordinador |
| Descripción | Ofrecer 2 o 3 reportes, o un panel, para la toma de decisiones: por ejemplo, estudiantes por etapa y estado, por convocatoria y por opción de titulación |
| Entradas | Filtros de convocatoria y carrera |
| Resultado | Reportes en pantalla |
| Prioridad | Media |
| Estado | Parcial (hay un panel con 4 indicadores generales) |

## 5. Reglas de negocio

Las reglas controlan el avance del proceso; las marcadas «por confirmar» son supuestos del equipo que la docente debe validar.

| ID | Regla | Origen |
| --- | --- | --- |
| RN-01 | Solo puede registrarse en una convocatoria el estudiante matriculado en tercer nivel o superior | Asesoría 00:24:47 |
| RN-02 | Un estudiante tiene un solo expediente por convocatoria | Equipo |
| RN-03 | La inscripción solo es posible en una convocatoria abierta y dentro de sus fechas | Equipo |
| RN-04 | La convocatoria se nombra por período académico (por ejemplo, 2026-2027) y se crea cerrada | Asesoría 00:18:37 / Equipo |
| RN-05 | Si el plan es negado, el proceso termina en esa convocatoria | Asesoría 00:28:25 |
| RN-06 | El estudiante es apto solo si cumple los cinco requisitos: malla, prácticas, vinculación, idioma A2 y sin deudas. Si no es apto, el proceso termina | Asesoría 00:30:30 |
| RN-07 | Solo los expedientes de Proyecto Integrador tienen tutor; lo asigna oficialmente la Unidad de Titulación | Asesoría 00:34:00 |
| RN-08 | El plazo de entrega del Proyecto Integrador es de 6 meses desde la asignación del tutor | Asesoría 00:35:18 |
| RN-09 | Se permiten como máximo dos prórrogas de 3 meses; sin entrega tras la segunda, el estudiante debe cambiar de opción | Asesoría 01:15:32 |
| RN-10 | La nota mínima de aprobación es 7 sobre 10; 6,99 reprueba | Asesoría 00:09:08 |
| RN-11 | La defensa del Proyecto Integrador solo se programa si cada lector puso una nota de 7 o más | Asesoría 00:40:08 |
| RN-12 | En el Complexivo, una nota menor a 7 da derecho a una segunda oportunidad; reprobar la segunda termina el proceso por esta vía (por confirmar) | Asesoría 00:42:53 / Supuesto |
| RN-13 | La nota de grado se calcula con el promedio de malla, la nota del trabajo y la nota de la defensa (fórmula y pesos por confirmar) | Asesoría 00:41:15 |
| RN-14 | Cada cambio de etapa envía un correo informativo al estudiante | Asesoría 01:00:44 |
| RN-15 | Cada registro guarda la fecha y hora del sistema y el usuario responsable | Asesoría 00:32:59 |
| RN-16 | El expediente solo avanza por los pasos del flujo; no se puede saltar ni retroceder etapas | Equipo |
| RN-17 | Cada Proyecto Integrador tiene un lector especialista (de la carrera) y un lector metodológico | Asesoría 00:38:57 |
| RN-18 | Solo se pueden asignar como tutor o lector los docentes activos y marcados como disponibles | Equipo |

## 6. Requerimientos no funcionales

| ID | Categoría | Requerimiento | Origen | Estado |
| --- | --- | --- | --- | --- |
| RNF-01 | Seguridad | Todos los roles ingresan con usuario y contraseña; las contraseñas se guardan cifradas (hash) | Asesoría 00:18:14 | Implementado |
| RNF-02 | Seguridad | Cada acción se autoriza en el servidor según el rol; un estudiante solo accede a sus datos | Equipo | Implementado |
| RNF-03 | Privacidad | Se recogen solo los datos necesarios del estudiante, en línea con la Ley Orgánica de Protección de Datos Personales | Asesoría / Equipo | Implementado |
| RNF-04 | Datos | Base de datos relacional y normalizada, con un diseño independiente del gestor que tenga la institución | Asesoría 00:21:32 | Implementado (SQL Server, acceso por ORM) |
| RNF-05 | Integración | El sistema funciona con datos de prueba, sin conexión a los sistemas del ITI | Asesoría 00:20:57 | Implementado |
| RNF-06 | Integridad | Las operaciones que cambian el estado se ejecutan en una transacción: se guardan completas o no se guardan | Equipo | Implementado |
| RNF-07 | Disponibilidad | Un fallo del correo no detiene el proceso; queda registrado para su revisión | Equipo | Implementado |
| RNF-08 | Usabilidad | Interfaz web en español, con menú por rol y mensajes claros de éxito y error | Equipo | Implementado |
| RNF-09 | Compatibilidad | Funciona en navegadores actuales (Chrome, Edge, Firefox) | Equipo | Implementado |
| RNF-10 | Mantenibilidad | Código en capas (presentación, permisos, negocio, datos), con pruebas automatizadas y en un repositorio de GitHub | Asesoría 01:08:36 | Implementado |
| RNF-11 | Portabilidad | El sistema debe poder entregarse al ITI para que lo implemente en su infraestructura | Asesoría 00:21:12 | Pendiente (falta configuración de producción) |
| RNF-12 | Rendimiento | Las pantallas responden en menos de 3 segundos con la carga esperada de una convocatoria | Equipo (supuesto) | Por medir |

## 7. Matriz de trazabilidad

De los 27 requerimientos, 12 están implementados, 5 parciales y 10 pendientes. Lo pendiente se concentra en las etapas 3 y 4, después de la asignación del tutor. Prioridad y estado son listas desplegables para actualizarlas a medida que avance el desarrollo.

| ID | Requerimiento | Etapa | Actor | Prioridad | Estado |
| --- | --- | --- | --- | --- | --- |
| RF-01 | Iniciar y cerrar sesión | Acceso | Todos | Alta | Implementado |
| RF-02 | Controlar el acceso por rol | Acceso | Sistema | Alta | Implementado |
| RF-03 | Gestionar convocatorias | Administración | Unidad de Titulación | Alta | Implementado |
| RF-04 | Gestionar docentes | Administración | Unidad de Titulación | Alta | Parcial |
| RF-05 | Mantener los datos del estudiante | Administración | Administrador | Alta | Implementado |
| RF-06 | Consultar expedientes | Administración | Varios | Alta | Implementado |
| RF-07 | Mostrar datos y validar nivel | 1. Registro | Estudiante | Alta | Implementado |
| RF-08 | Registrarse y elegir opción | 1. Registro | Estudiante | Alta | Implementado |
| RF-09 | Generar y enviar acta de selección | 1. Registro | Sistema | Media | Pendiente |
| RF-10 | Registrar tema y resultado del plan | 1. Registro | Coordinador | Alta | Implementado |
| RF-11 | Buscar al estudiante registrado | 2. Aptitud | Unidad de Titulación | Media | Parcial |
| RF-12 | Verificar requisitos de aptitud | 2. Aptitud | Unidad de Titulación | Alta | Implementado |
| RF-13 | Proponer tutor | 3A. PIG | Estudiante | Baja | Implementado |
| RF-14 | Asignar tutor y fecha límite | 3A. PIG | Unidad de Titulación | Alta | Parcial |
| RF-15 | Registrar prórrogas y cambio de opción | 3A. PIG | Unidad de Titulación | Media | Pendiente |
| RF-16 | Calificar rúbrica del tutor | 3A. PIG | Docente tutor | Alta | Pendiente |
| RF-17 | Alertar del proyecto finalizado | 3A. PIG | Sistema | Media | Parcial |
| RF-18 | Asignar docentes lectores | 3A. PIG | Unidad de Titulación | Alta | Pendiente |
| RF-19 | Calificar rúbrica de lectores | 3A. PIG | Docentes lectores | Alta | Pendiente |
| RF-20 | Nota del teórico, 1.ª oportunidad | 3B. Complexivo | Unidad de Titulación | Alta | Pendiente |
| RF-21 | Nota del teórico, 2.ª oportunidad | 3B. Complexivo | Unidad de Titulación | Alta | Pendiente |
| RF-22 | Fijar fecha de defensa | 4. Cierre | Unidad de Titulación | Alta | Pendiente |
| RF-23 | Registrar notas de grado | 4. Cierre | Secretaría | Alta | Pendiente |
| RF-24 | Calcular nota y generar acta de grado | 4. Cierre | Sistema | Alta | Pendiente |
| RF-25 | Correos informativos por etapa | Transversal | Sistema | Alta | Implementado |
| RF-26 | Trazabilidad del proceso | Transversal | Sistema | Alta | Implementado |
| RF-27 | Reportes para autoridades | Transversal | Titulación, Coordinador | Media | Parcial |

## 8. Supuestos, restricciones y puntos por validar

### 8.1 Restricciones

- No hay acceso a sistemas, API ni servicios web del ITI; los datos del estudiante son de prueba.
- Se automatiza solo el camino feliz, con controles básicos por nota.
- Solo se gestionan dos archivos, en PDF de hasta 5 MB: el acta de selección firmada (la sube el estudiante y es obligatoria para la declaración de idoneidad) y el acta de grado firmada (la sube la Secretaría, opcional). Cambio pedido el 13/12/2026.
- Plazo: entrega del componente práctico a fines de octubre de 2026.

### 8.2 Supuestos del equipo

- El estudiante puede proponer un tutor (RF-13); la decisión sigue siendo de la Unidad de Titulación.
- La Unidad de Titulación registra las prórrogas (RF-15).
- Una convocatoria nueva nace cerrada y se abre cuando corresponde (RN-04).
- Las horas de prácticas y de vinculación son informativas; el cumplimiento lo decide la casilla (RF-12).

### 8.3 Preguntas para la docente

- [ ] ¿Cuál es la fórmula de la nota de grado y los pesos de malla, trabajo y defensa? (RN-13)
- [ ] En el PIG, ¿cómo se combinan las notas del tutor y de los lectores en la «nota del trabajo»? (RF-23)
- [ ] Si el estudiante reprueba la segunda oportunidad del Complexivo, ¿termina el proceso o debe cambiar de opción? (RN-12)
- [ ] ¿Quién registra las prórrogas del PIG? (RF-15)
- [ ] ¿Cuáles son los indicadores de las rúbricas del tutor y de los lectores? (RF-16, RF-19)
- [ ] ¿Hay formato institucional para el acta de selección de opción y para el acta de grado, o proponemos uno? (RF-09, RF-24)
- [ ] ¿La nota de la defensa del Complexivo la registra Secretaría o se copia la del tribunal? (RF-23)
- [ ] ¿Se confirma que la bitácora de tutorías queda fuera del alcance?
- [ ] ¿Qué reportes necesitan las autoridades? (RF-27)
- [ ] ¿Aprueba la función de propuesta de tutor por el estudiante? (RF-13)
