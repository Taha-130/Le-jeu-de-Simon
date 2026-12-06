from django.contrib import admin

from .models import Game, Player


@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "is_public",
        "launched",
        "winner",
        "turn_duration",
        "curr_player",
        "curr_step",
        "created_at",
    )
    list_filter = ("is_public", "launched", "turn_duration", "created_at")
    search_fields = ("code", "winner__username")
    ordering = ("-created_at",)


@admin.register(Player)
class PlayerAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "game",
        "order",
        "eliminated",
        "successful_turns",
        "longest_sequence",
    )
    list_filter = ("eliminated", "game__launched")
    search_fields = ("user__username", "game__code")
    ordering = ("game", "order")
