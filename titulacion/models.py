
from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.utils import timezone


# Las notas van de 0 a 10 con dos decimales.
NOTA_VALIDADORES = [MinValueValidator(0), MaxValueValidator(10)]


# Oferta académica del ITI (iti.edu.ec, noviembre 2026):
# presencial, híbrida y en línea. Se elige de una lista
# para evitar errores de escritura.
CARRERAS = [
    (nombre, nombre)
    for nombre in [
        "Técnico Superior en Enfermería",
        "Técnico Superior en Guía Nacional de Turismo",
        "Técnico Superior en Instalación y Mantenimiento de Redes",
        "Técnico Superior en Ventas",
        "Tecnología Superior en Administración",
        "Tecnología Superior en Contabilidad",
        "Tecnología Superior en Desarrollo de Software",
        "Tecnología Superior en Diseño Gráfico",
        "Tecnología Superior en Educación Básica",
        "Tecnología Superior en Educación Inicial",
        "Tecnología Superior en Electricidad",
        "Tecnología Superior en Gastronomía",
        "Tecnología Superior en Gestión de Talento Humano",
        "Tecnología Superior en Gestión Pública",
        "Tecnología Superior en Marketing",
        "Tecnología Superior en Procesamiento de Alimentos",
        "Tecnología Superior en Redes y Telecomunicaciones",
        "Tecnología Superior en Turismo",
    ]
]

# ==========================================
# ESTUDIANTES
# ==========================================

class Estudiante(models.Model):

    usuario = models.OneToOneField(
        User,
        on_delete=models.PROTECT,
        related_name="perfil_estudiante",
    )

    TIPOS_IDENTIFICACION = [
        ("CEDULA", "Cédula"),
        ("PASAPORTE", "Pasaporte"),
    ]

    tipo_identificacion = models.CharField(
        max_length=10,
        choices=TIPOS_IDENTIFICACION,
        default="CEDULA",
    )

    # Número de cédula o de pasaporte. Es también el
    # usuario con el que el estudiante ingresa al sistema.
    cedula = models.CharField(
        max_length=20,
        unique=True,
        verbose_name="Número de identificación",
    )

    nombres = models.CharField(max_length=100)
    apellidos = models.CharField(max_length=100)
    carrera = models.CharField(max_length=150, choices=CARRERAS)

    # Nivel en el que está matriculado (las carreras del ITI
    # tienen cuatro). La titulación empieza en tercer nivel
    # (Emprendimiento Tecnológico 1).
    NIVELES = [(n, f"Nivel {n}") for n in range(1, 5)]

    nivel = models.PositiveSmallIntegerField(
        choices=NIVELES,
        validators=[MinValueValidator(1), MaxValueValidator(4)],
    )

    correo = models.EmailField(verbose_name="Correo personal")

    correo_institucional = models.EmailField(blank=True)

    celular = models.CharField(max_length=15, blank=True)

    # La contraseña inicial es temporal (el número de
    # identificación): debe cambiarse en el primer ingreso.
    debe_cambiar_clave = models.BooleanField(default=False)

    NIVEL_MINIMO_TITULACION = 3

    @property
    def puede_iniciar_titulacion(self):
        return self.nivel >= self.NIVEL_MINIMO_TITULACION

    def __str__(self):
        return f"{self.nombres} {self.apellidos}"


# ==========================================
# CONVOCATORIAS
# ==========================================

class Convocatoria(models.Model):

    nombre = models.CharField(max_length=150)
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    activa = models.BooleanField(default=True)

    def __str__(self):
        return self.nombre


# ==========================================
# EXPEDIENTES
# ==========================================

