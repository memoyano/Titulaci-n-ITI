
from django import forms
from django.contrib.auth.models import User

from titulacion.models import (
    Convocatoria,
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


# ==========================================
# ETAPA 1: RESULTADO DEL PLAN (COORDINADOR)
# ==========================================

class ResultadoPlanForm(forms.Form):

    tema = forms.CharField(
        max_length=300,
        label="Tema del trabajo de titulación",
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Tema aprobado o propuesto en el plan",
        }),
    )

    resultado = forms.ChoiceField(
        label="Resultado del plan",
        choices=[
            ("PLAN_APROBADO", "Aprobado"),
            ("PLAN_NEGADO", "Negado"),
        ],
        widget=forms.RadioSelect(attrs={
            "class": "form-check-input",
        }),
    )

    observacion = forms.CharField(
        required=False,
        label="Observación (opcional)",
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 3,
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

    justificacion = forms.CharField(
        required=False,
        label="Observaciones de Titulación (opcional)",
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 4,
            "placeholder": "Observaciones opcionales...",
        }),
    )

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields["tutor_asignado"].queryset = (
            docentes_tutores()
        )

        self.fields["tutor_asignado"].label_from_instance = (
            lambda usuario: (
                usuario.get_full_name().strip()
                or usuario.username
            )
        )
