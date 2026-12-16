from django import forms

from consultas.models import LesaoAtendimento
from .models import Paciente


class PacienteForm(forms.ModelForm):
    lesoes = forms.ModelMultipleChoiceField(
        queryset=LesaoAtendimento.objects.all().order_by("nome"),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label="Lesões identificadas no prontuário",
    )

    class Meta:
        model = Paciente
        fields = [
            "nome",
            "endereco",
            "telefone",
            "data_nascimento",
            "origem",
            "email",
            "hipertensao",
            "diabetes",
            "lesoes",
        ]
        widgets = {
            "hipertensao": forms.CheckboxInput(),
            "diabetes": forms.CheckboxInput(),
            "data_nascimento": forms.DateInput(attrs={"type": "date"}),
        }