class Expediente(models.Model):

    MODALIDADES = [
        ("PIG", "Proyecto Integrador de Grado"),
        ("COMPLEXIVO", "Examen Complexivo"),
    ]

    # Estados del proceso según el diagrama de flujo v2
    # (columnas = etapas, decisiones = bifurcaciones).
    # La etapa 1 (registro del estudiante) crea la cuenta;
    # el expediente nace en la etapa 2.
    ESTADOS = [
        # Etapa 2: selección de opción de titulación
        ("OPCION_SELECCIONADA", "Opción de titulación seleccionada"),

        # Etapa 3: registro de tema de titulación. El plan llega
        # aprobado: en el PIG viene de Emprendimiento 1 y en el
        # Complexivo el instituto asigna el tema. No se niega.
        ("PLAN_APROBADO", "Plan aprobado"),

        # Etapa 4: declaración de idoneidad
        ("IDONEO", "Idóneo"),
        ("NO_IDONEO", "No idóneo"),

        # Etapa 5: asignación de responsable y fecha
        # PIG
        ("EN_DESARROLLO", "En desarrollo con tutor"),
        ("PRORROGA_1", "En primera prórroga"),
        ("PRORROGA_2", "En segunda prórroga"),
        # Complexivo
        ("SEGUNDA_OPORTUNIDAD", "Segunda oportunidad del teórico"),
        ("TEORICO_APROBADO", "Componente teórico aprobado"),
        ("ASESOR_ASIGNADO", "Componente práctico con asesor"),

        # Etapa 6: asignación de lectores y calificaciones (PIG)
        ("APROBADO_TUTOR", "Aprobado por el tutor"),
        ("EN_LECTURA", "En revisión de lectores"),
        ("APROBADO_LECTORES", "Aprobado por los lectores"),

        # Etapa 7: registro de tribunal y fecha de defensa
        ("DEFENSA_PROGRAMADA", "Defensa programada"),

        # Etapa 8: acta de grado
        ("GRADUADO", "Graduado"),

        # Fin por nota menor a 7 o por vencer la prórroga 2
        ("REPROBADO", "Reprobado"),
    ]

    # Cambios de estado permitidos desde cada estado.
    # Cualquier cambio que no esté aquí es rechazado.
    TRANSICIONES = {
        "OPCION_SELECCIONADA": ["PLAN_APROBADO"],
        "PLAN_APROBADO": ["IDONEO", "NO_IDONEO"],
        "IDONEO": [
            "EN_DESARROLLO",
            "TEORICO_APROBADO",
            "SEGUNDA_OPORTUNIDAD",
        ],
        "EN_DESARROLLO": ["APROBADO_TUTOR", "PRORROGA_1", "REPROBADO"],
        "PRORROGA_1": ["APROBADO_TUTOR", "PRORROGA_2", "REPROBADO"],
        "PRORROGA_2": ["APROBADO_TUTOR", "REPROBADO"],
        "APROBADO_TUTOR": ["EN_LECTURA"],
        "EN_LECTURA": ["APROBADO_LECTORES", "REPROBADO"],
        "APROBADO_LECTORES": ["DEFENSA_PROGRAMADA"],
        "SEGUNDA_OPORTUNIDAD": ["TEORICO_APROBADO", "REPROBADO"],
        "TEORICO_APROBADO": ["ASESOR_ASIGNADO"],
        "ASESOR_ASIGNADO": ["DEFENSA_PROGRAMADA"],
        "DEFENSA_PROGRAMADA": ["GRADUADO"],
        "NO_IDONEO": [],
        "REPROBADO": [],
        "GRADUADO": [],
    }

    # Estados que solo existen en una de las dos opciones.
    SOLO_PIG = {
        "EN_DESARROLLO",
        "PRORROGA_1",
        "PRORROGA_2",
        "APROBADO_TUTOR",
        "EN_LECTURA",
        "APROBADO_LECTORES",
    }

    SOLO_COMPLEXIVO = {
        "SEGUNDA_OPORTUNIDAD",
        "TEORICO_APROBADO",
        "ASESOR_ASIGNADO",
    }

    # Estados en los que el proceso termina sin graduarse.
    FINALES_SIN_EXITO = {
        "NO_IDONEO",
        "REPROBADO",
    }

    # Estados del PIG en los que el estudiante debe entregar
    # el proyecto antes de la fecha límite vigente.
    PLAZO_PIG = ["EN_DESARROLLO", "PRORROGA_1", "PRORROGA_2"]

    ETAPA_POR_ESTADO = {
        "OPCION_SELECCIONADA": 2,
        "PLAN_APROBADO": 3,
        "IDONEO": 4,
        "NO_IDONEO": 4,
        "EN_DESARROLLO": 5,
        "PRORROGA_1": 5,
        "PRORROGA_2": 5,
        "SEGUNDA_OPORTUNIDAD": 5,
        "TEORICO_APROBADO": 5,
        "ASESOR_ASIGNADO": 5,
        "REPROBADO": 5,
        "APROBADO_TUTOR": 6,
        "EN_LECTURA": 6,
        "APROBADO_LECTORES": 6,
        "DEFENSA_PROGRAMADA": 7,
        "GRADUADO": 8,
    }

    NOMBRES_ETAPA = {
        1: "Registro en la convocatoria",
        2: "Selección de opción de titulación",
        3: "Registro de tema de titulación",
        4: "Declaración de idoneidad",
        5: "Asignación de responsable y fecha",
        6: "Asignación de lectores y calificaciones",
        7: "Registro de tribunal y fecha de defensa",
        8: "Acta de grado",
    }

    # Nota mínima para aprobar cada calificación.
    NOTA_MINIMA = 7

    estudiante = models.ForeignKey(
        Estudiante,
        on_delete=models.PROTECT,
        related_name="expedientes",
    )

    convocatoria = models.ForeignKey(
        Convocatoria,
        on_delete=models.PROTECT,
        related_name="expedientes",
    )

    modalidad = models.CharField(
        max_length=20,
        choices=MODALIDADES,
    )

    estado = models.CharField(
        max_length=20,
        choices=ESTADOS,
        default="OPCION_SELECCIONADA",
    )

    fecha_registro = models.DateTimeField(
        auto_now_add=True,
    )

    observaciones = models.TextField(blank=True)

    # PIG: lo escribe el estudiante al inscribirse (plan aprobado
    # en Emprendimiento 1). Complexivo: lo registra el Coordinador
    # con el tema que asigna el instituto. El Coordinador puede
    # corregirlo mientras el proceso no termine.
    tema = models.CharField(
        max_length=300,
        blank=True,
        verbose_name="Tema del trabajo de titulación",
    )

    # Etapa 5: fecha que tiene el responsable para entregar.
    # En el PIG cambia con cada prórroga; en el complexivo
    # es la fecha del componente práctico.
    fecha_limite = models.DateField(null=True, blank=True)

    # Etapa 5 (complexivo): nota vigente del examen teórico
    # (1.ª o 2.ª oportunidad) y asesor del componente práctico.
    nota_teorico = models.DecimalField(
        max_digits=4, decimal_places=2,
        null=True, blank=True,
        validators=NOTA_VALIDADORES,
    )

    asesor = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="expedientes_asesorados",
    )

    # Etapa 6 (PIG): nota final de la rúbrica del tutor
    # y de cada lector. Solo se registra la nota final.
    nota_tutor = models.DecimalField(
        max_digits=4, decimal_places=2,
        null=True, blank=True,
        validators=NOTA_VALIDADORES,
    )

    lector_especialista = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="lecturas_especialista",
    )

    lector_metodologico = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="lecturas_metodologico",
    )

    nota_lector_especialista = models.DecimalField(
        max_digits=4, decimal_places=2,
        null=True, blank=True,
        validators=NOTA_VALIDADORES,
    )

    nota_lector_metodologico = models.DecimalField(
        max_digits=4, decimal_places=2,
        null=True, blank=True,
        validators=NOTA_VALIDADORES,
    )

    # Etapa 7: tribunal y fecha de defensa.
    tribunal = models.ManyToManyField(
        User,
        blank=True,
        related_name="tribunales",
    )

    fecha_defensa = models.DateField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["estudiante", "convocatoria"],
                name="unique_estudiante_convocatoria",
            )
        ]

    def transiciones_permitidas(self):

        excluidos = (
            self.SOLO_COMPLEXIVO
            if self.modalidad == "PIG"
            else self.SOLO_PIG
        )

        return [
            estado
            for estado in self.TRANSICIONES.get(self.estado, [])
            if estado not in excluidos
        ]

    def puede_cambiar_a(self, nuevo_estado):

        return nuevo_estado in self.transiciones_permitidas()

    def cambiar_estado(self, nuevo_estado, usuario=None, observacion=""):

        if not self.puede_cambiar_a(nuevo_estado):
            raise ValidationError(
                f"No se puede pasar de {self.get_estado_display()} "
                f"a {dict(self.ESTADOS).get(nuevo_estado, nuevo_estado)}."
            )

        anterior = self.estado

        self.estado = nuevo_estado
        self.save(update_fields=["estado"])

        return HistorialExpediente.objects.create(
            expediente=self,
            estado_anterior=anterior,
            estado_nuevo=nuevo_estado,
            usuario=usuario,
            observacion=observacion,
        )

    @property
    def etapa(self):
        return self.ETAPA_POR_ESTADO.get(self.estado)

    @property
    def nombre_etapa(self):
        return self.NOMBRES_ETAPA.get(self.etapa, "")

    def acta_firmada(self, tipo):
        """Versión vigente (la más reciente) del acta firmada de ese tipo."""

        return self.actas_firmadas.filter(tipo=tipo).order_by("-fecha", "-id").first()

    @property
    def tiene_acta_seleccion_firmada(self):
        return self.actas_firmadas.filter(tipo="SELECCION").exists()

    @property
    def finalizado(self):
        return not self.TRANSICIONES.get(self.estado)

    @property
    def nota_trabajo(self):
        # Nota que la secretaría no digita en el acta: se trae
        # del teórico (complexivo) o del tutor (PIG).
        if self.modalidad == "COMPLEXIVO":
            return self.nota_teorico
        return self.nota_tutor

    @property
    def color_estado(self):

        if self.estado == "GRADUADO":
            return "success"

        if self.estado in self.FINALES_SIN_EXITO:
            return "danger"

        return "primary"

    def __str__(self):
        return f"{self.estudiante} - {self.convocatoria}"


