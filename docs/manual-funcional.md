# SIGET-ITI — Manual Funcional del Sistema

17/10/2026 · Anaís Olivares y Cornelio Williams

## 1. Portada

| Dato | Valor |
| --- | --- |
| Sistema | SIGET-ITI — Sistema de Gestión del Proceso de Titulación del Instituto Tecnológico Internacional Universitario (ITI) |
| Documento | Manual Funcional / Manual de Usuario |
| Versión del documento | 0.1 |
| Fecha | 17/10/2026 |
| Área responsable | Equipo de desarrollo del componente práctico (Anaís Olivares y Cornelio Williams) |
| Dueña del proceso | Unidad de Titulación del ITI, representada por la docente asesora |
| Estado del documento | Borrador — el sistema está en etapa temprana de desarrollo |

> **IMPORTANTE:** Este manual describe únicamente lo que el sistema hace hoy. Las funciones que todavía no existen se indican como pendientes y no deben usarse como referencia de operación.

## 2. Control de versiones

| Versión | Fecha | Responsable | Descripción |
| --- | --- | --- | --- |
| 0.2 | 17/10/2026 | Equipo de desarrollo | Control de nivel ≥ 3 en la inscripción; la aptitud se decide con la lista de requisitos (F-09, F-12, CU-002, CU-004). |
| 0.1 | 17/10/2026 | Equipo de desarrollo | Primera versión. Cubre registro en convocatoria, resultado del plan, verificación de aptitud, asignación de tutor, gestión de convocatorias y docentes, historial y correos informativos. |

## 3. Introducción

SIGET-ITI es una aplicación web que registra y sigue, paso a paso, el proceso de titulación de cada estudiante del ITI. Hoy ese proceso no está automatizado: los datos están dispersos y no hay forma rápida de saber en qué etapa está cada estudiante.

Con SIGET-ITI, cada estudiante tiene un **expediente** por convocatoria. El expediente avanza por etapas y cada avance queda registrado con fecha, responsable y observación. En cada avance el estudiante recibe un correo informativo.

Lo usan seis tipos de usuario: Estudiante, Coordinador de carrera, Unidad de Titulación, Docente tutor, Secretaría de carrera y Administrador. El rol Lector existe en el sistema, pero todavía no tiene pantallas propias.

Procesos que soporta hoy:

- Registro del estudiante en una convocatoria de titulación y elección de la opción (Proyecto Integrador de Grado o Examen Complexivo).
- Registro del tema y del resultado del plan por el Coordinador de carrera.
- Verificación de aptitud por la Unidad de Titulación.
- Propuesta y asignación oficial de docente tutor (solo Proyecto Integrador).
- Gestión de convocatorias y de docentes.
- Historial del expediente y correos informativos automáticos.

## 4. Objetivo

El objetivo de SIGET-ITI es dar trazabilidad completa al proceso de titulación: saber en todo momento en qué etapa está cada estudiante, quién tomó cada decisión y cuándo, y mantener informado al estudiante por correo.

## 5. Alcance

El sistema cubre las etapas 1 y 2 del proceso y el inicio de la etapa 3 del Proyecto Integrador. El resto del flujo ya tiene sus estados definidos, pero sus pantallas aún no existen.

| Etapa del proceso | Qué se puede hacer hoy | Qué falta |
| --- | --- | --- |
| 1. Registro en la convocatoria | Inscripción del estudiante desde tercer nivel, elección de opción, resultado del plan con tema | Acta de selección de opción |
| 2. Aptitud | Lista de requisitos (malla, prácticas, vinculación, idioma A2, deudas) que decide apto o no apto | — |
| 3A. Desarrollo — Proyecto Integrador | Propuesta y asignación oficial de tutor | Fecha límite y prórrogas; rúbrica del tutor; asignación de lectores y sus rúbricas |
| 3B. Desarrollo — Examen Complexivo | — | Registro de notas del componente teórico (1.ª y 2.ª oportunidad) |
| 4. Defensa y cierre | — | Fecha de defensa, notas de Secretaría, nota de grado y acta de grado |

Fuera del alcance de esta versión, por decisión de la dueña del proceso:

- Carga de archivos (acta firmada, documento de tesis).
- Bitácora de tutorías.
- Emisión e impresión de títulos y registro en el sistema nacional.
- Conexión con los sistemas académicos del ITI: se trabaja con datos de prueba.

Limitaciones conocidas:

- Los docentes registrados desde el sistema no tienen contraseña y todavía no pueden iniciar sesión.
- No existe recuperación de contraseña desde la pantalla de inicio.
- Las opciones de menú «Evaluaciones» y «Reportes» aparecen deshabilitadas.
- El panel de control muestra cifras generales a todos los roles.

## 6. Requisitos para utilizar el sistema

Para usar SIGET-ITI basta un computador con navegador web, conexión a la red donde está publicado el sistema y un usuario con rol asignado.

| Requisito | Obligatorio | Recomendado |
| --- | --- | --- |
| Equipo | Computador con navegador web | Pantalla de 1280 px de ancho o más: en pantallas angostas el menú lateral ocupa casi toda la vista |
| Navegador | Navegador actual (Chrome, Edge, Firefox) | La versión más reciente |
| Red | Acceso al servidor donde corre SIGET-ITI | Acceso a internet: los estilos visuales se cargan desde internet (Bootstrap); sin internet el sistema funciona, pero se ve sin formato |
| Usuario | Cuenta creada por el Administrador o la Unidad de Titulación | — |
| Rol | Al menos un rol asignado (Estudiante, Coordinador, Titulación, Tutor, Secretaría) | Un solo rol por persona |
| Perfil de estudiante | Para inscribirse, el usuario debe tener un perfil de estudiante (cédula, nombres, carrera, nivel, correo) y estar en tercer nivel o superior | — |
| Correo | — | Correo registrado en el perfil, para recibir los avisos de cada etapa |

