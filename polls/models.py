from django.conf import settings
from django.db import models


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