# ==========================================
# HISTORIAL DE ESTADOS DEL EXPEDIENTE
# ==========================================

class HistorialExpediente(models.Model):

    expediente = models.ForeignKey(
        Expediente,
        on_delete=models.PROTECT,
        related_name="historial",
    )

    estado_anterior = models.CharField(
        max_length=20,
        choices=Expediente.ESTADOS,
        blank=True,
    )

    estado_nuevo = models.CharField(
        max_length=20,
        choices=Expediente.ESTADOS,
    )

    # Fecha y hora del sistema (trazabilidad).
    fecha = models.DateTimeField(default=timezone.now)

    usuario = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="cambios_expediente",
    )

    observacion = models.TextField(blank=True)

    class Meta:
        verbose_name = "Historial del expediente"
        verbose_name_plural = "Historial de expedientes"
        ordering = ["fecha", "id"]

    def __str__(self):
        return (
            f"Expediente #{self.expediente_id}: "
            f"{self.estado_anterior or '-'} -> {self.estado_nuevo}"
        )


# ==========================================
# DECLARACIÓN DE IDONEIDAD (ETAPA 4)
# El modelo conserva su nombre original
# (VerificacionAptitud) para no renombrar la tabla.
# ==========================================

class VerificacionAptitud(models.Model):

    # Requisitos del diagrama: (campo, nombre legible).
    REQUISITOS = [
        ("malla_cumplida", "Malla cumplida hasta el primer módulo de cuarto nivel"),
        ("practicas_cumplidas", "Prácticas preprofesionales"),
        ("vinculacion_cumplida", "Vinculación con la sociedad"),
        ("idioma_a2", "Certificación de idioma nivel A2"),
        ("sin_deudas", "Sin deudas con la institución"),
    ]

    expediente = models.OneToOneField(
        Expediente,
        on_delete=models.PROTECT,
        related_name="verificacion_aptitud",
    )

    malla_cumplida = models.BooleanField(default=False)

    practicas_cumplidas = models.BooleanField(default=False)

    # Las horas son informativas: varían según la carrera
    # y el check es el que decide el cumplimiento.
    horas_practicas = models.PositiveIntegerField(
        null=True,
        blank=True,
    )

    vinculacion_cumplida = models.BooleanField(default=False)

    horas_vinculacion = models.PositiveIntegerField(
        null=True,
        blank=True,
    )

    idioma_a2 = models.BooleanField(default=False)

    sin_deudas = models.BooleanField(default=False)

    observaciones = models.TextField(blank=True)

    verificado_por = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="verificaciones_aptitud",
    )

    fecha = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = "Declaración de idoneidad"
        verbose_name_plural = "Declaraciones de idoneidad"

    @property
    def requisitos_pendientes(self):
        return [
            nombre
            for campo, nombre in self.REQUISITOS
            if not getattr(self, campo)
        ]

    @property
    def cumple_todo(self):
        return not self.requisitos_pendientes

    def __str__(self):
        return f"Idoneidad del expediente #{self.expediente_id}"


