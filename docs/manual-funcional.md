# SIGET-ITI — Manual Funcional del Sistema

27/11/2026 · Anaís Olivares y Cornelio Williams

## 1. Portada

| Dato | Valor |
| --- | --- |
| Sistema | SIGET-ITI — Sistema de Gestión del Proceso de Titulación del Instituto Tecnológico Internacional Universitario (ITI) |
| Documento | Manual Funcional / Manual de Usuario |
| Versión del documento | 1.2 |
| Fecha | 27/11/2026 |
| Área responsable | Equipo de desarrollo del componente práctico (Anaís Olivares y Cornelio Williams) |
| Dueña del proceso | Unidad de Titulación del ITI, representada por la docente asesora |
| Estado del documento | Versión completa: cubre las 8 etapas del diagrama de flujo v2 |

> **IMPORTANTE:** Este manual describe lo que el sistema hace hoy. Lo que todavía depende de una definición institucional se indica en la sección 16.

## 2. Control de versiones

| Versión | Fecha | Responsable | Descripción |
| --- | --- | --- | --- |
| 1.2 | 13/12/2026 | Equipo de desarrollo | Actas firmadas en PDF: el estudiante sube el acta de selección firmada (obligatoria para la declaración de idoneidad) y la Secretaría sube el acta de grado firmada (opcional). |
| 1.1 | 11/12/2026 | Equipo de desarrollo | El plan llega aprobado y ya no se niega: en el PIG el estudiante escribe al inscribirse el tema aprobado en Emprendimiento 1; en el Complexivo el Coordinador registra el tema que asigna el instituto. El Coordinador puede corregir un tema. Botón con forma de ojo para ver la contraseña. |
| 1.0 | 27/11/2026 | Equipo de desarrollo | Flujo v2 de 8 etapas (asesorías del 25/10 y 03/11): registro del estudiante, declaración de idoneidad, fecha límite y prórrogas, examen teórico y asesor del Complexivo, lectores, tribunal, acta de grado, actas imprimibles y reporte de seguimiento. |
| 0.2 | 17/10/2026 | Equipo de desarrollo | Control de nivel ≥ 3 en la inscripción; la aptitud se decide con la lista de requisitos. |
| 0.1 | 17/10/2026 | Equipo de desarrollo | Primera versión: inscripción, resultado del plan, aptitud y asignación de tutor. |

## 3. Introducción

SIGET-ITI es una aplicación web que registra y sigue, paso a paso, el proceso de titulación de cada estudiante del ITI. Antes de SIGET-ITI los datos estaban dispersos y no había una forma rápida de saber en qué etapa estaba cada estudiante.

Cada estudiante tiene un **expediente** por convocatoria. El expediente avanza por las 8 etapas del proceso y cada avance queda registrado con fecha, responsable y observación. En cada avance el estudiante recibe un correo informativo.

Lo usan seis tipos de usuario:

| Rol | Qué hace en el sistema |
| --- | --- |
| Estudiante | Se registra, elige su opción de titulación, sube el acta de selección firmada, propone tutor y consulta su expediente y sus actas |
| Coordinador de carrera | Registra el tema del Complexivo y corrige temas |
| Unidad de Titulación | Gestiona convocatorias y docentes, declara la idoneidad, asigna tutor, asesor, lectores y tribunal, registra notas del teórico y prórrogas |
| Docente | Como tutor califica el proyecto; como lector registra su nota; ve sus expedientes asignados |
| Secretaría de carrera | Registra las notas finales, genera el acta de grado y sube el acta de grado firmada |
| Administrador | Tiene todos los permisos |

## 4. Objetivo

Dar trazabilidad completa al proceso de titulación: saber en todo momento en qué etapa está cada estudiante, quién tomó cada decisión y cuándo, y mantener informado al estudiante por correo.

## 5. Alcance

El sistema cubre las 8 etapas del diagrama de flujo de titulación v2 aprobado por la docente asesora el 03/11/2026.

