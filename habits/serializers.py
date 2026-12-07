from rest_framework import serializers
from habits.models import Habit
from habits.validators import validate_habit


class HabitSerializer(serializers.ModelSerializer):
    """Сериализатор для модели привычки с валидацией по ТЗ."""
    user = serializers.ReadOnlyField(source='user.email')

    class Meta:
        model = Habit
        fields = '__all__'

    def validate(self, attrs):
        # Передаем attrs и self.instance (нужно при PATCH-запросах) в наш валидатор
        validate_habit(attrs, instance=self.instance)
        return attrs
