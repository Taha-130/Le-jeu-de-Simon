from datetime import timedelta

from django.conf import settings
from django.db import models


class Game(models.Model):
    code = models.CharField(max_length=6, unique=True)
    launched = models.BooleanField(default=False)
    curr_player = models.IntegerField(default=0)
    curr_step = models.IntegerField(default=0)
    step_start_time = models.DateTimeField(null=True, blank=True)
    sequence = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)
    turn_id = models.IntegerField(default=0)
    turn_duration = models.IntegerField(default=30)
    winner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="won_games",
    )

    is_public = models.BooleanField(default=False)

    def __str__(self):
        return f"Salon {self.code}"

    @property
    def turn_ends_at(self):
        """None if no active timer"""
        if (
            not self.launched
            or self.step_start_time is None
            or self.winner_id is not None
        ):
            return None
        return self.step_start_time + timedelta(seconds=self.turn_duration)


class Player(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="participations",
    )
    game = models.ForeignKey(Game, on_delete=models.CASCADE, related_name="players")
    order = models.IntegerField(default=0)
    eliminated = models.BooleanField(default=False)
    successful_turns = models.IntegerField(default=0)
    longest_sequence = models.IntegerField(default=0)

    def __str__(self):
        return f"{self.user.username} ({self.game.code})"
