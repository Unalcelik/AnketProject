from django.contrib.auth import authenticate, get_user_model
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class CustomUserModelTests(TestCase):
    def test_create_user_normalizes_email_and_username(self):
        user = User.objects.create_user(
            email="Test@Example.COM",
            username="Ali_Veli",
            password="GucluParola123!",
        )
        self.assertEqual(user.email, "test@example.com")
        self.assertEqual(user.username, "ali_veli")
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertEqual(str(user), "ali_veli")

    def test_create_superuser_and_authenticate_by_email(self):
        admin_user = User.objects.create_superuser(
            email="Admin@Example.com",
            username="yonetici",
            password="GucluParola123!",
        )
        self.assertTrue(admin_user.is_staff)
        self.assertTrue(admin_user.is_superuser)

        authenticated = authenticate(
            email="admin@example.com",
            password="GucluParola123!",
        )
        self.assertEqual(authenticated, admin_user)

    def test_email_and_username_must_be_unique(self):
        User.objects.create_user(
            email="ornek@example.com",
            username="ornek_kullanici",
            password="GucluParola123!",
        )
        with self.assertRaises(IntegrityError):
            User.objects.create_user(
                email="ornek@example.com",
                username="farkli_kullanici",
                password="GucluParola123!",
            )

    def test_superuser_can_login_to_admin_with_email(self):
        User.objects.create_superuser(
            email="admin@example.com",
            username="admin_hesap",
            password="GucluParola123!",
        )
        response = self.client.post(
            "/admin/login/",
            {
                "username": "admin@example.com",
                "password": "GucluParola123!",
                "next": "/admin/",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/admin/")


class RegisterViewTests(TestCase):
    def setUp(self):
        self.url = reverse("accounts:register")

    def test_register_success_auto_logins_and_hides_email_in_navbar(self):
        response = self.client.post(
            self.url,
            {
                "email": "Yeni.Uye@Example.COM",
                "username": "Yeni_Uye01",
                "password": "GucluParola123!",
                "password_confirm": "GucluParola123!",
            },
            follow=True,
        )
        self.assertRedirects(response, reverse("polls:home"))
        user = User.objects.get(email="yeni.uye@example.com")
        self.assertEqual(user.username, "yeni_uye01")
        self.assertTrue(response.context["user"].is_authenticated)
        self.assertContains(response, "yeni_uye01")
        self.assertNotContains(response, "yeni.uye@example.com")

    def test_register_rejects_duplicate_email_case_insensitive(self):
        User.objects.create_user(
            email="ayse@example.com",
            username="ayse_1",
            password="GucluParola123!",
        )
        response = self.client.post(
            self.url,
            {
                "email": "AYSE@EXAMPLE.COM",
                "username": "ayse_2",
                "password": "GucluParola123!",
                "password_confirm": "GucluParola123!",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Bu e-posta adresi zaten kayıtlı.")
        self.assertEqual(User.objects.count(), 1)

    def test_register_rejects_duplicate_username_case_insensitive(self):
        User.objects.create_user(
            email="mehmet@example.com",
            username="mehmet_01",
            password="GucluParola123!",
        )
        response = self.client.post(
            self.url,
            {
                "email": "mehmet2@example.com",
                "username": "MEHMET_01",
                "password": "GucluParola123!",
                "password_confirm": "GucluParola123!",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Bu kullanıcı adı zaten kullanılıyor.")
        self.assertEqual(User.objects.count(), 1)

    def test_register_rejects_forbidden_usernames(self):
        for forbidden in ("admin", "ROOT", "support", "anketproject", "staff", "system"):
            response = self.client.post(
                self.url,
                {
                    "email": f"{forbidden.lower()}@example.com",
                    "username": forbidden,
                    "password": "GucluParola123!",
                    "password_confirm": "GucluParola123!",
                },
            )
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, "Bu kullanıcı adı kullanılamaz.")
        self.assertEqual(User.objects.count(), 0)

    def test_register_rejects_invalid_username_characters_and_length(self):
        for bad_username in ("ab", "a" * 21, "ali-veli", "çağrı", "ali veli"):
            response = self.client.post(
                self.url,
                {
                    "email": "gecersiz@example.com",
                    "username": bad_username,
                    "password": "GucluParola123!",
                    "password_confirm": "GucluParola123!",
                },
            )
            self.assertEqual(response.status_code, 200)
            self.assertFalse(response.context["form"].is_valid())
        self.assertEqual(User.objects.count(), 0)

    def test_register_rejects_password_mismatch_and_weak_password(self):
        mismatch_response = self.client.post(
            self.url,
            {
                "email": "uye1@example.com",
                "username": "uye_bir",
                "password": "GucluParola123!",
                "password_confirm": "FarkliParola123!",
            },
        )
        self.assertEqual(mismatch_response.status_code, 200)
        self.assertContains(mismatch_response, "Parolalar birbiriyle eşleşmiyor.")

        weak_response = self.client.post(
            self.url,
            {
                "email": "uye2@example.com",
                "username": "uye_iki",
                "password": "123",
                "password_confirm": "123",
            },
        )
        self.assertEqual(weak_response.status_code, 200)
        self.assertFalse(weak_response.context["form"].is_valid())
        self.assertEqual(User.objects.count(), 0)

    def test_authenticated_user_is_redirected_from_register(self):
        user = User.objects.create_user(
            email="girisli@example.com",
            username="girisli_uye",
            password="GucluParola123!",
        )
        self.client.force_login(user)
        response = self.client.get(self.url)
        self.assertRedirects(response, reverse("polls:home"))


class LoginAndLogoutViewTests(TestCase):
    def setUp(self):
        self.login_url = reverse("accounts:login")
        self.logout_url = reverse("accounts:logout")
        self.user = User.objects.create_user(
            email="deniz@example.com",
            username="deniz_42",
            password="GucluParola123!",
        )

    def test_login_success_normalizes_email_and_supports_next(self):
        response = self.client.post(
            f"{self.login_url}?next=/",
            {
                "email": "DENIZ@EXAMPLE.COM",
                "password": "GucluParola123!",
                "next": "/",
            },
            follow=True,
        )
        self.assertRedirects(response, reverse("polls:home"))
        self.assertTrue(response.context["user"].is_authenticated)
        self.assertContains(response, "deniz_42")
        self.assertNotContains(response, "deniz@example.com")

    def test_login_ignores_external_next_url(self):
        response = self.client.post(
            self.login_url,
            {
                "email": "deniz@example.com",
                "password": "GucluParola123!",
                "next": "https://evil.example/steal",
            },
        )
        self.assertRedirects(response, reverse("polls:home"))

    def test_login_rejects_wrong_password(self):
        response = self.client.post(
            self.login_url,
            {
                "email": "deniz@example.com",
                "password": "YanlisParola999!",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "E-posta adresi veya parola hatalı.")
        self.assertFalse(response.context["user"].is_authenticated)

    def test_authenticated_user_is_redirected_from_login(self):
        self.client.force_login(self.user)
        response = self.client.get(self.login_url)
        self.assertRedirects(response, reverse("polls:home"))

    def test_logout_requires_post_and_logs_out_user(self):
        self.client.force_login(self.user)

        get_response = self.client.get(self.logout_url)
        self.assertEqual(get_response.status_code, 405)

        post_response = self.client.post(self.logout_url, follow=True)
        self.assertRedirects(post_response, reverse("polls:home"))
        self.assertFalse(post_response.context["user"].is_authenticated)