| Etapa | Qué se hace en el sistema | Quién |
| --- | --- | --- |
| 1. Registro en la convocatoria | El estudiante crea su cuenta desde la pantalla de inicio | Estudiante |
| 2. Selección de opción | Elige Proyecto Integrador de Grado (PIG) o Examen Complexivo; imprime el acta de selección y la sube firmada en PDF | Estudiante |
| 3. Registro de tema | El plan llega aprobado: PIG desde Emprendimiento 1 (el estudiante escribe el tema al inscribirse); Complexivo con el tema que asigna el instituto (lo registra el Coordinador). No se niega | Estudiante (PIG) y Coordinador (Complexivo) |
| 4. Declaración de idoneidad | Lista de requisitos que decide idóneo o no idóneo | Unidad de Titulación |
| 5. Responsable y fecha | PIG: tutor y fecha límite (6 meses), hasta 2 prórrogas de 3 meses. Complexivo: nota del teórico (2 oportunidades) y asesor con fecha | Unidad de Titulación |
| 6. Lectores y calificaciones (PIG) | Nota del tutor, asignación de 2 lectores y sus notas | Tutor, Unidad, Lectores |
| 7. Tribunal y fecha de defensa | Presidente, vocales y fecha | Unidad de Titulación |
| 8. Acta de grado | Nota de malla y de defensa; el sistema calcula la nota de grado y genera el acta | Secretaría |

Además: reporte de seguimiento por etapa con descarga para Excel, historial del expediente y correos automáticos.

Fuera del alcance, por decisión de la dueña del proceso:

- Carga de otros archivos (documento de tesis, rúbricas). Solo se registra la nota final de cada rúbrica. Las únicas cargas son las dos actas firmadas en PDF (F-04 y F-18).
- Bitácora de tutorías.
- Emisión de títulos y registro en el sistema nacional.
- Conexión con los sistemas académicos del ITI: los requisitos de idoneidad se comprueban fuera del sistema.

Limitaciones conocidas:

- No existe recuperación de contraseña desde la pantalla de inicio.
- Las decisiones registradas no se pueden deshacer desde las pantallas.

## 6. Requisitos para utilizar el sistema

| Requisito | Obligatorio | Recomendado |
| --- | --- | --- |
| Equipo | Computador con navegador web | Pantalla de 1280 px de ancho o más |
| Navegador | Chrome, Edge o Firefox actuales | La versión más reciente |
| Red | Acceso al servidor donde corre SIGET-ITI | Acceso a internet: los estilos (Bootstrap) se cargan desde internet |
| Usuario | Estudiantes: se registran solos. Docentes: los registra la Unidad de Titulación y reciben su usuario por correo. Personal administrativo: cuenta creada por el Administrador | — |
| Correo | Estudiantes: correo personal en el registro | Correo institucional, para recibir los avisos |

> **NOTA:** Un usuario sin rol puede iniciar sesión, pero solo verá el panel de control. Si le pasa, pida al Administrador que le asigne su rol.

## 7. Acceso al sistema

1. Abra el navegador y escriba la dirección de SIGET-ITI. En el entorno de desarrollo es `http://localhost:8000`.
2. En **Iniciar sesión**, escriba su **Usuario** y su **Contraseña**.
3. Pulse **Iniciar sesión**. El sistema abre el **Panel de control**.
4. Para salir, pulse **Cerrar sesión** al pie del menú lateral.

Si intenta abrir una pantalla sin haber iniciado sesión, el sistema le pide iniciar sesión y luego lo lleva a esa pantalla.

**Primer ingreso:** el usuario y la contraseña temporal del estudiante son su número de identificación; la contraseña temporal del docente es su nombre de usuario. Al ingresar, el sistema lo lleva a **Cambiar contraseña** y no le deja usar otra pantalla hasta que la cambie.

**Cambiar contraseña:** cualquier usuario puede hacerlo desde la opción **Cambiar contraseña** del menú. Pide la contraseña actual y la nueva dos veces.

**Cierre de sesión por inactividad:** si pasan **10 minutos** sin usar el sistema, la sesión se cierra sola. Al hacer clic o presionar una tecla después de ese tiempo, aparece el aviso «El tiempo de sesión ha expirado, por favor vuelva a iniciar sesión.» y el sistema lo lleva a la pantalla de inicio de sesión, donde debe ingresar de nuevo su usuario y contraseña. Mientras trabaja en una pantalla (clics, teclas o desplazamiento) la sesión se mantiene abierta, aunque no cambie de página. La sesión también termina al cerrar el navegador.

**Recuperación de acceso:** no hay opción «¿Olvidó su contraseña?». Solicite una nueva al Administrador.

> **ADVERTENCIA:** Nunca comparta su contraseña. Cada acción queda registrada a nombre del usuario que la hizo.

