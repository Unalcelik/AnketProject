from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.template.loader import render_to_string
from django.test import TestCase
from django.urls import reverse

from .models import Option, Poll, Vote
from .views import VOTER_TOKEN_COOKIE, _calculate_percent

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


class VoteTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            email="sahip@example.com",
            username="sahip_01",
            password="GucluParola123!",
        )
        self.member = User.objects.create_user(
            email="uye@example.com",
            username="uye_02",
            password="GucluParola123!",
        )
        self.poll = Poll.objects.create(
            author=self.owner,
            question="Bugün döner mi yesem, haşlama mı?",
        )
        self.opt1 = Option.objects.create(poll=self.poll, text="Döner", position=0)
        self.opt2 = Option.objects.create(poll=self.poll, text="Haşlama", position=1)
        self.vote_url = reverse("polls:vote", kwargs={"poll_id": self.poll.pk})
        self.detail_url = reverse("polls:detail", kwargs={"poll_id": self.poll.pk})

    def test_zero_vote_state_hides_percentages_and_calculates_zero(self):
        self.assertEqual(_calculate_percent(0, 0), 0)
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "0 oy")
        self.assertContains(response, "vote-form")
        self.assertNotContains(response, "poll-results")

    def test_vote_requires_post(self):
        response = self.client.get(self.vote_url)
        self.assertEqual(response.status_code, 405)

    def test_guest_vote_without_js_redirects_sets_signed_cookie_and_persists_results(self):
        response = self.client.post(
            self.vote_url,
            {"option_id": self.opt1.pk, "next": self.detail_url},
        )
        self.assertRedirects(response, self.detail_url)
        self.assertIn(VOTER_TOKEN_COOKIE, response.cookies)
        cookie = response.cookies[VOTER_TOKEN_COOKIE]
        self.assertTrue(cookie["httponly"])
        self.assertEqual(cookie["samesite"], "Lax")
        self.assertEqual(Vote.objects.count(), 1)

        detail_res = self.client.get(self.detail_url)
        self.assertContains(detail_res, "poll-results")
        self.assertContains(detail_res, "1 oy (100%)")
        self.assertContains(detail_res, "0 oy (0%)")
        self.assertContains(detail_res, "✓")

    def test_guest_vote_json_and_duplicate_vote_prevention(self):
        first = self.client.post(
            self.vote_url,
            {"option_id": self.opt1.pk},
            HTTP_ACCEPT="application/json",
        )
        self.assertEqual(first.status_code, 200)
        data1 = first.json()
        self.assertEqual(data1["total"], 1)
        self.assertEqual(data1["selected"], self.opt1.pk)
        self.assertFalse(data1["already_voted"])
        self.assertEqual(
            data1["options"],
            [
                {"id": self.opt1.pk, "votes": 1, "percent": 100},
                {"id": self.opt2.pk, "votes": 0, "percent": 0},
            ],
        )
        self.assertNotIn("sahip@example.com", first.content.decode("utf-8"))

        second = self.client.post(
            self.vote_url,
            {"option_id": self.opt2.pk},
            HTTP_ACCEPT="application/json",
        )
        self.assertEqual(second.status_code, 200)
        data2 = second.json()
        self.assertEqual(Vote.objects.count(), 1)
        self.assertTrue(data2["already_voted"])
        self.assertEqual(data2["selected"], self.opt1.pk)
        self.assertEqual(data2["total"], 1)

    def test_owner_can_vote_and_member_cannot_double_vote(self):
        self.client.force_login(self.owner)
        first = self.client.post(
            self.vote_url,
            {"option_id": self.opt2.pk},
            HTTP_ACCEPT="application/json",
        )
        self.assertEqual(first.status_code, 200)
        self.assertFalse(first.json()["already_voted"])
        self.assertEqual(Vote.objects.get().user, self.owner)

        # Even if cookies are cleared, authenticated user cannot vote twice on same poll
        self.client.cookies.pop(VOTER_TOKEN_COOKIE, None)
        second = self.client.post(
            self.vote_url,
            {"option_id": self.opt1.pk},
            HTTP_ACCEPT="application/json",
        )
        self.assertEqual(second.status_code, 200)
        self.assertTrue(second.json()["already_voted"])
        self.assertEqual(second.json()["selected"], self.opt2.pk)
        self.assertEqual(Vote.objects.count(), 1)

    def test_guest_to_member_transition_prevents_second_vote(self):
        # First vote as guest
        guest_res = self.client.post(
            self.vote_url,
            {"option_id": self.opt1.pk},
            HTTP_ACCEPT="application/json",
        )
        self.assertEqual(guest_res.status_code, 200)
        self.assertFalse(guest_res.json()["already_voted"])

        # Then log in as a member keeping the same browser cookie
        self.client.force_login(self.member)
        detail_res = self.client.get(self.detail_url)
        self.assertContains(detail_res, "poll-results")

        second = self.client.post(
            self.vote_url,
            {"option_id": self.opt2.pk},
            HTTP_ACCEPT="application/json",
        )
        self.assertEqual(second.status_code, 200)
        self.assertTrue(second.json()["already_voted"])
        self.assertEqual(second.json()["selected"], self.opt1.pk)
        self.assertEqual(Vote.objects.count(), 1)

    def test_option_from_another_poll_returns_400(self):
        other_poll = Poll.objects.create(author=self.owner, question="Başka bir anket?")
        other_opt = Option.objects.create(poll=other_poll, text="Başka seçenek", position=0)

        res_html = self.client.post(self.vote_url, {"option_id": other_opt.pk})
        self.assertEqual(res_html.status_code, 400)

        res_json = self.client.post(
            self.vote_url,
            {"option_id": other_opt.pk},
            HTTP_ACCEPT="application/json",
        )
        self.assertEqual(res_json.status_code, 400)

        res_missing = self.client.post(self.vote_url, {}, HTTP_ACCEPT="application/json")
        self.assertEqual(res_missing.status_code, 400)
        self.assertEqual(Vote.objects.count(), 0)

    def test_concurrent_integrity_error_is_handled_gracefully(self):
        self.client.force_login(self.member)
        with patch.object(Vote.objects, "create", side_effect=IntegrityError("duplicate")):
            response = self.client.post(
                self.vote_url,
                {"option_id": self.opt1.pk},
                HTTP_ACCEPT="application/json",
            )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload["already_voted"])
        self.assertEqual(payload["selected"], self.opt1.pk)
        self.assertEqual(payload["total"], 0)


class UIAndAccessibilityTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="ui@example.com",
            username="ui_tester",
            password="GucluParola123!",
        )

    def test_base_template_includes_font_and_skip_link(self):
        response = self.client.get(reverse("polls:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Plus+Jakarta+Sans")
        self.assertContains(response, 'href="#main-content"')
        self.assertContains(response, "İçeriğe geç")

    def test_five_option_poll_renders_five_color_indices_before_and_after_vote(self):
        poll = Poll.objects.create(author=self.user, question="Hangi rengi seçersin?")
        options = [
            Option.objects.create(poll=poll, text=f"Seçenek {i + 1}", position=i)
            for i in range(5)
        ]
        detail_url = reverse("polls:detail", kwargs={"poll_id": poll.pk})

        before = self.client.get(detail_url)
        for i in range(5):
            self.assertContains(before, f'data-option-index="{i}"')

        self.client.post(
            reverse("polls:vote", kwargs={"poll_id": poll.pk}),
            {"option_id": options[2].pk},
        )
        after = self.client.get(detail_url)
        for i in range(5):
            self.assertContains(after, f'data-option-index="{i}"')
        self.assertContains(after, "✓")

    def test_custom_404_and_500_templates_render(self):
        not_found = self.client.get("/olmayan-bir-sayfa/")
        self.assertEqual(not_found.status_code, 404)

        rendered_404 = render_to_string("404.html")
        self.assertIn("Aradığın sayfa bulunamadı.", rendered_404)
        self.assertIn("Ana Sayfaya Dön", rendered_404)

        rendered_500 = render_to_string("500.html")
        self.assertIn("Beklenmeyen bir hata oluştu.", rendered_500)
        self.assertIn('href="/"', rendered_500)
