from celery import shared_task
from django.utils import timezone
from habits.models import Habit
from habits.services import send_telegram_message


@shared_task
def send_habit_reminders():
    """Проверяет привычки на текущую минуту и отправляет напоминания в Telegram."""
    # Получаем текущее локальное время (часы и минуты)
    now = timezone.localtime(timezone.now())
    current_hour = now.hour
    current_minute = now.minute

    # Ищем привычки, у которых совпадают час и минута, и у пользователя указан tg_chat_id
    habits = Habit.objects.filter(
        time__hour=current_hour,
        time__minute=current_minute,
        user__tg_chat_id__isnull=False
    ).exclude(user__tg_chat_id='')

    for habit in habits:
        message = (
            f'Напоминание о привычке!\n'
            f'Действие: {habit.action}\n'
            f'Время: {habit.time.strftime("%H:%M")}\n'
            f'Место: {habit.place}\n'
            f'Время на выполнение: {habit.duration} сек.'
        )
        if habit.reward:
            message += f'\nВознаграждение: {habit.reward}'
        elif habit.related_habit:
            message += f'\nПриятная привычка после: {habit.related_habit.action}'

        send_telegram_message(habit.user.tg_chat_id, message)