### Problemas frecuentes de acceso

| Problema | Causa probable | Qué hacer |
| --- | --- | --- |
| «Usuario o contraseña incorrectos» | Datos mal escritos; Bloq Mayús activado | Revise y vuelva a escribir |
| El estudiante no recuerda su usuario | — | Es su número de identificación |
| El docente no sabe su contraseña inicial | — | Es su nombre de usuario, que llegó a su correo |
| Siempre vuelve a «Cambiar contraseña» | Es el primer ingreso | Cambie la contraseña; luego verá su menú |
| Página de «acceso prohibido» (403) | La pantalla no corresponde a su rol | Use solo las opciones de su menú |
| «El tiempo de sesión ha expirado…» | Pasaron 10 minutos sin usar el sistema | Vuelva a ingresar con su usuario y contraseña |

## 8. Interfaz del sistema

Todas las pantallas tienen un menú lateral gris a la izquierda y el contenido a la derecha, con los colores institucionales del ITI (vino y plomo). Los mensajes del sistema aparecen arriba del contenido.

### Menú lateral

Arriba muestra el usuario conectado y su rol; debajo, solo las opciones que ese rol puede usar.

| Opción del menú | Estudiante | Coordinador | Titulación | Secretaría | Docente | Administrador |
| --- | --- | --- | --- | --- | --- | --- |
| Panel de control | Sí | Sí | Sí | Sí | Sí | Sí |
| Estudiantes | — | Sí | Sí | Sí | — | Sí |
| Convocatorias | Sí (solo abiertas) | Sí | Sí (gestiona) | Sí | — | Sí |
| Expedientes | Sí («Mis expedientes») | Sí | Sí | Sí | — | Sí |
| Gestión de docentes | — | — | Sí | — | — | Sí |
| Asignación de tutores | — | — | Sí | — | — | Sí |
| Mis expedientes (docente) | — | — | — | — | Sí | — |
| Reportes | — | Sí | Sí | Sí | — | Sí |
| Cambiar contraseña | Sí | Sí | Sí | Sí | Sí | Sí |

Al pie del menú está **Cerrar sesión**.

### Mensajes del sistema

| Color | Significado | Ejemplo |
| --- | --- | --- |
| Verde | La acción se guardó | «Asesor asignado.» |
| Celeste | Información | «El proceso de este expediente ya terminó; no se puede cambiar el tema.» |
| Amarillo | Advertencia; no se completó | «Ya existe una solicitud para este expediente.» |
| Rojo | Error que impide continuar | «La fecha límite de entrega venció…» |

### Estados del expediente

La etiqueta del estado es vino mientras el proceso avanza, verde cuando el estudiante se gradúa y roja cuando termina sin graduación.

| Etapa | Estado | Qué significa |
| --- | --- | --- |
| 2 | Opción de titulación seleccionada | Se inscribió en el Complexivo; espera el tema que asigna el instituto |
| 3 | Plan aprobado | PIG: desde la inscripción (plan aprobado en Emprendimiento 1). Complexivo: cuando el Coordinador registra el tema |
| 4 | Idóneo | Cumple los requisitos |
| 4 | No idóneo | No cumple; fin del proceso |
| 5 (PIG) | En desarrollo con tutor | Tiene tutor y fecha límite de entrega |
| 5 (PIG) | En primera prórroga / En segunda prórroga | No entregó a tiempo; nueva fecha límite |
| 5 (Complexivo) | Segunda oportunidad del teórico | Nota menor a 7 en la primera oportunidad |
| 5 (Complexivo) | Componente teórico aprobado | Nota de 7 o más |
| 5 (Complexivo) | Componente práctico con asesor | Tiene asesor y fecha del componente práctico |
| 6 (PIG) | Aprobado por el tutor | Nota del tutor de 7 o más |
| 6 (PIG) | En revisión de lectores | Los dos lectores revisan |
| 6 (PIG) | Aprobado por los lectores | Ambos lectores pusieron 7 o más |
| 7 | Defensa programada | Tiene tribunal y fecha de defensa |
| 8 | Graduado | Acta de grado registrada |
| — | Reprobado | Nota menor a 7, o venció la segunda prórroga sin entrega |

## 9. Funcionalidades

### F-01 Panel de control

**Quién:** todos los usuarios. Muestra cuatro tarjetas: Estudiantes registrados, Expedientes activos, Procesos aprobados (graduados) y Pendientes de revisión (Complexivo esperando su tema o expedientes esperando la idoneidad).