> **NOTA:** Un usuario sin rol puede iniciar sesión, pero solo verá el panel de control. Si le pasa, pida al Administrador que le asigne su rol.

## 7. Acceso al sistema

Se ingresa con usuario y contraseña desde la dirección web del sistema; todos los roles usan la misma pantalla de inicio.

1. Abra el navegador y escriba la dirección de SIGET-ITI. En el entorno de desarrollo es `http://localhost:8000`. La dirección de producción aún no está definida.
2. En la pantalla **Iniciar sesión**, escriba su **Usuario**.
3. Escriba su **Contraseña**.
4. Pulse **Iniciar sesión**. El sistema abre el **Panel de control**.
5. Para salir, pulse **Cerrar sesión** al pie del menú lateral. El sistema vuelve a la pantalla de inicio.

Si intenta abrir cualquier pantalla sin haber iniciado sesión, el sistema le pide iniciar sesión y, al hacerlo, lo lleva a la pantalla que intentaba abrir.

**Recuperación de acceso:** el sistema todavía no tiene la opción «¿Olvidó su contraseña?». Si olvidó su contraseña, solicítela al Administrador.

> **ADVERTENCIA:** Nunca comparta su contraseña. Cada acción queda registrada a nombre del usuario que la hizo.

### Problemas frecuentes de acceso

| Problema | Causa probable | Qué hacer |
| --- | --- | --- |
| Aparece «Usuario o contraseña incorrectos.» | Usuario o contraseña mal escritos; mayúsculas activadas | Revise Bloq Mayús y vuelva a escribir ambos datos |
| Docente recién registrado no puede entrar | Los docentes creados desde el sistema no tienen contraseña todavía | Pida al Administrador que le asigne una contraseña |
| Entra, pero solo ve «Panel de control» | El usuario no tiene rol asignado | Pida al Administrador que le asigne su rol |
| La pantalla se ve sin colores ni formato | No hay acceso a internet para cargar los estilos | Verifique su conexión; el sistema sigue funcionando |
| Aparece una página de «acceso prohibido» (error 403) | Intentó abrir una pantalla que su rol no permite | Use solo las opciones de su menú |

## 8. Interfaz del sistema

Todas las pantallas comparten el mismo diseño: un menú lateral oscuro a la izquierda y el contenido a la derecha. Los mensajes del sistema aparecen en la parte superior del contenido.

### Menú lateral

El menú muestra arriba el nombre del usuario conectado y su rol. Debajo aparecen solo las opciones que ese rol puede usar; la opción activa se resalta.

| Opción del menú | Estudiante | Coordinador | Titulación | Secretaría | Tutor | Administrador |
| --- | --- | --- | --- | --- | --- | --- |
| Panel de control | Sí | Sí | Sí | Sí | Sí | Sí |
| Estudiantes | — | Sí | Sí | Sí | — | Sí |
| Convocatorias | Sí (solo abiertas) | Sí | Sí (gestiona) | Sí | — | Sí (gestiona) |
| Expedientes | Sí («Mis expedientes») | Sí | Sí | Sí | — | Sí |
| Gestión de docentes | — | — | Sí | — | — | Sí |
| Asignación de tutores | — | — | Sí | — | — | Sí |
| Mis tutorías | — | — | — | — | Sí | — |
| Evaluaciones, Reportes | Deshabilitadas para todos: módulos pendientes |  |  |  |  |  |

Al pie del menú está el botón **Cerrar sesión**.

> **NOTA:** Si una persona tiene varios roles, el menú muestra un solo rol con esta prioridad: Titulación, Coordinador, Secretaría, Tutor, Lector, Estudiante. Las opciones sí se habilitan según todos sus roles.

### Elementos comunes

- **Tablas:** muestran listados (estudiantes, convocatorias, expedientes, docentes). La última columna, **Acciones**, tiene los botones de cada fila, por ejemplo **Ver detalle**.
- **Filtros:** la pantalla Expedientes filtra por estado, modalidad y convocatoria; Gestión de docentes tiene una caja **Buscar docente**.
- **Formularios:** los campos obligatorios se validan al guardar. Si algo falta, el error aparece en rojo bajo el campo y no se guarda nada.
- **Botones principales:** azules (Guardar, Confirmar). **Cancelar** vuelve a la pantalla anterior sin guardar.

### Mensajes del sistema

| Color | Significado | Ejemplo |
| --- | --- | --- |
| Verde | La acción se guardó | «Inscripción registrada correctamente.» |
| Azul | Información; no se hizo nada | «El resultado del plan ya fue registrado.» |
| Amarillo | Advertencia; la acción no se completó | «Ya existe una solicitud para este expediente.» |
| Rojo | Error que impide continuar | «Tu usuario no tiene un perfil de estudiante asociado. Contacta al área de Titulación.» |

### Estados del expediente

El estado aparece como una etiqueta de color: azul mientras el proceso avanza, verde cuando el estudiante se gradúa y rojo cuando el proceso termina sin graduación.

| Etapa | Estado | Color | Qué significa |
| --- | --- | --- | --- |
| 1. Registro | Registrado en la convocatoria | Azul | El estudiante se inscribió; espera el resultado del plan |
| 1. Registro | Plan aprobado | Azul | El Coordinador aprobó el plan y registró el tema |
| 1. Registro | Plan negado | Rojo | Fin del proceso en esta convocatoria |
| 2. Aptitud | Apto | Azul | Cumple requisitos; pasa a desarrollo |
| 2. Aptitud | No apto | Rojo | No cumple requisitos; fin del proceso |
| 3A. Proyecto Integrador | En desarrollo con tutor | Azul | Tiene tutor oficial asignado |
| 3A. Proyecto Integrador | Aprobado por el tutor | Azul | El tutor aprobó el proyecto |
| 3A. Proyecto Integrador | En revisión de lectores | Azul | Los docentes lectores revisan |
| 3A. Proyecto Integrador | Aprobado por los lectores | Azul | Ambos lectores aprobaron |
| 3A. Proyecto Integrador | Debe cambiar de opción de titulación | Rojo | No entregó en plazo ni en prórrogas |
| 3B. Examen Complexivo | Segunda oportunidad del teórico | Azul | Nota menor a 7 en la primera oportunidad |
| 3B. Examen Complexivo | Componente teórico aprobado | Azul | Nota de 7 o más |
| 3. Desarrollo | Reprobado | Rojo | Nota menor a 7; fin por esta vía |
| 4. Cierre | Defensa programada | Azul | Tiene fecha de defensa |
| 4. Cierre | Graduado | Verde | Proceso terminado con éxito |

