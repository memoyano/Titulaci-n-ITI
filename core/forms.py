
from django import forms
from django.contrib.auth.models import User
from django.utils import timezone

from titulacion.services import sumar_meses

from titulacion.models import (
    CARRERAS,
    Convocatoria,
    Estudiante,
    Expediente,
    VerificacionAptitud,
)


# ==========================================
# CONVOCATORIAS
# ==========================================

class ConvocatoriaForm(forms.ModelForm):

    class Meta:
        model = Convocatoria
        fields = ["nombre", "fecha_inicio", "fecha_fin"]

        widgets = {
            "nombre": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Ej. Convocatoria 2026",
            }),
            "fecha_inicio": forms.DateInput(
                attrs={
                    "class": "form-control",
                    "type": "date",
                },
                format="%Y-%m-%d",
            ),
            "fecha_fin": forms.DateInput(
                attrs={
                    "class": "form-control",
                    "type": "date",
                },
                format="%Y-%m-%d",
            ),
        }

    def clean(self):
        datos = super().clean()

        inicio = datos.get("fecha_inicio")
        fin = datos.get("fecha_fin")

        if inicio and fin and fin < inicio:
            self.add_error(
                "fecha_fin",
                "La fecha de finalización no puede ser "
                "anterior a la fecha de inicio."
            )

        return datos


# ==========================================
# INSCRIPCIONES
# ==========================================

class InscripcionForm(forms.ModelForm):

    class Meta:
        model = Expediente

        fields = [
            "convocatoria",
            "modalidad",
        ]

        labels = {
            "convocatoria": "Convocatoria",
            "modalidad": "Modalidad de titulación",
        }

        widgets = {
            "convocatoria": forms.Select(
                attrs={"class": "form-select"}
            ),
            "modalidad": forms.Select(
                attrs={"class": "form-select"}
            ),
        }

    def __init__(self, *args, **kwargs):

        disponibles = kwargs.pop(
            "convocatorias_disponibles",
            Convocatoria.objects.none(),
        )

        super().__init__(*args, **kwargs)

        self.fields["convocatoria"].queryset = disponibles

        self.fields["modalidad"].choices = [
            ("", "Seleccione una modalidad"),
            ("PIG", "PIG - Proyecto Integrador de Grado"),
            ("COMPLEXIVO", "Examen Complexivo"),
        ]

    # Solo PIG: el plan ya fue aprobado en Emprendimiento 1.
    tema = forms.CharField(
        required=False,
        max_length=300,
        label="Tema de tu plan aprobado",
        help_text=(
            "Escribe el tema tal como quedó aprobado en la asignatura "
            "Emprendimiento 1."
        ),
        widget=forms.TextInput(attrs={
            "class": "form-control",
        }),
    )

    def clean(self):

        datos = super().clean()
        tema = (datos.get("tema") or "").strip()

        if datos.get("modalidad") == "PIG" and not tema:
            self.add_error(
                "tema",
                "Escribe el tema de tu plan aprobado en Emprendimiento 1.",
            )

        # En el Complexivo el tema lo asigna el instituto.
        datos["tema"] = tema if datos.get("modalidad") == "PIG" else ""

        return datos


# ==========================================
# ETAPA 3: TEMA DE TITULACIÓN (COORDINADOR)
# ==========================================

class ActaFirmadaForm(forms.Form):

    archivo = forms.FileField(
        label="PDF del acta firmada",
        widget=forms.ClearableFileInput(attrs={
            "accept": ".pdf,application/pdf",
            "class": "form-control",
        }),
    )


class TemaForm(forms.Form):

    tema = forms.CharField(
        max_length=300,
        label="Tema del trabajo de titulación",
        widget=forms.TextInput(attrs={
            "class": "form-control",
        }),
    )


# ==========================================
# ETAPA 2: VERIFICACIÓN DE APTITUD (TITULACIÓN)
# ==========================================

def _check(etiqueta):

    return forms.BooleanField(
        required=False,
        label=etiqueta,
        widget=forms.CheckboxInput(attrs={
            "class": "form-check-input",
        }),
    )


def _horas(etiqueta):

    return forms.IntegerField(
        required=False,
        min_value=0,
        label=etiqueta,
        widget=forms.NumberInput(attrs={
            "class": "form-control",
            "placeholder": "Opcional",
        }),
    )