### F-02 Registro del estudiante (etapa 1)

**Objetivo:** que el estudiante cree su cuenta sin depender de nadie.

**Quién:** cualquier persona, sin iniciar sesión.

**Precondición:** hay una convocatoria abierta y vigente. Si no la hay, la pantalla lo indica y no muestra el formulario.

**Procedimiento:**

1. En la pantalla de inicio pulse **Regístrate en la convocatoria**.
2. Complete los datos y pulse **Registrarme**.

| Campo | Obligatorio | Restricciones |
| --- | --- | --- |
| Tipo de identificación | Sí | Cédula o Pasaporte |
| Número de identificación | Sí | La cédula se valida con el dígito verificador ecuatoriano; no puede estar registrada |
| Nombres / Apellidos | Sí | — |
| Correo personal | Sí | Ahí llegan el usuario y los avisos |
| Correo institucional | No | — |
| Celular | Sí | Solo números, 9 a 14 dígitos |
| Carrera | Sí | Lista de las 18 carreras del ITI |
| Nivel en el que estás matriculado | Sí | 1 a 4 |

**Resultado:** se crea la cuenta con usuario y contraseña temporal igual al número de identificación, y llega un correo de bienvenida. En el primer ingreso debe cambiar la contraseña.

| Mensaje | Significado |
| --- | --- |
| Registro realizado. Te enviamos tu usuario al correo… | Cuenta creada |
| El número de cédula no es válido. | El dígito verificador no coincide |
| Ya existe una cuenta con este número de identificación… | Ya se registró antes |
| No hay una convocatoria de titulación abierta. | Titulación no ha abierto la convocatoria |

### F-03 Seleccionar la opción de titulación (etapa 2)

**Quién:** Estudiante en **tercer nivel o superior**.

**Procedimiento:**

1. Pulse **Mis expedientes** → **+ Nueva inscripción**.
2. Elija la **Convocatoria** y la **Modalidad de titulación** (PIG o Examen Complexivo).
3. Solo si elige **PIG**, aparece **Tema de tu plan aprobado**: escriba el tema tal como quedó aprobado en la asignatura Emprendimiento 1 (obligatorio).
4. Pulse **Confirmar inscripción**.

**Resultado:**
- **PIG:** el expediente queda en **Plan aprobado** con su tema (el historial anota «Plan aprobado en la asignatura Emprendimiento 1.») y sigue la declaración de idoneidad.
- **Examen Complexivo:** el expediente queda en **Opción de titulación seleccionada** hasta que el Coordinador registre el tema asignado por el instituto.

En ambos casos el estudiante recibe correo.

| Mensaje | Significado |
| --- | --- |
| La titulación se inicia desde tercer nivel… | El estudiante está en nivel 1 o 2 |
| Ya tienes una inscripción en esta convocatoria. | Inscripción duplicada |
| La convocatoria ya no está disponible para inscripciones. | Se cerró mientras llenaba el formulario |
| Escribe el tema de tu plan aprobado en Emprendimiento 1. | Eligió PIG sin escribir el tema |

### F-04 Acta de selección de opción

**Quién:** el Estudiante (solo la suya), Coordinador, Titulación, Secretaría.

1. Abra el expediente con **Ver detalle**.
2. Pulse **Acta de selección de opción**. Se abre en una pestaña nueva con los datos del estudiante, la convocatoria, la opción elegida y las líneas de firma.
3. Pulse **Imprimir / Guardar PDF**.

#### Subir el acta firmada (Estudiante, obligatoria)

El acta tiene dos firmas: la del estudiante y la del coordinador de carrera. **Sin el acta firmada en el sistema, la Unidad de Titulación no puede declarar la idoneidad.**

1. Imprima el acta y fírmela junto con el coordinador de carrera.
2. Escanéela y guárdela como **PDF** (máximo **5 MB**).
3. En el detalle del expediente, tarjeta **Actas firmadas**, pulse **Seleccionar archivo**, elija el PDF y pulse **Subir acta firmada**.

**Resultado:** el acta aparece como **Subida** con el botón **Ver PDF firmado**, la fecha y quién la subió. Puede reemplazarla (**Reemplazar PDF**) mientras no se declare la idoneidad; las versiones anteriores quedan en **Versiones anteriores**. Después de la idoneidad ya no se cambia.