# ==========================================
# CORREOS INFORMATIVOS ENVIADOS
# ==========================================

class CorreoEnviado(models.Model):

    expediente = models.ForeignKey(
        Expediente,
        on_delete=models.PROTECT,
        related_name="correos",
    )

    # Cambio de estado que originó el correo.
    cambio = models.ForeignKey(
        HistorialExpediente,
        on_delete=models.PROTECT,
        related_name="correos",
    )

    destinatarios = models.TextField()

    asunto = models.CharField(max_length=255)

    fecha = models.DateTimeField(default=timezone.now)

    enviado = models.BooleanField(default=False)

    # Motivo del fallo cuando no se pudo enviar.
    error = models.TextField(blank=True)

    class Meta:
        verbose_name = "Correo enviado"
        verbose_name_plural = "Correos enviados"
        ordering = ["fecha", "id"]

    def __str__(self):
        return f"{self.asunto} ({self.destinatarios})"


# ==========================================
# ACTA DE GRADO (ETAPA 8)
# ==========================================

class ActaGrado(models.Model):

    expediente = models.OneToOneField(
        Expediente,
        on_delete=models.PROTECT,
        related_name="acta_grado",
    )

    # La digita la secretaría: promedio de la malla curricular.
    nota_malla = models.DecimalField(
        max_digits=4, decimal_places=2,
        validators=NOTA_VALIDADORES,
    )

    # Se copia del expediente: nota del teórico (complexivo)
    # o nota del tutor (PIG).
    nota_trabajo = models.DecimalField(
        max_digits=4, decimal_places=2,
        validators=NOTA_VALIDADORES,
    )

    # La digita la secretaría el día de la defensa: componente
    # práctico (complexivo) o defensa (PIG). Por ahora es una
    # sola nota del tribunal.
    nota_defensa = models.DecimalField(
        max_digits=4, decimal_places=2,
        validators=NOTA_VALIDADORES,
    )

    # Promedio de las tres notas anteriores.
    nota_grado = models.DecimalField(
        max_digits=4, decimal_places=2,
        validators=NOTA_VALIDADORES,
    )

    registrada_por = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="actas_registradas",
    )

    fecha = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = "Acta de grado"
        verbose_name_plural = "Actas de grado"

    def __str__(self):
        return f"Acta de grado del expediente #{self.expediente_id}"