> **NOTA:** Hoy solo se puede llegar por pantalla hasta «En desarrollo con tutor». Los estados posteriores existen, pero sus pantallas están pendientes.

## 9. Funcionalidades

El sistema tiene 18 funcionalidades, agrupadas por módulo. Cada una indica quién la usa, qué necesita antes, los pasos y los mensajes que puede mostrar. El inicio y cierre de sesión están en la sección 7.

### F-01 Panel de control

**Objetivo:** ver un resumen rápido del proceso de titulación.

**Quién puede utilizarla:** todos los usuarios que iniciaron sesión.

**Precondiciones:** haber iniciado sesión.

**Procedimiento:**

1. Inicie sesión o pulse **Panel de control** en el menú.
2. Lea las cuatro tarjetas de resumen.

| Tarjeta | Qué cuenta |
| --- | --- |
| Estudiantes registrados | Todos los perfiles de estudiante |
| Expedientes activos | Expedientes que aún no llegan a un estado final |
| Procesos aprobados | Expedientes en estado Graduado |
| Pendientes de revisión | Expedientes que esperan el resultado del plan o la verificación de aptitud |

**Resultado esperado:** las cifras reflejan el estado actual de todos los expedientes.

> **NOTA:** Las cifras son generales de toda la institución y se muestran igual a todos los roles.

### F-02 Consultar estudiantes

**Objetivo:** ver la lista de estudiantes y el estado de sus expedientes.

**Quién puede utilizarla:** Coordinador, Titulación, Secretaría, Administrador.

**Precondiciones:** ninguna.

**Procedimiento:**

1. Pulse **Estudiantes** en el menú.
2. Revise la tabla, ordenada por apellidos: Cédula, Estudiante, Carrera, Modalidad y Estado. Un estudiante sin inscripciones aparece como «Sin expediente».

**Resultado esperado:** consulta; no modifica datos.

### F-03 Consultar convocatorias

**Objetivo:** ver los períodos de titulación y cuántos estudiantes se inscribieron en cada uno.

**Quién puede utilizarla:** Coordinador, Titulación, Secretaría, Administrador. El Estudiante ve solo las convocatorias abiertas.

**Procedimiento:**

1. Pulse **Convocatorias** en el menú.
2. Revise la tabla: Convocatoria, Inicio, Fin, Estado (Abierta o Cerrada), Inscritos y Acciones.

**Resultado esperado:** la lista aparece ordenada de la más reciente a la más antigua.

### F-04 Crear convocatoria

**Objetivo:** registrar un nuevo período de titulación, por ejemplo «2026-2027».

**Quién puede utilizarla:** Titulación y Administrador.

**Procedimiento:**

1. En **Convocatorias**, pulse **+ Nueva convocatoria**.
2. Complete los campos.
3. Pulse **Guardar convocatoria**.

| Campo | Descripción | Obligatorio | Ejemplo | Restricciones |
| --- | --- | --- | --- | --- |
| Nombre de la convocatoria | Nombre del período académico | Sí | Convocatoria 2026-2027 | Máximo 150 caracteres |
| Fecha de inicio | Primer día de inscripciones | Sí | 01/11/2026 | Fecha válida |
| Fecha de finalización | Último día de inscripciones | Sí | 30/11/2026 | No puede ser anterior a la fecha de inicio |

**Validaciones:** la fecha de finalización no puede ser anterior a la de inicio.

**Resultado esperado:** la convocatoria se crea **cerrada**. Nadie puede inscribirse hasta que se abra (F-06).

| Mensaje | Significado | Acción recomendada |
| --- | --- | --- |
| Convocatoria creada correctamente. Permanece cerrada hasta que la habilites. | Se guardó | Ábrala cuando deban empezar las inscripciones |
| La fecha de finalización no puede ser anterior a la fecha de inicio. | Fechas invertidas | Corrija las fechas |

### F-05 Editar convocatoria

**Objetivo:** corregir el nombre o las fechas de una convocatoria.

**Quién puede utilizarla:** Titulación y Administrador.

**Procedimiento:**

1. En **Convocatorias**, pulse **Editar** en la fila.
2. Cambie los campos (los mismos de F-04).
3. Pulse **Guardar convocatoria**.

**Resultado esperado:** mensaje «Convocatoria actualizada correctamente.» El estado Abierta/Cerrada no cambia desde aquí.

> **ADVERTENCIA:** El sistema permite cambiar las fechas aunque ya haya inscritos. Valide el impacto antes de modificarlas.

### F-06 Abrir o cerrar convocatoria

**Objetivo:** habilitar o detener las inscripciones.

**Quién puede utilizarla:** Titulación y Administrador.

**Procedimiento:**

1. En **Convocatorias**, pulse **Abrir** (si está cerrada) o **Cerrar** (si está abierta).

**Resultado esperado:** mensaje «La convocatoria ha sido abierta correctamente.» o «…cerrada correctamente.» Un estudiante solo puede inscribirse si la convocatoria está abierta **y** la fecha de hoy está entre su inicio y su fin.

### F-07 Ver inscritos de una convocatoria

