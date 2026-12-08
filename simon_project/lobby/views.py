from channels.layers import get_channel_layer
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Max, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render

from asgiref.sync import async_to_sync

from . import game_logic
from .models import Game, Player
from .tasks import schedule_turn_timer
from .utils import generate_unique_code, get_public_games

TURN_DURATIONS = [10, 15, 20, 25, 30, 45, 60]


def index(request):
    return render(request, "home.html", {"user": request.user})


@login_required
def join(request, code):
    game = get_object_or_404(Game, code=code)
    if request.method == "POST":
        from django.db import transaction

        with transaction.atomic():
            game = Game.objects.select_for_update().get(pk=game.pk)
            if (
                not game.launched
                and not game.players.filter(user=request.user).exists()
            ):
                player_count = game.players.count()
                if player_count < 4:
                    Player.objects.create(
                        user=request.user, game=game, order=player_count
                    )
    return redirect("lobby:room", code=code)


@login_required
def room(request, code):
    game = get_object_or_404(Game, code=code)
    is_in_game = (
        request.user.is_authenticated
        and game.players.filter(user=request.user).exists()
    )
    if game.launched and is_in_game:
        return redirect("lobby:play", code=code)
    players = list(game.players.order_by("order"))
    slots = players + [None] * (4 - len(players))
    return render(
        request,
        "lobby/room.html",
        {"game": game, "slots": slots, "is_in_game": is_in_game, "user": request.user},
    )


@login_required
def play(request, code):
    game = get_object_or_404(Game, code=code)
    if not game.launched or not game.players.filter(user=request.user).exists():
        return redirect("lobby:room", code=code)
    return render(request, "lobby/game.html", {"game": game, "user": request.user})


@login_required
def play_again(request, code):
    old_game = get_object_or_404(Game, code=code)

    # only the winner can start a new game, once the game is over
    if request.method != "POST" or old_game.winner != request.user:
        return redirect("lobby:play", code=code)

    new_code = generate_unique_code()
    new_game = Game.objects.create(
        code=new_code,
        is_public=old_game.is_public,
        turn_duration=old_game.turn_duration,
    )
    Player.objects.create(user=request.user, game=new_game, order=0)

    # tell the other players still on the game page
    layer = get_channel_layer()
    async_to_sync(layer.group_send)(
        "game_" + code,
        {
            "type": "new_game",
            "code": new_code,
        },
    )

    return redirect("lobby:room", code=new_code)


@login_required
def leave(request, code):
    game = get_object_or_404(Game, code=code)
    if request.method == "POST":
        turn_changed = game_logic.leave_game(code, request.user)
        if turn_changed:  # new player timer to start
            timer = game_logic.get_turn_timer(code)
            if timer:
                turn_id, ends_at = timer
                schedule_turn_timer(code, turn_id, ends_at)

        layer = get_channel_layer()
        state = game_logic.get_state(code)
        players = [p["name"] for p in state["players"]]
        async_to_sync(layer.group_send)(
            "game_" + code,
            {
                "type": "players_update",
                "players": players,
            },
        )
        async_to_sync(layer.group_send)(
            "game_" + code,
            {
                "type": "state_update",
                "state": state,
            },
        )
    return redirect("lobby:index")


@login_required
def public_games(request):
    """Partial page refreshed by htmx on the join page."""
    return render(request, "lobby/_public_games.html", {"games": get_public_games()})


@login_required
def join_game(request):
    context = {"games": get_public_games(), "user": request.user}
    if request.method == "POST":
        code = request.POST.get("code", "").strip().upper()
        if Game.objects.filter(code=code).exists():
            return redirect("lobby:room", code=code)
        context["error"] = "This room does not exist."
    return render(request, "lobby/join_game.html", context)


@login_required
def create_game(request):
    if request.method == "POST":
        is_public = request.POST.get("is_public") == "on"

        try:
            duration = int(request.POST.get("turn_duration", 30))
        except ValueError:
            duration = 30
        if duration not in TURN_DURATIONS:
            duration = 30

        code = generate_unique_code()
        game = Game.objects.create(
            code=code, is_public=is_public, turn_duration=duration
        )
        Player.objects.create(user=request.user, game=game, order=0)
        return redirect("lobby:room", code=code)
    return render(
        request,
        "lobby/create_game.html",
        {
            "user": request.user,
            "durations": TURN_DURATIONS,
        },
    )


@login_required
def scores(request):
    User = get_user_model()
    rows = []

    for user in User.objects.all():
        # every game this user played that actually started
        participations = Player.objects.filter(user=user, game__launched=True)

        games_played = participations.count()
        if games_played == 0:
            continue  # never played: not in the table

        best_sequence = 0
        total_turns = 0
        for participation in participations:
            best_sequence = max(best_sequence, participation.longest_sequence)
            total_turns = total_turns + participation.successful_turns

        wins = Game.objects.filter(winner=user).count()

        rows.append(
            {
                "username": user.username,
                "best_sequence": best_sequence,
                "total_turns": total_turns,
                "games_played": games_played,
                "wins": wins,
            }
        )

    # best sequence first, then most turns
    rows.sort(key=lambda row: (row["best_sequence"], row["total_turns"]), reverse=True)

    return render(request, "lobby/scores.html", {"players": rows})
