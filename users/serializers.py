from rest_framework import serializers
from users.models import User


class UserRegisterSerializer(serializers.ModelSerializer):
    """Сериализатор для регистрации нового пользователя."""
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ('id', 'email', 'password', 'tg_chat_id')

    def create(self, validated_data):
        # Используем create_user или set_password, чтобы пароль захешировался в БД
        user = User.objects.create(
            email=validated_data['email'],
            tg_chat_id=validated_data.get('tg_chat_id')
        )
        user.set_password(validated_data['password'])
        user.save()
        return user