**Objetivo:** listar los estudiantes inscritos en una convocatoria.

**Quién puede utilizarla:** Coordinador, Titulación, Secretaría, Administrador.

**Procedimiento:**

1. En **Convocatorias**, pulse **Ver inscritos** en la fila.
2. Revise la tabla: Cédula, Estudiante, Carrera, Modalidad y Estado del expediente.

### F-08 Consultar expedientes

**Objetivo:** encontrar expedientes y ver su estado.

**Quién puede utilizarla:** Coordinador, Titulación, Secretaría y Administrador ven todos. El Estudiante ve solo los suyos («Mis expedientes»).

**Procedimiento:**

1. Pulse **Expedientes** en el menú.
2. (Personal administrativo) Elija **Estado**, **Modalidad** y **Convocatoria**, y pulse **Filtrar**. Use **Limpiar filtros** para quitarlos.
3. Pulse **Ver detalle** en la fila deseada.

Según el rol y el estado, la fila muestra también **Resultado del plan** (Coordinador, expediente Registrado) o **Verificar aptitud** (Titulación, expediente con Plan aprobado).

**Resultado esperado:** la lista aparece de la inscripción más reciente a la más antigua.

### F-09 Inscribirse en una convocatoria

**Objetivo:** que el estudiante se registre en la convocatoria y elija su opción de titulación. Es el inicio del proceso.

**Quién puede utilizarla:** solo el Estudiante.

**Precondiciones:**

- El usuario tiene un perfil de estudiante.
- El estudiante está matriculado en **tercer nivel o superior**. Con nivel 1 o 2 ve sus datos, pero no puede registrarse.
- Existe al menos una convocatoria abierta cuya fecha de inicio ya pasó y cuya fecha de fin aún no llegó.
- El estudiante no está inscrito ya en esa convocatoria.

**Procedimiento:**

1. Pulse **Mis expedientes** en el menú.
2. Pulse + Nueva inscripción. Revise sus datos: cédula, apellidos y nombres, carrera y nivel.
3. Elija la **Convocatoria** y la **Modalidad de titulación**.
4. Pulse **Confirmar inscripción**.

| Campo | Descripción | Obligatorio | Ejemplo | Restricciones |
| --- | --- | --- | --- | --- |
| Convocatoria | Período en el que se inscribe | Sí | Convocatoria 2026-2027 | Solo aparecen las convocatorias disponibles para el estudiante |
| Modalidad de titulación | Opción elegida | Sí | PIG — Proyecto Integrador de Grado | PIG o Examen Complexivo |

**Validaciones:** al confirmar, el sistema vuelve a comprobar que la convocatoria siga abierta y que el estudiante no esté ya inscrito.

**Resultado esperado:** se crea el expediente en estado **Registrado en la convocatoria**, se anota en el historial y el estudiante recibe un correo de confirmación.

| Mensaje | Significado | Acción recomendada |
| --- | --- | --- |
| Inscripción registrada correctamente. | Expediente creado | Espere el resultado del plan |
| El proceso de titulación se inicia desde tercer nivel. Todavía no puedes registrarte en una convocatoria. | El estudiante está en nivel 1 o 2 | Inscríbase cuando curse Emprendimiento Tecnológico 1 (tercer nivel); si su nivel está mal registrado, contacte a Titulación |
| No tienes convocatorias disponibles para una nueva inscripción. | No hay convocatoria abierta y vigente, o ya está inscrito | Consulte a la Unidad de Titulación las fechas |
| La convocatoria ya no está disponible para inscripciones. | Se cerró mientras llenaba el formulario | Consulte a la Unidad de Titulación |
| Ya tienes una inscripción en esta convocatoria. | Inscripción duplicada | Revise **Mis expedientes** |
| Tu usuario no tiene un perfil de estudiante asociado. Contacta al área de Titulación. | Falta el perfil de estudiante | Contacte a la Unidad de Titulación |

### F-10 Ver el detalle de un expediente

**Objetivo:** ver toda la información de un expediente, su historial y los correos enviados.

**Quién puede utilizarla:** el Estudiante (solo sus expedientes), Coordinador, Titulación, Secretaría, Administrador.

**Procedimiento:**

1. En **Expedientes**, pulse **Ver detalle**.
2. Revise los bloques de la pantalla:
   - **Información general:** estudiante, cédula, convocatoria, modalidad, estado actual, etapa, tema y fecha de inscripción.
   - **Observaciones administrativas:** últimas observaciones registradas.
   - **Propuesta y asignación de tutor** (solo PIG): estado de la solicitud, tutor propuesto y tutor oficial.
   - **Historial del proceso:** cada cambio de estado con fecha, responsable, observación y si el correo informativo se envió.
3. Use los botones de acción que aparezcan según su rol: **Registrar resultado del plan**, **Verificar aptitud**, **Proponer tutor** o **Asignar tutor oficialmente**.

| Mensaje | Significado | Acción recomendada |
| --- | --- | --- |
| No puedes consultar expedientes de otros estudiantes. | Un estudiante intentó abrir un expediente ajeno | Use solo **Mis expedientes** |

### F-11 Registrar el resultado del plan

**Objetivo:** registrar el tema del trabajo de titulación y si el plan fue aprobado o negado (fin de la etapa 1).

**Quién puede utilizarla:** solo el Coordinador de carrera.

**Precondiciones:** expediente en estado **Registrado en la convocatoria**.

**Procedimiento:**

1. Abra el expediente y pulse **Registrar resultado del plan** (o **Resultado del plan** en el listado).
2. Escriba el **Tema**, elija **Aprobado** o **Negado** y, si lo desea, una observación.
3. Pulse **Guardar resultado del plan**.

