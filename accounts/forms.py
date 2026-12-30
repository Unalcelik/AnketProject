import re

from django import forms
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

User = get_user_model()

USERNAME_RE = re.compile(r"^[a-z0-9_]+$")
FORBIDDEN_USERNAMES = frozenset(
    {"admin", "root", "support", "anketproject", "staff", "system"}
)


class RegisterForm(forms.Form):
    email = forms.EmailField(
        label="E-posta adresi",
        widget=forms.EmailInput(
            attrs={
                "autocomplete": "email",
                "placeholder": "ornek@eposta.com",
            }
        ),
        error_messages={
            "required": "E-posta adresi zorunludur.",
            "invalid": "Geçerli bir e-posta adresi girin.",
        },
    )
    username = forms.CharField(
        label="Kullanıcı adı",
        min_length=3,
        max_length=20,
        widget=forms.TextInput(
            attrs={
                "autocomplete": "username",
                "placeholder": "kullanici_adi",
                "minlength": "3",
                "maxlength": "20",
                "pattern": "[a-zA-Z0-9_]{3,20}",
            }
        ),
        error_messages={
            "required": "Kullanıcı adı zorunludur.",
            "min_length": "Kullanıcı adı en az 3 karakter olmalıdır.",
            "max_length": "Kullanıcı adı en fazla 20 karakter olmalıdır.",
        },
    )
    password = forms.CharField(
        label="Parola",
        widget=forms.PasswordInput(
            attrs={
                "autocomplete": "new-password",
                "placeholder": "En az 8 karakter",
            }
        ),
        error_messages={
            "required": "Parola zorunludur.",
        },
    )
    password_confirm = forms.CharField(
        label="Parola (tekrar)",
        widget=forms.PasswordInput(
            attrs={
                "autocomplete": "new-password",
                "placeholder": "Parolanızı tekrar girin",
            }
        ),
        error_messages={
            "required": "Parola tekrarı zorunludur.",
        },
    )

    def clean_email(self) -> str:
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("Bu e-posta adresi zaten kayıtlı.")
        return email

    def clean_username(self) -> str:
        username = self.cleaned_data["username"].strip().lower()
        if not (3 <= len(username) <= 20):
            raise ValidationError("Kullanıcı adı 3 ile 20 karakter arasında olmalıdır.")
        if not USERNAME_RE.match(username):
            raise ValidationError(
                "Kullanıcı adı yalnızca a-z, 0-9 ve alt çizgi (_) karakterlerini içerebilir."
            )
        if username in FORBIDDEN_USERNAMES:
            raise ValidationError("Bu kullanıcı adı kullanılamaz.")
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError("Bu kullanıcı adı zaten kullanılıyor.")
        return username

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        password_confirm = cleaned_data.get("password_confirm")

        if password and password_confirm and password != password_confirm:
            self.add_error("password_confirm", "Parolalar birbiriyle eşleşmiyor.")

        if password:
            candidate = User(
                email=cleaned_data.get("email", ""),
                username=cleaned_data.get("username", ""),
            )
            try:
                validate_password(password, user=candidate)
            except ValidationError as exc:
                self.add_error("password", exc)

        return cleaned_data

    def save(self):
        return User.objects.create_user(
            email=self.cleaned_data["email"],
            username=self.cleaned_data["username"],
            password=self.cleaned_data["password"],
        )


class LoginForm(forms.Form):
    email = forms.EmailField(
        label="E-posta adresi",
        widget=forms.EmailInput(
            attrs={
                "autocomplete": "email",
                "placeholder": "ornek@eposta.com",
            }
        ),
        error_messages={
            "required": "E-posta adresi zorunludur.",
            "invalid": "Geçerli bir e-posta adresi girin.",
        },
    )
    password = forms.CharField(
        label="Parola",
        widget=forms.PasswordInput(
            attrs={
                "autocomplete": "current-password",
                "placeholder": "Parolanız",
            }
        ),
        error_messages={
            "required": "Parola zorunludur.",
        },
    )

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user_cache = None
        super().__init__(*args, **kwargs)

    def clean_email(self) -> str:
        return self.cleaned_data["email"].strip().lower()

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get("email")
        password = cleaned_data.get("password")

        if email and password:
            user = authenticate(self.request, email=email, password=password)
            if user is None:
                raise ValidationError("E-posta adresi veya parola hatalı.")
            if not user.is_active:
                raise ValidationError("Bu hesap devre dışı bırakılmış.")
            self.user_cache = user

        return cleaned_data

    def get_user(self):
        return self.user_cache