**Quién ve el PDF:** el propio estudiante y el personal que consulta expedientes (Coordinador, Titulación, Secretaría) y los docentes del expediente. Otro estudiante no puede abrirlo.

| Mensaje | Significado |
| --- | --- |
| El acta firmada debe subirse en formato PDF. | El archivo no termina en .pdf |
| El archivo no es un PDF válido… | El archivo tiene extensión .pdf pero no es un PDF (por ejemplo, una foto renombrada) |
| El archivo supera el máximo de 5 MB. | Escanee con menor resolución o en blanco y negro |
| El acta de selección firmada se sube antes de la declaración de idoneidad. | La idoneidad ya fue declarada |

### F-05 Convocatorias

**Quién:** Titulación y Administrador gestionan; Coordinador y Secretaría consultan; el Estudiante ve solo las abiertas.

- **+ Nueva convocatoria:** nombre, fecha de inicio y fecha de finalización (no anterior a la de inicio). Se crea **cerrada**.
- **Editar:** corrige nombre y fechas.
- **Abrir / Cerrar:** habilita o detiene registros e inscripciones. Un estudiante solo puede registrarse o inscribirse si la convocatoria está abierta **y** hoy está entre su inicio y su fin.
- **Ver inscritos:** lista de estudiantes inscritos con su estado.

### F-06 Consultar estudiantes y expedientes

- **Estudiantes:** tabla con cédula, nombre, carrera, modalidad y estado.
- **Expedientes:** filtros por Estado, Modalidad y Convocatoria. Cada fila tiene **Ver detalle**; según el rol aparecen también **Registrar tema** o **Declarar idoneidad**.

### F-07 Detalle del expediente

Muestra la información general (estudiante, convocatoria, modalidad, estado, etapa, tema), la propuesta y asignación de tutor (PIG), la tarjeta **Seguimiento de etapas** (desde la etapa 5: fecha límite, notas, asesor, lectores, tribunal y acta) y el **Historial del proceso** con cada cambio de estado y si el correo se envió.

Los botones de acción aparecen solo cuando el rol del usuario y el estado del expediente lo permiten. Así, cada persona ve únicamente lo que le toca hacer en ese momento.

### F-08 Tema de titulación (etapa 3)

El plan **no se aprueba ni se niega en la aplicación**: en el PIG ya viene aprobado de Emprendimiento 1 y en el Complexivo el tema lo asigna el instituto.

**Registrar el tema del Complexivo.** Quién: Coordinador. Precondición: expediente en Opción de titulación seleccionada.

1. Pulse **Registrar tema asignado** (en el detalle) o **Registrar tema** (en la lista de expedientes).
2. Escriba el **Tema del trabajo de titulación** (obligatorio).
3. Pulse **Guardar tema**.

**Resultado:** Plan aprobado, con correo al estudiante; sigue la declaración de idoneidad.

**Corregir un tema** (por ejemplo, un error de escritura del estudiante). Quién: Coordinador. Precondición: el expediente tiene tema y su proceso no terminó.

1. En el detalle, pulse **Corregir tema**.
2. Cambie el texto y pulse **Guardar tema**.

**Resultado:** el tema cambia, el estado no. En **Observaciones administrativas** queda la fecha, quién lo corrigió y el tema anterior.

### F-09 Declaración de idoneidad (etapa 4)

**Quién:** Unidad de Titulación. **Precondición:** Plan aprobado y **acta de selección firmada subida** por el estudiante (F-04). Mientras falte, el botón **Declarar idoneidad** aparece deshabilitado y la tarjeta **Actas firmadas** indica que está pendiente.

1. Pulse **Declarar idoneidad**.
2. Marque los requisitos que cumple: malla cumplida hasta el primer módulo de cuarto nivel, prácticas preprofesionales, vinculación con la sociedad, certificación de idioma A2, sin deudas. Las horas de prácticas y de vinculación son informativas.
3. Si falta algún requisito, escriba las **Observaciones** (obligatorias en ese caso).
4. Pulse **Guardar declaración**.

**Resultado:** **Idóneo** si los cinco requisitos están marcados; si falta uno, **No idóneo** y termina el proceso. El estudiante recibe por correo los requisitos pendientes.

### F-10 Proponer tutor (PIG)

**Quién:** Estudiante con expediente PIG Idóneo y sin solicitud previa.