| Campo | Descripción | Obligatorio | Ejemplo | Restricciones |
| --- | --- | --- | --- | --- |
| Tema del trabajo de titulación | Tema aprobado o propuesto en el plan | Sí | Aplicación web para la gestión del proceso de titulación | Máximo 300 caracteres; no puede quedar en blanco |
| Resultado del plan | Decisión del Coordinador | Sí | Aprobado | Aprobado o Negado |
| Observación | Comentario del Coordinador | No | Plan revisado con el estudiante | Texto libre |

**Resultado esperado:** el expediente pasa a **Plan aprobado** o **Plan negado**, queda en el historial a nombre del Coordinador y el estudiante recibe un correo. Con **Plan negado** el proceso termina en esa convocatoria.

> **ADVERTENCIA:** La decisión no se puede cambiar desde la pantalla una vez guardada.

| Mensaje | Significado | Acción recomendada |
| --- | --- | --- |
| Resultado del plan registrado correctamente. | Se guardó | Ninguna |
| Debes registrar el tema del trabajo de titulación. | Tema vacío | Escriba el tema |
| El resultado del plan ya fue registrado. | Otro usuario ya lo registró | Revise el historial del expediente |
| Solo el Coordinador de carrera registra el resultado del plan. | El rol no está autorizado | Pida al Coordinador que lo registre |

### F-12 Verificar la aptitud

**Objetivo:** registrar qué requisitos cumple el estudiante; con eso el sistema declara si está apto para continuar (etapa 2).

**Quién puede utilizarla:** solo la Unidad de Titulación (y el Administrador).

**Precondiciones:** expediente en estado **Plan aprobado**. Cada requisito se comprueba fuera de SIGET-ITI (sistema académico o documentación), porque el sistema no está conectado a los sistemas del ITI.

**Procedimiento:**

1. Abra el expediente y pulse **Verificar aptitud**.
2. Marque cada requisito que el estudiante cumple.
3. Si lo desea, registre las horas de prácticas y de vinculación.
4. Escriba las **Observaciones**. Son obligatorias si queda algún requisito sin marcar.
5. Pulse **Guardar verificación**.

| Campo | Descripción | Obligatorio | Ejemplo | Restricciones |
| --- | --- | --- | --- | --- |
| Malla cumplida hasta el primer módulo de cuarto nivel | Aprobó las asignaturas exigidas | Marcar si cumple | Marcado | Casilla |
| Prácticas preprofesionales | Cumplió las horas de su carrera | Marcar si cumple | Marcado | Casilla |
| Horas de prácticas cumplidas | Horas registradas | No | 240 | Número entero ≥ 0; informativo, las horas varían por carrera |
| Vinculación con la sociedad (96 h en la carrera) | Cumplió la vinculación | Marcar si cumple | Marcado | Casilla |
| Horas de vinculación cumplidas | Horas registradas | No | 96 | Número entero ≥ 0; informativo |
| Certificación de idioma nivel A2 | Tiene la certificación | Marcar si cumple | Sin marcar | Casilla |
| Sin deudas con la institución | No tiene valores pendientes | Marcar si cumple | Marcado | Casilla |
| Observaciones | Detalle de lo revisado | Solo si falta algún requisito | Le falta el último test de idioma | Texto libre |

**Validaciones:**

- El sistema decide el resultado: **Apto** solo si los cinco requisitos están marcados; si falta uno, **No apto**.
- Las horas no cambian el resultado: el requisito se cumple cuando su casilla está marcada.
- Si falta algún requisito, las observaciones son obligatorias.

**Resultado esperado:** el expediente pasa a **Apto** o **No apto**. Se guarda la verificación con fecha y usuario. El historial anota «Cumple todos los requisitos.» o «Requisitos pendientes: …» con la observación, y ese mismo detalle llega al estudiante por correo.

> **ADVERTENCIA:** La verificación no se puede modificar desde la pantalla una vez guardada. Con **No apto** el proceso termina en esta convocatoria.

| Mensaje | Significado | Acción recomendada |
| --- | --- | --- |
| Verificación de aptitud registrada correctamente. | Se guardó | Si es PIG y resultó Apto, continúe con la asignación de tutor |
| Indica qué requisito no cumple el estudiante. | Falta un requisito y no escribió observación | Escriba el motivo |
| La aptitud se verifica cuando el plan está aprobado y todavía no se ha declarado. | El expediente no está en Plan aprobado | Revise el estado del expediente |

### F-13 Proponer tutor

**Objetivo:** que el estudiante proponga un docente tutor para su Proyecto Integrador, o deje la decisión a Titulación.

**Quién puede utilizarla:** solo el Estudiante.

**Precondiciones:** expediente propio, modalidad PIG, estado **Apto** y sin solicitud de tutor previa.

**Procedimiento:**

1. Abra su expediente y pulse **Proponer tutor**.
2. Elija un docente en **Tutor propuesto**, o deje «No proponer tutor; decide Titulación».
3. Si eligió un docente, explique por qué.
4. Envíe la solicitud.

| Campo | Descripción | Obligatorio | Ejemplo | Restricciones |
| --- | --- | --- | --- | --- |
| Tutor propuesto | Docente que sugiere el estudiante | No | Ing. María Pérez | Solo docentes activos, con rol Tutor y marcados como disponibles |
| ¿Por qué propones a este tutor? | Justificación | Solo si eligió un docente | Tiene experiencia en desarrollo web | Texto libre |

**Resultado esperado:** la solicitud queda «Pendiente» (con tutor propuesto) o «Sin propuesta» y aparece en la bandeja de Titulación. La decisión final es de Titulación. Solo se permite una solicitud por expediente.

| Mensaje | Significado | Acción recomendada |
| --- | --- | --- |
| Tu solicitud fue enviada correctamente a la Unidad de Titulación. | Se registró | Espere la asignación oficial |
| Debes explicar por qué propones a este docente. | Faltó la justificación | Escríbala |
| Este expediente ya tiene una solicitud de tutor registrada. | Ya envió una | Espere la decisión de Titulación |