class AptitudForm(forms.Form):

    # Mismo orden y nombres que VerificacionAptitud.REQUISITOS.
    _requisitos = dict(VerificacionAptitud.REQUISITOS)

    malla_cumplida = _check(_requisitos["malla_cumplida"])

    practicas_cumplidas = _check(_requisitos["practicas_cumplidas"])
    horas_practicas = _horas("Horas de prácticas cumplidas")

    vinculacion_cumplida = _check(
        _requisitos["vinculacion_cumplida"] + " (96 h en la carrera)"
    )
    horas_vinculacion = _horas("Horas de vinculación cumplidas")

    idioma_a2 = _check(_requisitos["idioma_a2"])

    sin_deudas = _check(_requisitos["sin_deudas"])

    observaciones = forms.CharField(
        required=False,
        label="Observaciones",
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 4,
            "placeholder": "Ej. le falta el último test de idioma",
        }),
    )

    def clean(self):

        datos = super().clean()

        falta_alguno = not all(
            datos.get(campo)
            for campo, _ in VerificacionAptitud.REQUISITOS
        )

        if falta_alguno and not datos.get("observaciones", "").strip():
            self.add_error(
                "observaciones",
                "Indica qué requisito no cumple el estudiante."
            )

        return datos


# ==========================================
# DOCENTES DISPONIBLES PARA TUTORÍAS
# ==========================================

def docentes_tutores():

    return (
        User.objects.filter(
            is_active=True,
            groups__name="TUTOR",
            perfil_docente__disponible=True,
        )
        .distinct()
        .order_by(
            "first_name",
            "last_name",
            "username",
        )
    )


# ==========================================
# PROPUESTA DE TUTOR DEL ESTUDIANTE
# ==========================================

class PropuestaTutorForm(forms.Form):

    tutor_propuesto = forms.ModelChoiceField(
        queryset=User.objects.none(),
        required=False,
        label="Tutor que deseas proponer",
        empty_label="No proponer tutor; decide Titulación",
        widget=forms.Select(attrs={
            "class": "form-select",
        }),
    )

    justificacion_propuesta = forms.CharField(
        required=False,
        label="¿Por qué propones a este tutor?",
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 4,
            "placeholder": (
                "Explica por qué consideras que este "
                "docente es adecuado para tu proyecto."
            ),
        }),
    )

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields["tutor_propuesto"].queryset = (
            docentes_tutores()
        )

        self.fields["tutor_propuesto"].label_from_instance = (
            lambda usuario: (
                usuario.get_full_name().strip()
                or usuario.username
            )
        )

    def clean(self):

        datos = super().clean()

        tutor = datos.get("tutor_propuesto")

        justificacion = (
            datos.get("justificacion_propuesta") or ""
        ).strip()

        if tutor and not justificacion:

            self.add_error(
                "justificacion_propuesta",
                "Debes explicar por qué propones "
                "a este docente."
            )

        if not tutor:
            justificacion = ""

        datos["justificacion_propuesta"] = justificacion

        return datos


# ==========================================
# ASIGNACIÓN OFICIAL DE TUTOR
# ==========================================

class AsignacionOficialTutorForm(forms.Form):

    tutor_asignado = forms.ModelChoiceField(
        queryset=User.objects.none(),
        required=True,
        label="Tutor oficialmente asignado",
        empty_label="Seleccione un tutor",
        widget=forms.Select(attrs={
            "class": "form-select",
        }),
    )

    # Calendario para evitar que se digite la fecha.
    fecha_limite = forms.DateField(
        label="Fecha límite de entrega",
        widget=forms.DateInput(
            attrs={"class": "form-control", "type": "date"},
            format="%Y-%m-%d",
        ),
    )

    justificacion = forms.CharField(
        required=False,
        label="Observaciones de Titulación (opcional)",
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 4,
            "placeholder": "Observaciones opcionales...",
        }),
    )

    MESES_DESARROLLO = 6

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields["fecha_limite"].initial = sumar_meses(
            timezone.localdate(), self.MESES_DESARROLLO
        )

        self.fields["tutor_asignado"].queryset = (
            docentes_tutores()
        )

        self.fields["tutor_asignado"].label_from_instance = (
            lambda usuario: (
                usuario.get_full_name().strip()
                or usuario.username
            )
        )


# ==========================================
# ETAPAS 5 A 8
# Listas desplegables y calendarios para que
# el usuario digite lo menos posible.
# ==========================================

def campo_nota(label):

    return forms.DecimalField(
        label=label,
        min_value=0,
        max_value=10,
        max_digits=4,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            "class": "form-control",
            "step": "0.01",
            "min": "0",
            "max": "10",
        }),
    )


