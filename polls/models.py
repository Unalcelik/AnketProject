from django.conf import settings
from django.db import models
from django.db.models import Q


class Poll(models.Model):
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="polls",
        verbose_name="Yazar",
    )
    question = models.CharField("Soru", max_length=200)
    created_at = models.DateTimeField("Oluşturulma tarihi", auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "Anket"
        verbose_name_plural = "Anketler"

    def __str__(self) -> str:
        return self.question


class Option(models.Model):
    poll = models.ForeignKey(
        Poll,
        on_delete=models.CASCADE,
        related_name="options",
        verbose_name="Anket",
    )
    text = models.CharField("Seçenek metni", max_length=80)
    position = models.PositiveSmallIntegerField("Sıra")

    class Meta:
        ordering = ["position"]
        verbose_name = "Seçenek"
        verbose_name_plural = "Seçenekler"

    def __str__(self) -> str:
        return self.text


class Vote(models.Model):
    poll = models.ForeignKey(
        Poll,
        on_delete=models.CASCADE,
        related_name="votes",
        verbose_name="Anket",
    )
    option = models.ForeignKey(
        Option,
        on_delete=models.CASCADE,
        related_name="votes",
        verbose_name="Seçenek",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="votes",
        verbose_name="Kullanıcı",
    )
    voter_token = models.UUIDField("Oy veren belirteci", db_index=True)
    created_at = models.DateTimeField("Oy tarihi", auto_now_add=True)

    class Meta:
        verbose_name = "Oy"
        verbose_name_plural = "Oylar"
        constraints = [
            models.UniqueConstraint(
                fields=["poll", "voter_token"],
                name="uniq_vote_poll_token",
            ),
            models.UniqueConstraint(
                fields=["poll", "user"],
                condition=Q(user__isnull=False),
                name="uniq_vote_poll_user",
            ),
        ]

    def __str__(self) -> str:
        return f"Oy #{self.pk} — Anket #{self.poll_id}"