### F-14 Bandeja de asignación de tutores

**Objetivo:** ver todas las solicitudes de tutor y los expedientes PIG aptos que aún no tienen solicitud.

**Quién puede utilizarla:** Titulación y Administrador.

**Procedimiento:**

1. Pulse **Asignación de tutores** en el menú.
2. Revise **Solicitudes registradas**: expediente, estudiante, tutor propuesto, estado (Sin propuesta, Pendiente, Asignado) y tutor oficial. Pulse **Asignar** en las que no tienen tutor.
3. Revise **Expedientes PIG aptos sin solicitud** y pulse **Asignar tutor** para designar sin esperar propuesta.

### F-15 Asignar tutor oficial

**Objetivo:** designar oficialmente al docente tutor de un Proyecto Integrador (inicio de la etapa 3A).

**Quién puede utilizarla:** Titulación y Administrador.

**Precondiciones:** expediente PIG en estado **Apto** y sin tutor oficial.

**Procedimiento:**

1. Desde la bandeja (F-14) o el detalle del expediente, pulse **Asignar** / **Asignar tutor oficialmente**.
2. Revise el tutor propuesto y la justificación del estudiante.
3. Elija el **Tutor oficialmente asignado**; si hubo propuesta, viene preseleccionado.
4. Si lo desea, escriba observaciones.
5. Pulse **Confirmar asignación oficial**.

| Campo | Descripción | Obligatorio | Ejemplo | Restricciones |
| --- | --- | --- | --- | --- |
| Tutor oficialmente asignado | Docente designado | Sí | Ing. María Pérez | Docentes activos, rol Tutor, disponibles |
| Observaciones de Titulación | Comentario | No | Designación por afinidad temática | No es obligatorio justificar un tutor distinto al propuesto |

**Resultado esperado:** se registra el tutor con fecha, hora y responsable; el expediente pasa a **En desarrollo con tutor**; el estudiante recibe un correo con el nombre del tutor; el tutor lo ve en **Mis tutorías**.

| Mensaje | Significado | Acción recomendada |
| --- | --- | --- |
| El tutor fue asignado oficialmente. | Se guardó | Ninguna |
| Este expediente ya tiene un tutor oficial. | Ya estaba asignado | Revise la bandeja |
| La gestión de tutor requiere un expediente PIG en estado APTO. | El expediente no es PIG o no está Apto | Verifique la etapa del expediente |

### F-16 Mis tutorías

**Objetivo:** que el docente vea los proyectos que tiene asignados.

**Quién puede utilizarla:** Tutor.

**Procedimiento:**

1. Pulse **Mis tutorías** en el menú.
2. Revise la tabla: Expediente, Estudiante, Convocatoria y Fecha de asignación, de la más reciente a la más antigua.

### F-17 Gestión de docentes

**Objetivo:** registrar y mantener a los docentes que pueden ser tutores, y su disponibilidad.

**Quién puede utilizarla:** Titulación y Administrador.

**Procedimiento para consultar:**

1. Pulse **Gestión de docentes**.
2. Escriba en **Buscar docente** (nombre, usuario, correo, carrera o especialidad) y pulse **Buscar**. **Limpiar búsqueda** quita el filtro.
3. Revise la tabla: Docente, Usuario, Correo, Carrera, Especialidad, Disponibilidad y número de Tutorías asignadas.

**Procedimiento para registrar o editar:**

1. Pulse **+ Nuevo docente**, o **Editar** en la fila.
2. Complete los campos y pulse **Registrar docente** o **Guardar cambios**.

| Campo | Descripción | Obligatorio | Ejemplo | Restricciones |
| --- | --- | --- | --- | --- |
| Nombre de usuario | Usuario de acceso | Sí | docente\_perez | Único; no se puede cambiar después |
| Nombres | Nombres del docente | Sí | María José | Máximo 150 caracteres |
| Apellidos | Apellidos del docente | Sí | Pérez León | Máximo 150 caracteres |
| Correo institucional | Correo del docente | Sí | mperez@iti.edu.ec | Único en el sistema |
| Carrera | Carrera a la que pertenece | No | Desarrollo de Software | Máximo 150 caracteres |
| Especialidad | Área de experticia | No | Bases de datos | Máximo 150 caracteres |
| Título académico | Mayor título obtenido | No | Magíster en Ingeniería de Software | Máximo 150 caracteres |
| Disponible para nuevas tutorías | Si puede recibir proyectos | No | Marcado | Si no está marcado, no aparece en las listas de tutores |

**Resultado esperado:** el docente queda con rol Tutor y aparece en las listas de tutores si está disponible. Se crea **sin contraseña**.

| Mensaje | Significado | Acción recomendada |
| --- | --- | --- |
| Docente registrado correctamente. Su cuenta todavía no tiene contraseña de acceso. | Se creó | Pida al Administrador que active su acceso |
| Ya existe un usuario con este nombre. | Usuario repetido | Use otro nombre de usuario |
| Este correo ya está registrado. | Correo repetido | Verifique si el docente ya existe |
| Datos del docente actualizados correctamente. | Se guardó la edición | Ninguna |

### F-18 Correos informativos automáticos

**Objetivo:** mantener informado al estudiante: cada vez que su expediente cambia de estado, recibe un correo.

**Quién la usa:** es automática. La recibe el Estudiante en el correo de su perfil. Cuando el tutor aprueba el proyecto, también se avisa a la Unidad de Titulación.

**Contenido del correo:** saludo con el nombre del estudiante, mensaje de la etapa, convocatoria, opción de titulación, estado actual, fecha y observación.

**Resultado esperado:** en el **Historial del proceso** del expediente, la columna **Correo informativo** muestra «Enviado» con el destinatario, o «No enviado» con el motivo.

> **IMPORTANTE:** Si el correo falla, el proceso igual avanza. El fallo queda registrado para que soporte lo revise.

