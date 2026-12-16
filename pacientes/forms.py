from django import forms
from .models import Paciente
from consultas.models import LesaoAtendimento


class PacienteForm(forms.ModelForm):

    class Meta:
        model = Paciente
        fields = [
            'nome',
            'endereco',
            'telefone',
            'data_nascimento',
            'origem',
            'email',
            'hipertensao',
            'diabetes',
            'lesoes',
        ]

        widgets = {
            'lesoes': forms.CheckboxSelectMultiple(),
            'hipertensao': forms.CheckboxInput(),
            'diabetes': forms.CheckboxInput(),
            'data_nascimento': forms.DateInput(
                attrs={'type': 'date'}
            )
        }