from asgiref.sync import async_to_sync
from celery import shared_task
from channels.layers import get_channel_layer
from . import game_logic


def schedule_turn_timer(code, turn_id, duration):
    expire_turn_task.apply_async(args=[code, turn_id], countdown=duration)


@shared_task
def expire_turn_task(code, expected_turn_id):
    expired = game_logic.expire_turn(code, expected_turn_id)
    if not expired:
        return

    state = game_logic.get_state(code)
    layer = get_channel_layer()
    async_to_sync(layer.group_send)(
        "game_" + code,
        {
            "type": "state_update",
            "state": state,
        }
    )
    timer = game_logic.get_turn_timer(code)
    if timer:
        next_turn_id, duration = timer
        schedule_turn_timer(code, next_turn_id, duration)