> **NOTA:** En el entorno de desarrollo los correos no salen a internet: se guardan como archivos. Ver el Manual Técnico.

## 10. Flujos de trabajo

El expediente recorre cuatro etapas y en cada decisión puede continuar o terminar. Hoy las pantallas cubren desde el registro hasta la asignación del tutor; el resto de estados ya existe y espera sus pantallas.

![Flujo del expediente: 4 etapas, 15 estados](img/flujo-expediente.png)

Cada flecha es un cambio de estado: queda en el historial con fecha, usuario y observación, y envía un correo al estudiante. Ningún estado puede saltarse: el sistema rechaza cualquier cambio que no esté en el diagrama.

### Excepciones del flujo

- **Plan negado** y **No apto** terminan el proceso en la convocatoria.
- En el Proyecto Integrador, si no entrega a tiempo tras dos prórrogas de 3 meses, el estudiante **debe cambiar de opción de titulación**. Las prórrogas aún no tienen pantalla.
- Una nota menor a 7 del tutor, de cualquiera de los lectores o en la segunda oportunidad del teórico termina el proceso por esa vía (**Reprobado**).
- La asignación de tutor solo existe en el Proyecto Integrador.

## 11. Casos de uso

Los seis casos de uso cubren el camino que hoy puede recorrerse en el sistema, desde la convocatoria hasta la asignación del tutor.

### CU-001 — Habilitar una convocatoria

**Actor:** Unidad de Titulación.

**Objetivo:** dejar abierta una convocatoria para que los estudiantes se inscriban.

**Precondiciones:** sesión iniciada con rol Titulación.

**Flujo principal:**

1. Crea la convocatoria con nombre y fechas (F-04). Queda cerrada.
2. Pulsa **Abrir** en el listado (F-06).

**Flujos alternativos:** si las fechas están invertidas, el sistema no guarda y pide corregirlas.

**Resultado:** convocatoria abierta; los estudiantes la ven mientras la fecha actual esté dentro de su período.

**Errores posibles:** «La fecha de finalización no puede ser anterior a la fecha de inicio.»

### CU-002 — Inscribirse en la convocatoria

**Actor:** Estudiante.

**Objetivo:** iniciar su proceso de titulación.

**Precondiciones:** perfil de estudiante en tercer nivel o superior; convocatoria abierta y vigente.

**Flujo principal:**

1. Entra a **Mis expedientes** y pulsa **+ Nueva inscripción**.
2. Elige convocatoria y modalidad, y confirma (F-09).
3. Recibe el correo de registro.

**Flujos alternativos:** sin convocatorias disponibles, el sistema lo informa y no muestra el formulario.

**Resultado:** expediente en **Registrado en la convocatoria**.

**Errores posibles:** convocatoria cerrada durante el registro; inscripción duplicada; usuario sin perfil de estudiante; nivel menor a 3.

### CU-003 — Registrar el resultado del plan

**Actor:** Coordinador de carrera.

**Objetivo:** cerrar la etapa 1 con el tema y la decisión sobre el plan.

**Precondiciones:** expediente en **Registrado en la convocatoria**.

**Flujo principal:**

1. Abre el expediente y pulsa **Registrar resultado del plan**.
2. Escribe el tema, elige **Aprobado** y guarda (F-11).

**Flujos alternativos:** elige **Negado**; el proceso termina en esa convocatoria.

**Resultado:** expediente en **Plan aprobado** o **Plan negado**; correo al estudiante; registro en el historial.

**Errores posibles:** tema vacío; resultado ya registrado por otra persona.

### CU-004 — Declarar la aptitud

**Actor:** Unidad de Titulación.

**Objetivo:** cerrar la etapa 2.

**Precondiciones:** expediente en **Plan aprobado**; requisitos comprobados fuera del sistema.

**Flujo principal:**

1. Abre el expediente y pulsa **Verificar aptitud**.
2. Marca los cinco requisitos, opcionalmente registra las horas y guarda (F-12).

**Flujos alternativos:** deja sin marcar un requisito y escribe el motivo en las observaciones; el sistema declara **No apto** y el proceso termina.

**Resultado:** expediente en **Apto** o **No apto**; verificación guardada con fecha y usuario; correo al estudiante con los requisitos pendientes, si los hay.

**Errores posibles:** falta un requisito y no hay observación; el expediente ya no está en Plan aprobado.

### CU-005 — Proponer tutor

**Actor:** Estudiante con expediente PIG.

**Objetivo:** sugerir el docente que lo acompañará.

**Precondiciones:** expediente PIG en **Apto** sin solicitud previa.

**Flujo principal:**

1. Pulsa **Proponer tutor**, elige el docente y escribe la justificación (F-13).

**Flujos alternativos:** no propone a nadie y deja la decisión a Titulación.

**Resultado:** solicitud Pendiente o Sin propuesta en la bandeja de Titulación.

**Errores posibles:** falta la justificación; ya existe una solicitud.

### CU-006 — Asignar tutor oficial

**Actor:** Unidad de Titulación.

**Objetivo:** iniciar la etapa de desarrollo del Proyecto Integrador.

**Precondiciones:** expediente PIG en **Apto** sin tutor oficial.

**Flujo principal:**

1. Abre **Asignación de tutores** y pulsa **Asignar** (F-14).
2. Confirma el tutor propuesto o elige otro, y pulsa **Confirmar asignación oficial** (F-15).

**Flujos alternativos:** asigna desde «Expedientes PIG aptos sin solicitud» sin esperar propuesta.

**Resultado:** expediente en **En desarrollo con tutor**; correo al estudiante; el proyecto aparece en **Mis tutorías** del docente.

**Errores posibles:** el expediente ya tenía tutor; el expediente no es PIG o no está Apto.

## 12. Errores frecuentes

La mayoría de los problemas se resuelven revisando el estado del expediente o el rol del usuario; escale a soporte solo si persisten.

