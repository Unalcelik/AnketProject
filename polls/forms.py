from django import forms
from django.core.exceptions import ValidationError
from django.db import transaction

from .models import Option, Poll

MIN_OPTIONS = 2
MAX_OPTIONS = 5
MAX_OPTION_LENGTH = 80


class PollCreateForm(forms.Form):
    question = forms.CharField(
        label="Sorun nedir?",
        max_length=200,
        widget=forms.TextInput(
            attrs={
                "placeholder": "Örn: Bugün döner mi yesem, haşlama mı?",
                "minlength": "5",
                "maxlength": "200",
                "required": "required",
            }
        ),
        error_messages={
            "required": "Soru alanı zorunludur.",
            "max_length": "Soru en fazla 200 karakter olabilir.",
        },
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.cleaned_options: list[str] = []
        if self.is_bound:
            if hasattr(self.data, "getlist"):
                raw_options = self.data.getlist("options")
            else:
                raw = self.data.get("options", [])
                raw_options = raw if isinstance(raw, list) else [raw]
            self.option_values = [str(item) for item in raw_options]
        else:
            self.option_values = ["", ""]

        while len(self.option_values) < MIN_OPTIONS:
            self.option_values.append("")

    def clean_question(self) -> str:
        question = self.cleaned_data["question"].strip()
        if len(question) < 5:
            raise ValidationError("Soru en az 5 karakter olmalıdır.")
        if len(question) > 200:
            raise ValidationError("Soru en fazla 200 karakter olabilir.")
        return question

    def clean(self):
        cleaned_data = super().clean()

        non_empty = [opt.strip() for opt in self.option_values if opt.strip()]
        if len(non_empty) < MIN_OPTIONS:
            self.add_error(None, "En az 2 seçenek girmelisiniz.")
            return cleaned_data

        if len(non_empty) > MAX_OPTIONS:
            self.add_error(None, "En fazla 5 seçenek girebilirsiniz.")
            return cleaned_data

        seen: set[str] = set()
        for option_text in non_empty:
            if len(option_text) > MAX_OPTION_LENGTH:
                self.add_error(None, "Her seçenek en fazla 80 karakter olabilir.")
                return cleaned_data
            key = option_text.casefold()
            if key in seen:
                self.add_error(None, "Aynı ankette tekrar eden seçenekler olamaz.")
                return cleaned_data
            seen.add(key)

        self.cleaned_options = non_empty
        return cleaned_data

    def save(self, author) -> Poll:
        with transaction.atomic():
            poll = Poll.objects.create(
                author=author,
                question=self.cleaned_data["question"],
            )
            Option.objects.bulk_create(
                [
                    Option(poll=poll, text=text, position=index)
                    for index, text in enumerate(self.cleaned_options)
                ]
            )
        return poll
