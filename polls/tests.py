from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Option, Poll

User = get_user_model()


class PollTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="ayse.gizli@example.com",
            username="ayse_01",
            password="GucluParola123!",
        )
        self.other_user = User.objects.create_user(
            email="mehmet.gizli@example.com",
            username="mehmet_02",
            password="GucluParola123!",
        )

    def _create_poll(self, author, question="Bugün ne yesem?", options=("Döner", "Haşlama")):
        poll = Poll.objects.create(author=author, question=question)
        Option.objects.bulk_create(
            [Option(poll=poll, text=text, position=i) for i, text in enumerate(options)]
        )
        return poll

    def test_home_page_renders_empty_state(self):
        response = self.client.get(reverse("polls:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Henüz anket yok. İlk soruyu sen sor.")

    def test_guest_cannot_access_create_or_my_polls(self):
        create_url = reverse("polls:create")
        my_polls_url = reverse("polls:my_polls")

        res_create = self.client.get(create_url)
        self.assertRedirects(res_create, f"{reverse('accounts:login')}?next={create_url}")

        res_my_polls = self.client.get(my_polls_url)
        self.assertRedirects(res_my_polls, f"{reverse('accounts:login')}?next={my_polls_url}")

    def test_member_can_create_poll_and_blank_options_are_ignored(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("polls:create"),
            {
                "question": "  Bugün döner mi yesem, haşlama mı?  ",
                "options": ["  Döner  ", "", "   ", "Haşlama", "Pizza"],
            },
        )
        poll = Poll.objects.get()
        self.assertRedirects(response, reverse("polls:detail", kwargs={"poll_id": poll.pk}))
        self.assertEqual(poll.question, "Bugün döner mi yesem, haşlama mı?")
        self.assertEqual(poll.author, self.user)
        self.assertEqual(
            list(poll.options.values_list("text", "position")),
            [("Döner", 0), ("Haşlama", 1), ("Pizza", 2)],
        )

    def test_create_poll_rejects_one_option(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("polls:create"),
            {
                "question": "Tek seçenekli anket olur mu?",
                "options": ["Sadece bir", "   "],
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "En az 2 seçenek girmelisiniz.")
        self.assertEqual(Poll.objects.count(), 0)

    def test_create_poll_rejects_six_options(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("polls:create"),
            {
                "question": "Altı seçenekli anket olur mu?",
                "options": ["Bir", "İki", "Üç", "Dört", "Beş", "Altı"],
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "En fazla 5 seçenek girebilirsiniz.")
        self.assertEqual(Poll.objects.count(), 0)

    def test_create_poll_rejects_duplicate_options_case_insensitive(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("polls:create"),
            {
                "question": "Aynı seçenek iki kez girilirse?",
                "options": ["Döner", "DÖNER"],
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Aynı ankette tekrar eden seçenekler olamaz.")
        self.assertEqual(Poll.objects.count(), 0)

    def test_create_poll_rejects_short_question_and_long_option(self):
        self.client.force_login(self.user)

        short_res = self.client.post(
            reverse("polls:create"),
            {
                "question": "  Kısa ",
                "options": ["Evet", "Hayır"],
            },
        )
        self.assertEqual(short_res.status_code, 200)
        self.assertContains(short_res, "Soru en az 5 karakter olmalıdır.")

        long_res = self.client.post(
            reverse("polls:create"),
            {
                "question": "Uzun seçenek testi çalışıyor mu?",
                "options": ["A" * 81, "Kısa seçenek"],
            },
        )
        self.assertEqual(long_res.status_code, 200)
        self.assertContains(long_res, "Her seçenek en fazla 80 karakter olabilir.")
        self.assertEqual(Poll.objects.count(), 0)

    def test_home_feed_orders_newest_first_and_paginates_by_10(self):
        polls = [
            self._create_poll(self.user, question=f"Örnek anket sorusu {i}?")
            for i in range(1, 13)
        ]

        page1 = self.client.get(reverse("polls:home"))
        self.assertEqual(page1.status_code, 200)
        self.assertEqual(len(page1.context["page_obj"].object_list), 10)
        self.assertEqual(page1.context["page_obj"].object_list[0], polls[-1])

        page2 = self.client.get(f"{reverse('polls:home')}?sayfa=2")
        self.assertEqual(page2.status_code, 200)
        self.assertEqual(len(page2.context["page_obj"].object_list), 2)
        self.assertEqual(page2.context["page_obj"].object_list[-1], polls[0])

    def test_my_polls_shows_only_current_users_polls(self):
        own_poll = self._create_poll(self.user, question="Ayşe'nin kendi anketi?")
        other_poll = self._create_poll(self.other_user, question="Mehmet'in anketi?")

        self.client.force_login(self.user)
        response = self.client.get(reverse("polls:my_polls"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ayşe&#x27;nin kendi anketi?")
        self.assertNotContains(response, "Mehmet&#x27;in anketi?")

    def test_other_user_cannot_delete_poll_returns_403(self):
        poll = self._create_poll(self.user, question="Sadece Ayşe silebilir?")
        delete_url = reverse("polls:delete", kwargs={"poll_id": poll.pk})

        self.client.force_login(self.other_user)
        self.assertEqual(self.client.get(delete_url).status_code, 403)
        self.assertEqual(self.client.post(delete_url).status_code, 403)
        self.assertTrue(Poll.objects.filter(pk=poll.pk).exists())

    def test_owner_can_delete_poll_after_confirmation(self):
        poll = self._create_poll(self.user, question="Silinecek anket sorusu?")
        delete_url = reverse("polls:delete", kwargs={"poll_id": poll.pk})

        self.client.force_login(self.user)
        confirm_res = self.client.get(delete_url)
        self.assertEqual(confirm_res.status_code, 200)
        self.assertContains(confirm_res, poll.question)

        post_res = self.client.post(delete_url)
        self.assertRedirects(post_res, reverse("polls:my_polls"))
        self.assertFalse(Poll.objects.filter(pk=poll.pk).exists())

    def test_no_email_leaks_in_public_or_member_poll_pages(self):
        poll = self._create_poll(self.user, question="Gizlilik testi anketi?")

        for url in (
            reverse("polls:home"),
            reverse("polls:detail", kwargs={"poll_id": poll.pk}),
        ):
            res = self.client.get(url)
            self.assertEqual(res.status_code, 200)
            self.assertContains(res, self.user.username)
            self.assertNotContains(res, self.user.email)

        self.client.force_login(self.user)
        my_res = self.client.get(reverse("polls:my_polls"))
        self.assertEqual(my_res.status_code, 200)
        self.assertContains(my_res, self.user.username)
        self.assertNotContains(my_res, self.user.email)