| Problema | Posible causa | Solución | Cuándo escalar |
| --- | --- | --- | --- |
| No aparece «+ Nueva inscripción» o no hay convocatorias | No hay convocatoria abierta y vigente, ya se inscribió, o el estudiante está en primer o segundo nivel | Consulte las fechas con la Unidad de Titulación | Si Titulación confirma que está abierta y vigente |
| No aparece el botón «Proponer tutor» | El expediente no es PIG, no está Apto o ya tiene solicitud | Revise modalidad y estado en el detalle | Si el expediente está Apto, es PIG y no tiene solicitud |
| No aparece «Registrar resultado del plan» | El usuario no es Coordinador o el expediente no está Registrado | Verifique el rol y el estado | Si el rol y el estado son correctos |
| No aparece «Verificar aptitud» | El usuario no es de Titulación o el plan no está aprobado | Verifique el rol y el estado | Si el rol y el estado son correctos |
| Un docente no aparece en la lista de tutores | No está marcado como disponible, su cuenta está inactiva o no tiene rol Tutor | Titulación edita el docente y marca «Disponible» | Si está disponible y activo y aún no aparece |
| El estudiante no recibió el correo | Correo mal escrito en su perfil, filtro de spam, o falla del servidor de correo | Revise la columna «Correo informativo» del historial | Si dice «No enviado», o «Enviado» y no llega tras revisar spam |
| Página de «acceso prohibido» (403) | La pantalla no corresponde al rol | Use solo las opciones de su menú | Si su rol debería tener acceso |
| Se registró un resultado por error | Las decisiones no se pueden deshacer desde la pantalla | No intente repetir la acción | Siempre: solo soporte técnico puede corregirlo |

## 13. Preguntas frecuentes

**¿Puedo inscribirme en dos convocatorias?** Sí, una vez por convocatoria. En la misma convocatoria solo se permite una inscripción.

**¿Puedo cambiar mi opción de titulación después de inscribirme?** No desde el sistema. Consulte a la Unidad de Titulación.

**¿Quién decide mi tutor?** La Unidad de Titulación. Su propuesta es una sugerencia y Titulación puede designar a otro docente.

**¿Puedo proponer un tutor dos veces?** No. Solo se registra una solicitud por expediente.

**¿Cómo sé en qué etapa está mi proceso?** En **Mis expedientes** → **Ver detalle**: verá el estado, la etapa y el historial con fechas.

**¿Qué pasa si mi plan es negado o no soy apto?** El proceso termina en esa convocatoria. El sistema permite inscribirse en otra convocatoria; confirme con la Unidad de Titulación si la normativa se lo permite.

**¿Tengo que subir documentos al sistema?** No. Esta versión no maneja archivos.

**¿Dónde registro mis tutorías o notas?** Todavía no se puede: la bitácora está fuera del alcance y las notas son módulos pendientes.

**¿Por qué los menús «Evaluaciones» y «Reportes» no funcionan?** Son módulos pendientes de desarrollo.

## 14. Buenas prácticas

Revise antes de guardar: las decisiones de cada etapa no se pueden deshacer desde las pantallas y cada una envía un correo al estudiante.

- **Uso correcto:** use solo las opciones de su menú; no comparta pantallas abiertas con otra persona.
- **Seguridad:** no comparta su usuario ni su contraseña; cierre sesión con **Cerrar sesión** al terminar, sobre todo en equipos compartidos.
- **Validación de información:** antes de guardar el resultado del plan o la aptitud, confirme el estudiante (cédula) y el expediente correctos.
- **Observaciones claras:** escriba observaciones que el estudiante pueda entender; llegan en el correo.
- **Datos de contacto:** mantenga actualizado el correo del estudiante y del docente para que los avisos lleguen.
- **Manejo de errores:** si una acción falla, lea el mensaje en pantalla antes de reintentar; no repita una acción que ya mostró mensaje verde.
- **Disponibilidad de docentes:** Titulación debe desmarcar «Disponible» a los docentes que no pueden recibir más proyectos.

## 15. Soporte

Contacte a soporte cuando un problema persiste después de aplicar la solución de la sección 12, o cuando necesite corregir un dato guardado por error. El canal de soporte oficial aún no está definido (ver sección 16).

Al reportar, incluya:

- [ ] Su usuario y rol.
- [ ] Fecha y hora aproximada del problema.
- [ ] Pantalla y operación que realizaba.
- [ ] Número de expediente (aparece como «#» seguido del número).
- [ ] Mensaje exacto que mostró el sistema.
- [ ] Captura de pantalla completa, con la barra de dirección visible.

> **ADVERTENCIA:** Nunca envíe su contraseña en el reporte.

## 16. Información pendiente de validación

Estos puntos no pudieron determinarse con el código y la documentación disponibles; deben confirmarse antes de publicar el manual como versión oficial.

| Pendiente | Dónde obtenerlo |
| --- | --- |
| Dirección web de producción del sistema | Equipo de desarrollo / TI del ITI al definir el despliegue |
| Canal oficial de soporte (correo, mesa de ayuda, responsable) | Unidad de Titulación |
| Procedimiento para activar el acceso de docentes registrados sin contraseña | Equipo de desarrollo |
| Procedimiento de recuperación de contraseña | Equipo de desarrollo |
| Si un estudiante con plan negado o no apto puede inscribirse en la siguiente convocatoria | Normativa de titulación del ITI |
| Cómo corregir una decisión registrada por error | Unidad de Titulación y equipo de desarrollo |
| Funciones del rol Lector y del rol Secretaría en las etapas 3 y 4 | Requerimiento funcional pendiente de la docente asesora |
| Fórmula de la nota de grado y formato del acta de grado | Docente asesora / Unidad de Titulación |
| Remitente oficial de los correos (cuenta institucional) | TI del ITI |
