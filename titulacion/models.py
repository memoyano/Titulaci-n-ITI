
from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.utils import timezone


# ==========================================
# ESTUDIANTES
# ==========================================

class Estudiante(models.Model):

    usuario = models.OneToOneField(
        User,
        on_delete=models.PROTECT,
        related_name="perfil_estudiante",
    )

    cedula = models.CharField(
        max_length=10,
        unique=True,
    )

    nombres = models.CharField(max_length=100)
    apellidos = models.CharField(max_length=100)
    carrera = models.CharField(max_length=150)

    # Nivel en el que está matriculado. La titulación
    # empieza en tercer nivel (Emprendimiento Tecnológico 1).
    nivel = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(10)],
    )

    correo = models.EmailField()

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

    # Estados del proceso según el diagrama de flujo
    # (columnas = etapas, decisiones = bifurcaciones).
    ESTADOS = [
        # Etapa 1: registro en la convocatoria
        ("REGISTRADO", "Registrado en la convocatoria"),
        ("PLAN_APROBADO", "Plan aprobado"),
        ("PLAN_NEGADO", "Plan negado"),

        # Etapa 2: aptitud
        ("APTO", "Apto"),
        ("NO_APTO", "No apto"),

        # Etapa 3A: desarrollo del proyecto integrador
        ("EN_DESARROLLO", "En desarrollo con tutor"),
        ("APROBADO_TUTOR", "Aprobado por el tutor"),
        ("EN_LECTURA", "En revisión de lectores"),
        ("APROBADO_LECTORES", "Aprobado por los lectores"),
        ("CAMBIO_OPCION", "Debe cambiar de opción de titulación"),

        # Etapa 3B: examen complexivo
        ("SEGUNDA_OPORTUNIDAD", "Segunda oportunidad del teórico"),
        ("TEORICO_APROBADO", "Componente teórico aprobado"),

        # Etapa 4: defensa y cierre
        ("DEFENSA_PROGRAMADA", "Defensa programada"),
        ("GRADUADO", "Graduado"),

        # Fin por nota menor a 7 en la etapa de desarrollo
        ("REPROBADO", "Reprobado"),
    ]

    # Cambios de estado permitidos desde cada estado.
    # Cualquier cambio que no esté aquí es rechazado.
    TRANSICIONES = {
        "REGISTRADO": ["PLAN_APROBADO", "PLAN_NEGADO"],
        "PLAN_APROBADO": ["APTO", "NO_APTO"],
        "APTO": [
            "EN_DESARROLLO",
            "TEORICO_APROBADO",
            "SEGUNDA_OPORTUNIDAD",
        ],
        "EN_DESARROLLO": [
            "APROBADO_TUTOR",
            "REPROBADO",
            "CAMBIO_OPCION",
        ],
        "APROBADO_TUTOR": ["EN_LECTURA"],
        "EN_LECTURA": ["APROBADO_LECTORES", "REPROBADO"],
        "APROBADO_LECTORES": ["DEFENSA_PROGRAMADA"],
        "SEGUNDA_OPORTUNIDAD": ["TEORICO_APROBADO", "REPROBADO"],
        "TEORICO_APROBADO": ["DEFENSA_PROGRAMADA"],
        "DEFENSA_PROGRAMADA": ["GRADUADO"],
        "PLAN_NEGADO": [],
        "NO_APTO": [],
        "CAMBIO_OPCION": [],
        "REPROBADO": [],
        "GRADUADO": [],
    }

    # Estados que solo existen en una de las dos opciones.
    SOLO_PIG = {
        "EN_DESARROLLO",
        "APROBADO_TUTOR",
        "EN_LECTURA",
        "APROBADO_LECTORES",
        "CAMBIO_OPCION",
    }

    SOLO_COMPLEXIVO = {
        "SEGUNDA_OPORTUNIDAD",
        "TEORICO_APROBADO",
    }

    # Estados en los que el proceso termina sin graduarse.
    FINALES_SIN_EXITO = {
        "PLAN_NEGADO",
        "NO_APTO",
        "CAMBIO_OPCION",
        "REPROBADO",
    }

    ETAPA_POR_ESTADO = {
        "REGISTRADO": 1,
        "PLAN_APROBADO": 1,
        "PLAN_NEGADO": 1,
        "APTO": 2,
        "NO_APTO": 2,
        "EN_DESARROLLO": 3,
        "APROBADO_TUTOR": 3,
        "EN_LECTURA": 3,
        "APROBADO_LECTORES": 3,
        "CAMBIO_OPCION": 3,
        "SEGUNDA_OPORTUNIDAD": 3,
        "TEORICO_APROBADO": 3,
        "REPROBADO": 3,
        "DEFENSA_PROGRAMADA": 4,
        "GRADUADO": 4,
    }

    NOMBRES_ETAPA = {
        1: "Registro en la convocatoria",
        2: "Aptitud",
        3: "Desarrollo",
        4: "Defensa y cierre",
    }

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
        default="REGISTRADO",
    )

    fecha_registro = models.DateTimeField(
        auto_now_add=True,
    )

    observaciones = models.TextField(blank=True)

    # Lo registra el Coordinador de carrera al aprobar el plan.
    tema = models.CharField(
        max_length=300,
        blank=True,
        verbose_name="Tema del trabajo de titulación",
    )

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

    @property
    def finalizado(self):
        return not self.TRANSICIONES.get(self.estado)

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
# VERIFICACIÓN DE APTITUD (ETAPA 2)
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
        verbose_name = "Verificación de aptitud"
        verbose_name_plural = "Verificaciones de aptitud"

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
        return f"Aptitud del expediente #{self.expediente_id}"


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

            if self.expediente.estado not in [
                "APTO",
                "EN_DESARROLLO",
                "APROBADO_TUTOR",
                "EN_LECTURA",
                "APROBADO_LECTORES",
                "CAMBIO_OPCION",
                "DEFENSA_PROGRAMADA",
                "GRADUADO",
                "REPROBADO",
            ]:
                raise ValidationError(
                    "El expediente debe estar APTO "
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
