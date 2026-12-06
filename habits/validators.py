from rest_framework.serializers import ValidationError


def validate_habit(attrs, instance=None):
    """Комплексная валидация полей привычки согласно ТЗ."""
    # Если идет частичное обновление (PATCH), берем недостающие поля из существующего объекта instance
    reward = attrs.get('reward', getattr(instance, 'reward', None))
    related_habit = attrs.get('related_habit', getattr(instance, 'related_habit', None))
    is_pleasant = attrs.get('is_pleasant', getattr(instance, 'is_pleasant', False))
    duration = attrs.get('duration', getattr(instance, 'duration', None))
    periodicity = attrs.get('periodicity', getattr(instance, 'periodicity', 1))

    # 1. Исключить одновременный выбор связанной привычки и вознаграждения
    if reward and related_habit:
        raise ValidationError(
            'Нельзя одновременно указывать вознаграждение и связанную привычку.'
        )

    # 2. Время выполнения должно быть не больше 120 секунд
    if duration is not None and duration > 120:
        raise ValidationError(
            'Время выполнения привычки не может превышать 120 секунд.'
        )

    # 3. В связанные привычки могут попадать только приятные привычки
    if related_habit and not related_habit.is_pleasant:
        raise ValidationError(
            'В связанные привычки можно добавлять только привычки с признаком приятной привычки.'
        )

    # 4. У приятной привычки не может быть вознаграждения или связанной привычки
    if is_pleasant and (reward or related_habit):
        raise ValidationError(
            'У приятной привычки не может быть вознаграждения или связанной привычки.'
        )

    # 5. Нельзя выполнять привычку реже, чем 1 раз в 7 дней (и не меньше 1 дня)
    if periodicity < 1 or periodicity > 7:
        raise ValidationError(
            'Периодичность выполнения привычки должна быть от 1 до 7 дней.'
        )