# ==========================================
# ACTAS FIRMADAS (PDF ESCANEADO)
# ==========================================

def ruta_acta_firmada(acta, nombre):
    """actas_firmadas/<expediente>/<tipo>_<fecha>.pdf: el nombre lo pone
    el sistema, no el usuario."""

    return (
        f"actas_firmadas/{acta.expediente_id}/"
        f"{acta.tipo.lower()}_{timezone.now():%Y%m%d_%H%M%S}.pdf"
    )


class ActaFirmada(models.Model):
    """Acta impresa, firmada y escaneada. Cada subida es un registro:
    la más reciente es la vigente y las anteriores quedan como historial.

    - Acta de selección de opción (etapa 2): la sube el estudiante y es
      obligatoria para declarar la idoneidad.
    - Acta de grado (etapa 8): la sube la Secretaría; es opcional."""

    SELECCION = "SELECCION"
    GRADO = "GRADO"

    TIPOS = [
        (SELECCION, "Acta de selección de opción"),
        (GRADO, "Acta de grado"),
    ]

    expediente = models.ForeignKey(
        Expediente,
        on_delete=models.PROTECT,
        related_name="actas_firmadas",
    )

    tipo = models.CharField(max_length=20, choices=TIPOS)

    archivo = models.FileField(upload_to=ruta_acta_firmada, max_length=255)

    # Nombre con el que el usuario subió el archivo (solo informativo).
    nombre_original = models.CharField(max_length=255, blank=True)

    subida_por = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="actas_firmadas_subidas",
    )

    fecha = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = "Acta firmada"
        verbose_name_plural = "Actas firmadas"
        ordering = ["-fecha", "-id"]

    def __str__(self):
        return f"{self.get_tipo_display()} firmada del expediente #{self.expediente_id}"


# ==========================================
# ASIGNACIÓN DE TUTORES
# ==========================================