def campo_fecha(label, required=True):

    return forms.DateField(
        label=label,
        required=required,
        widget=forms.DateInput(
            attrs={"class": "form-control", "type": "date"},
            format="%Y-%m-%d",
        ),
    )


def campo_docente(label, required=True):

    campo = forms.ModelChoiceField(
        queryset=User.objects.none(),
        label=label,
        required=required,
        empty_label="Seleccione un docente",
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    campo.label_from_instance = (
        lambda usuario: usuario.get_full_name().strip() or usuario.username
    )

    return campo


def campo_observacion(label, required=False):

    return forms.CharField(
        label=label,
        required=required,
        widget=forms.Textarea(attrs={"class": "form-control", "rows": 3}),
    )


class FormularioConDocentes(forms.Form):

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        for campo in self.fields.values():
            if isinstance(campo, forms.ModelChoiceField):
                campo.queryset = docentes_tutores()


class NotaForm(forms.Form):

    nota = campo_nota("Nota")

    def __init__(self, *args, etiqueta="Nota", **kwargs):

        super().__init__(*args, **kwargs)

        self.fields["nota"].label = etiqueta


class AsesorForm(FormularioConDocentes):

    asesor = campo_docente("Asesor del componente práctico")
    fecha_limite = campo_fecha("Fecha del componente práctico")


class ProrrogaForm(forms.Form):

    fecha_limite = campo_fecha("Nueva fecha límite de entrega")
    observacion = campo_observacion("Observación (opcional)")


class ReprobarPlazoForm(forms.Form):

    observacion = campo_observacion("Observación", required=True)


class LectoresForm(FormularioConDocentes):

    especialista = campo_docente("Lector especialista")
    metodologico = campo_docente("Lector metodológico")


class TribunalForm(FormularioConDocentes):

    presidente = campo_docente("Presidente del tribunal")
    vocal_1 = campo_docente("Vocal 1")
    vocal_2 = campo_docente("Vocal 2 (opcional)", required=False)
    fecha_defensa = campo_fecha("Fecha de defensa")

    def clean(self):

        datos = super().clean()

        miembros = [
            datos.get(campo)
            for campo in ("presidente", "vocal_1", "vocal_2")
            if datos.get(campo)
        ]

        if len(miembros) != len(set(miembros)):
            raise forms.ValidationError(
                "Un docente no puede ocupar dos puestos del tribunal."
            )

        datos["miembros"] = miembros

        return datos


class ActaGradoForm(forms.Form):

    nota_malla = campo_nota("Promedio de la malla curricular")
    nota_defensa = campo_nota("Nota de la defensa")

    def __init__(self, *args, modalidad="PIG", **kwargs):

        super().__init__(*args, **kwargs)

        if modalidad == "COMPLEXIVO":
            self.fields["nota_defensa"].label = (
                "Nota del componente práctico"
            )


# ==========================================
# ETAPA 1: REGISTRO DEL ESTUDIANTE
# ==========================================

class RegistroEstudianteForm(forms.Form):

    tipo_identificacion = forms.ChoiceField(
        label="Tipo de identificación",
        choices=Estudiante.TIPOS_IDENTIFICACION,
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    cedula = forms.CharField(
        label="Número de identificación",
        max_length=20,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "autocomplete": "off",
        }),
    )

    nombres = forms.CharField(
        label="Nombres",
        max_length=100,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )

    apellidos = forms.CharField(
        label="Apellidos",
        max_length=100,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )

    correo = forms.EmailField(
        label="Correo personal",
        widget=forms.EmailInput(attrs={"class": "form-control"}),
    )

    correo_institucional = forms.EmailField(
        label="Correo institucional",
        required=False,
        widget=forms.EmailInput(attrs={"class": "form-control"}),
    )

    celular = forms.RegexField(
        label="Celular",
        regex=r"^\+?\d{9,14}$",
        error_messages={"invalid": "Ingresa solo números (por ejemplo, 0991234567)."},
        widget=forms.TextInput(attrs={"class": "form-control", "inputmode": "tel"}),
    )

    carrera = forms.ChoiceField(
        label="Carrera",
        choices=[("", "Seleccione su carrera")] + CARRERAS,
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    nivel = forms.TypedChoiceField(
        label="Nivel en el que estás matriculado",
        coerce=int,
        choices=Estudiante.NIVELES,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
