
from django import forms
from django.contrib.auth.models import User

from titulacion.models import CARRERAS


class DocenteForm(forms.Form):

    username = forms.CharField(
        max_length=150,
        label="Nombre de usuario",
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Ej. docente_apellido",
            "autocomplete": "off",
        }),
    )

    first_name = forms.CharField(
        max_length=150,
        label="Nombres",
        widget=forms.TextInput(attrs={
            "class": "form-control",
        }),
    )

    last_name = forms.CharField(
        max_length=150,
        label="Apellidos",
        widget=forms.TextInput(attrs={
            "class": "form-control",
        }),
    )

    email = forms.EmailField(
        label="Correo institucional",
        widget=forms.EmailInput(attrs={
            "class": "form-control",
        }),
    )

    # Misma lista de carreras que el registro del estudiante.
    carrera = forms.ChoiceField(
        required=False,
        label="Carrera",
        choices=[("", "Sin carrera asignada")] + CARRERAS,
        widget=forms.Select(attrs={
            "class": "form-select",
        }),
    )

    especialidad = forms.CharField(
        max_length=150,
        required=False,
        label="Especialidad",
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Ej. Bases de datos",
        }),
    )

    titulo_academico = forms.CharField(
        max_length=150,
        required=False,
        label="Título académico",
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Ej. Magíster en Ingeniería de Software",
        }),
    )

    disponible = forms.BooleanField(
        required=False,
        initial=True,
        label="Disponible para nuevas tutorías",
        widget=forms.CheckboxInput(attrs={
            "class": "form-check-input",
        }),
    )

    def __init__(self, *args, usuario_actual=None, **kwargs):

        super().__init__(*args, **kwargs)

        self.usuario_actual = usuario_actual

        # Un docente registrado antes de la lista puede tener otra
        # carrera: se conserva como opción para no perderla al editar.
        perfil = getattr(usuario_actual, "perfil_docente", None)
        carrera_actual = perfil.carrera if perfil else None
        opciones = self.fields["carrera"].choices

        if carrera_actual and carrera_actual not in dict(opciones):
            self.fields["carrera"].choices = opciones + [
                (carrera_actual, carrera_actual)
            ]

        if usuario_actual is not None:

            # Django utilizará este valor original
            # aunque el campo esté deshabilitado.
            self.fields["username"].initial = (
                usuario_actual.username
            )

            # El usuario no puede modificar
            # su identificador desde el formulario.
            self.fields["username"].disabled = True

    def clean_username(self):

        username = self.cleaned_data["username"].strip()

        if self.usuario_actual is not None:
            return self.usuario_actual.username

        if User.objects.filter(
            username__iexact=username
        ).exists():

            raise forms.ValidationError(
                "Ya existe un usuario con este nombre."
            )

        return username

    def clean_email(self):

        email = self.cleaned_data["email"].strip().lower()

        usuarios = User.objects.filter(
            email__iexact=email
        )

        if self.usuario_actual is not None:

            usuarios = usuarios.exclude(
                pk=self.usuario_actual.pk
            )

        if usuarios.exists():

            raise forms.ValidationError(
                "Este correo ya está registrado."
            )

        return email