1. Pulse **Proponer tutor**.
2. Elija un docente y explique por qué, o deje la decisión a Titulación.
3. Envíe la solicitud. Queda en la bandeja de Titulación.

### F-11 Asignar tutor y fecha límite (etapa 5, PIG)

**Quién:** Unidad de Titulación.

1. En **Asignación de tutores** pulse **Asignar** (o **Asignar tutor oficialmente** en el expediente).
2. Elija el **Tutor oficialmente asignado** (viene preseleccionado si el estudiante propuso uno).
3. Revise la **Fecha límite de entrega**: el sistema sugiere 6 meses desde hoy.
4. Pulse **Confirmar asignación oficial**.

**Resultado:** En desarrollo con tutor; correo al estudiante; el proyecto aparece en **Mis expedientes** del docente.

### F-12 Prórrogas y reprobado por plazo (etapa 5, PIG)

**Quién:** Unidad de Titulación.

- **Registrar prórroga:** si el estudiante no entregó en la fecha límite. El sistema sugiere 3 meses más desde la fecha vigente; la nueva fecha debe ser posterior. Se permiten **dos prórrogas**.
- **Registrar reprobado por plazo:** disponible en la segunda prórroga. Termina el proceso como **Reprobado** con la observación registrada.

### F-13 Nota del examen teórico (etapa 5, Complexivo)

**Quién:** Unidad de Titulación. **Precondición:** Complexivo Idóneo o en segunda oportunidad.

1. Pulse **Nota del examen teórico**, escriba la nota (0 a 10) y pulse **Guardar nota**.
2. Con 7 o más: **Componente teórico aprobado**. Con menos de 7 en la primera oportunidad: **Segunda oportunidad del teórico**. Con menos de 7 en la segunda: **Reprobado**.

### F-14 Asesor del componente práctico (etapa 5, Complexivo)

**Quién:** Unidad de Titulación. **Precondición:** Componente teórico aprobado.

Pulse **Asesor del componente práctico**, elija el docente y la fecha del componente práctico (no puede ser pasada) y pulse **Asignar asesor**.

### F-15 Calificación del tutor (etapa 6, PIG)

**Quién:** el docente tutor del expediente.

1. En **Mis expedientes** abra el expediente y pulse **Calificación del tutor**.
2. Escriba la nota final de la rúbrica y pulse **Confirmar entrega y guardar nota**. Con esto confirma que el estudiante entregó a tiempo.

**Resultado:** con 7 o más, **Aprobado por el tutor** y aviso a la Unidad de Titulación; con menos, **Reprobado**. Si la fecha límite ya venció, el sistema no acepta la nota: la Unidad debe registrar una prórroga o el reprobado.

### F-16 Lectores y sus notas (etapa 6, PIG)

- **Asignar lectores** (Unidad de Titulación): elige el lector especialista y el metodológico. Deben ser docentes distintos y ninguno puede ser el tutor. Estado: **En revisión de lectores**.
- **Calificación del lector** (cada lector, desde **Mis expedientes**): registra la nota final de su rúbrica. Cuando están las dos notas: si ambas son 7 o más, **Aprobado por los lectores**; si no, **Reprobado**.

### F-17 Tribunal y fecha de defensa (etapa 7)

**Quién:** Unidad de Titulación. **Precondición:** PIG Aprobado por los lectores o Complexivo con asesor.

Pulse **Tribunal y fecha de defensa**, elija **Presidente**, **Vocal 1** y opcionalmente **Vocal 2** (sin repetir docentes), la **Fecha de defensa** (hoy o futura) y pulse **Registrar tribunal**. Estado: **Defensa programada**.

### F-18 Acta de grado (etapa 8)

**Quién:** Secretaría de carrera. **Precondición:** Defensa programada y que ya sea la fecha de la defensa o posterior.

1. Abra el expediente y pulse **Acta de grado**.
2. Escriba la **nota de la malla curricular** y la **nota de la defensa**. La nota del trabajo (tutor en PIG, teórico en Complexivo) ya está en el sistema.
3. Pulse **Registrar notas y generar acta**.
4. Pulse **Imprimir acta de grado** → **Imprimir / Guardar PDF**.

**Resultado:** la **nota de grado** es el promedio de las tres notas. El expediente pasa a **Graduado** y el estudiante recibe un correo. El acta muestra las tres notas, la nota de grado y el tribunal con sus firmas.

#### Subir el acta de grado firmada (Secretaría, opcional)

