from django import forms
from django.utils.html import strip_tags
from .models import Consulta, AgendaConsulta, Prescricao, LesaoAtendimento


class ConsultaForm(forms.ModelForm):
    lesoes = forms.ModelMultipleChoiceField(
        queryset=LesaoAtendimento.objects.filter(ativo=True).order_by("nome"),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label="Lesões atendidas",
    )

    class Meta:
        model = Consulta

        fields = [
            "lesoes",
            "diagnostico_clinico",
            "anamnese",
            "conduta",
            "diabetes",
            "hipertensao",
            "doenca_cronica",
        ]

        widgets = {
            "diagnostico_clinico": forms.Textarea(
                attrs={
                    "rows": 2,
                    "class": "campo-diagnostico",
                    "placeholder": "Digite o diagnóstico clínico..."
                }
            ),
            "anamnese": forms.Textarea(
                attrs={
                    "rows": 14,
                    "class": "campo-anamnese",
                    "placeholder": "Digite a anamnese..."
                }
            ),
            "conduta": forms.Textarea(
                attrs={
                    "rows": 4,
                    "class": "campo-conduta",
                    "placeholder": "Digite a conduta..."
                }
            ),
        }


class PrescricaoForm(forms.ModelForm):

    def clean_texto(self):
        texto = self.cleaned_data.get("texto", "")
        if not strip_tags(texto).replace("&nbsp;", " ").strip():
            raise forms.ValidationError("Digite o texto da prescrição antes de salvar.")
        return texto

    class Meta:
        model = Prescricao

        fields = ["texto"]

        widgets = {
            "texto": forms.Textarea(
                attrs={
                    "rows": 20,
                    "class": "form-control"
                }
            )
        }