class AsignacionTutor(models.Model):

    ESTADOS = [
        ("SIN_PROPUESTA", "Sin propuesta del estudiante"),
        ("PENDIENTE", "Propuesta pendiente de revisión"),
        ("ASIGNADO", "Tutor asignado oficialmente"),
    ]

    expediente = models.OneToOneField(
        Expediente,
        on_delete=models.PROTECT,
        related_name="asignacion_tutor",
    )

    tutor_propuesto = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="propuestas_tutor_recibidas",
    )

    justificacion_propuesta = models.TextField(
        blank=True,
        verbose_name="Justificación del estudiante",
    )

    tutor_asignado = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="tutorias_asignadas",
    )

    estado = models.CharField(
        max_length=20,
        choices=ESTADOS,
        default="SIN_PROPUESTA",
    )

    fecha_propuesta = models.DateTimeField(
        null=True,
        blank=True,
    )

    fecha_asignacion = models.DateTimeField(
        null=True,
        blank=True,
    )

    asignado_por = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="asignaciones_tutor_realizadas",
    )

    justificacion = models.TextField(
        blank=True,
        verbose_name="Observaciones de Titulación",
    )

    def clean(self):
        super().clean()

        if self.expediente_id:

            if self.expediente.modalidad != "PIG":
                raise ValidationError(
                    "Solo los expedientes PIG pueden tener tutor."
                )

            if (self.expediente.etapa or 0) < 4 or self.expediente.estado == "NO_IDONEO":
                raise ValidationError(
                    "El expediente debe estar IDÓNEO "
                    "o en una etapa posterior."
                )

        if self.tutor_propuesto_id:

            if not self.tutor_propuesto.groups.filter(
                name="TUTOR"
            ).exists():
                raise ValidationError(
                    "El tutor propuesto debe pertenecer "
                    "al grupo TUTOR."
                )

        if self.tutor_asignado_id:

            if not self.tutor_asignado.groups.filter(
                name="TUTOR"
            ).exists():
                raise ValidationError(
                    "El tutor asignado debe pertenecer "
                    "al grupo TUTOR."
                )

        if self.estado == "PENDIENTE":

            if not self.tutor_propuesto_id:
                raise ValidationError(
                    "Una propuesta pendiente necesita "
                    "un tutor propuesto."
                )

            if self.tutor_asignado_id:
                raise ValidationError(
                    "Una propuesta pendiente no puede "
                    "tener un tutor oficial."
                )

        if self.estado == "SIN_PROPUESTA":

            if self.tutor_propuesto_id:
                raise ValidationError(
                    "El estado SIN_PROPUESTA no puede "
                    "tener tutor propuesto."
                )

            if self.tutor_asignado_id:
                raise ValidationError(
                    "Una asignación oficial debe "
                    "tener estado ASIGNADO."
                )

        if self.estado == "ASIGNADO":

            if not self.tutor_asignado_id:
                raise ValidationError(
                    "Debes seleccionar un tutor oficial."
                )

            if not self.asignado_por_id:
                raise ValidationError(
                    "Debes registrar quién asignó al tutor."
                )

            if not self.fecha_asignacion:
                raise ValidationError(
                    "Debes registrar la fecha de asignación."
                )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Tutor PIG - Expediente #{self.expediente_id}"


# ==========================================
# PERFIL ACADÉMICO DEL DOCENTE
# ==========================================

class PerfilDocente(models.Model):

    usuario = models.OneToOneField(
        User,
        on_delete=models.PROTECT,
        related_name="perfil_docente",
    )

    carrera = models.CharField(
        max_length=150,
        blank=True,
        verbose_name="Carrera",
    )

    especialidad = models.CharField(
        max_length=150,
        blank=True,
        verbose_name="Especialidad",
    )

    titulo_academico = models.CharField(
        max_length=150,
        blank=True,
        verbose_name="Título académico",
    )

    disponible = models.BooleanField(
        default=True,
        verbose_name="Disponible para nuevas tutorías",
    )

    # Su primera contraseña es su usuario: debe cambiarla al ingresar.
    debe_cambiar_clave = models.BooleanField(default=False)

    fecha_registro = models.DateTimeField(
        auto_now_add=True,
    )

    def __str__(self):

        nombre = self.usuario.get_full_name().strip()

        return nombre or self.usuario.username

    class Meta:

        verbose_name = "Perfil docente"
        verbose_name_plural = "Perfiles docentes"
        ordering = [
            "usuario__last_name",
            "usuario__first_name",
        ]