Cuando el acta esté firmada por el tribunal, el graduado y la Secretaría, escanéela en **PDF** (máximo 5 MB) y súbala en la tarjeta **Actas firmadas** del expediente con **Subir acta firmada**. Es un respaldo: el estudiante queda graduado aunque no se suba. Se puede reemplazar y las versiones anteriores quedan guardadas.

| Mensaje | Significado |
| --- | --- |
| El acta se registra en la fecha de defensa… | Aún no llega el día de la defensa |
| El acta se genera cuando la defensa está programada. | Falta el tribunal |

### F-19 Mis expedientes (docente)

Lista los expedientes en los que el docente participa como tutor, asesor, lector o miembro del tribunal, con su papel en cada uno y el botón de la acción que le toca.

### F-20 Reporte de seguimiento

**Quién:** Coordinador, Titulación, Secretaría, Administrador.

1. Pulse **Reportes**.
2. Filtre por **Convocatoria**, **Carrera** y **Opción**, y pulse **Filtrar** (**Limpiar** quita los filtros).
3. Revise las tarjetas (Expedientes, Graduados, Terminados sin graduarse, PIG con plazo vencido), la tabla **Expedientes por etapa** y el **Detalle por estudiante** con su etapa, estado, fecha límite (marcada **Vencido** si pasó) y días en el estado.
4. Pulse **Descargar para Excel** para obtener el mismo listado como archivo.

### F-21 Gestión de docentes

**Quién:** Titulación y Administrador.

- **Buscar docente** por nombre, usuario, correo, carrera o especialidad.
- **+ Nuevo docente** / **Editar:** usuario (no se cambia después), nombres, apellidos, correo institucional (único), **Carrera** (lista de carreras del ITI), especialidad, título y **Disponible para nuevas tutorías**. Solo los docentes disponibles aparecen en las listas de tutores, asesores, lectores y tribunal.
- **Acceso del docente:** al registrarlo, el docente recibe por correo su usuario. Su primera contraseña es su nombre de usuario y el sistema le pide cambiarla en su primer ingreso.

### F-22 Correos informativos automáticos

Cada cambio de estado envía un correo al estudiante con el mensaje de la etapa, la convocatoria, la opción, el estado, la fecha y la observación; según la etapa incluye el tutor o asesor, la fecha límite, la fecha de defensa, el tribunal o las notas. Cuando el tutor aprueba, también se avisa a la Unidad de Titulación. En el historial, la columna **Correo informativo** muestra «Enviado» o «No enviado» con el motivo.

> **IMPORTANTE:** Si el correo falla, el proceso igual avanza y el fallo queda registrado.

## 10. Flujo de trabajo

![Diagrama de flujo de titulación v2](diagramas/diagrama_flujo_titulacion_v2.png)

Cada cambio de estado queda en el historial y envía un correo. El sistema rechaza cualquier cambio que no esté en el diagrama.

**Proyecto Integrador de Grado:** idóneo → tutor con fecha límite (6 meses) → hasta dos prórrogas de 3 meses → nota del tutor → dos lectores → tribunal → acta de grado.

**Examen Complexivo:** idóneo → examen teórico (dos oportunidades) → asesor del componente práctico → tribunal → acta de grado.

**Terminan el proceso:** no idóneo, cualquier nota menor a 7 (tutor, lector o segunda oportunidad del teórico) y vencer la segunda prórroga sin entrega.

**Nota mínima:** 7 sobre 10 en todas las calificaciones.

## 11. Casos de uso

| Código | Actor | Objetivo | Funciones |
| --- | --- | --- | --- |
| CU-001 | Unidad de Titulación | Abrir una convocatoria | F-05 |
| CU-002 | Estudiante | Registrarse, elegir su opción y subir el acta de selección firmada | F-02, F-03, F-04 |
| CU-003 | Coordinador | Registrar el tema del Complexivo y corregir temas | F-08 |
| CU-004 | Unidad de Titulación | Declarar la idoneidad | F-09 |
| CU-005 | Estudiante y Unidad | Proponer y asignar tutor con fecha límite | F-10, F-11 |
| CU-006 | Unidad de Titulación | Registrar prórrogas o reprobado por plazo | F-12 |
| CU-007 | Unidad de Titulación | Registrar el examen teórico y el asesor | F-13, F-14 |
| CU-008 | Tutor, Unidad y Lectores | Calificar el proyecto | F-15, F-16 |
| CU-009 | Unidad de Titulación | Registrar tribunal y fecha de defensa | F-17 |
| CU-010 | Secretaría | Registrar el acta de grado y subirla firmada | F-18 |
| CU-011 | Coordinador, Titulación, Secretaría | Consultar el avance | F-20 |

Cada caso sigue los pasos de su función. Los flujos alternativos son los resultados que terminan el proceso (sección 10) y los mensajes de error de cada función.

## 12. Errores frecuentes

| Problema | Posible causa | Solución |
| --- | --- | --- |
| No aparece el formulario de registro | No hay convocatoria abierta y vigente | Titulación debe abrirla (F-05) |
| No aparece «+ Nueva inscripción» | Nivel 1 o 2, ya inscrito o sin convocatoria vigente | Revise nivel y fechas |
| No aparece un botón de acción en el expediente | El estado no corresponde o el rol no es el responsable | Revise la etapa en la sección 10 |
| «Declarar idoneidad» aparece deshabilitado | Falta el acta de selección firmada | El estudiante la sube en el detalle del expediente (F-04) |
| El estudiante ya no puede subir el acta de selección | La idoneidad ya se declaró | Si hay que corregirla, contacte a soporte técnico |
| La Secretaría no ve «Acta de grado» | El expediente no tiene tribunal | Titulación registra el tribunal (F-17) |
| La Secretaría no puede guardar el acta | Aún no es la fecha de defensa | Registre el acta el día de la defensa o después |
| El tutor no puede poner la nota | Venció la fecha límite | Titulación registra una prórroga |
| Un docente no aparece en las listas | No está disponible o no tiene rol docente | Editarlo en Gestión de docentes |
| El estudiante no recibió el correo | Correo mal escrito, spam o falla del servidor | Revise «Correo informativo» en el historial |
| Se registró algo por error | Las decisiones no se deshacen desde las pantallas | Contacte a soporte técnico |

## 13. Preguntas frecuentes

**¿Cuál es mi usuario?** Su número de identificación. La primera contraseña también; el sistema le pide cambiarla.

**¿Puedo cambiar mi opción de titulación?** No desde el sistema. Consulte a la Unidad de Titulación.

**¿Quién decide mi tutor?** La Unidad de Titulación; su propuesta es una sugerencia.

**¿Cuánto tiempo tengo para entregar el PIG?** 6 meses desde la asignación del tutor, más dos prórrogas de 3 meses si las necesita.

**¿Cómo se calcula la nota de grado?** Promedio de la nota de la malla, la nota del trabajo (tutor o examen teórico) y la nota de la defensa.

**¿Dónde veo mis actas?** En **Mis expedientes** → **Ver detalle**: **Acta de selección de opción** siempre; **Imprimir acta de grado** cuando se haya registrado.

**¿Tengo que subir documentos?** Solo uno: el **acta de selección de opción firmada**, en PDF de hasta 5 MB (F-04). Sin ella no se puede declarar su idoneidad. El acta de grado firmada la sube la Secretaría.

## 14. Buenas prácticas

- Revise antes de guardar: las decisiones no se deshacen y cada una envía un correo.
- Confirme el estudiante (cédula) y el expediente antes de registrar notas.
- Escriba observaciones que el estudiante pueda entender; llegan en el correo.
- Mantenga actualizada la disponibilidad de los docentes.
- Cierre sesión al terminar, sobre todo en equipos compartidos. Si lo olvida, el sistema la cierra tras 10 minutos sin uso.

## 15. Soporte

Contacte a soporte si un problema persiste o si necesita corregir un dato guardado por error. Incluya su usuario y rol, fecha y hora, pantalla, número de expediente, mensaje exacto y una captura de pantalla.

> **ADVERTENCIA:** Nunca envíe su contraseña en el reporte.

## 16. Información pendiente de validación

| Pendiente | Dónde obtenerlo |
| --- | --- |
| Formato oficial del acta de selección y del acta de grado | Docente asesora / Unidad de Titulación |
| Ciudad que figura en las actas (hoy «Quito») | Unidad de Titulación |
| Dirección web de producción | TI del ITI al definir el despliegue |
| Canal oficial de soporte | Unidad de Titulación |
| Recuperación de contraseña | Equipo de desarrollo |
| Remitente oficial de los correos (cuenta institucional) | TI del ITI |
