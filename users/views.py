from rest_framework import generics
from rest_framework.permissions import AllowAny
from users.models import User
from users.serializers import UserRegisterSerializer


class UserCreateAPIView(generics.CreateAPIView):
    """Эндпоинт регистрации пользователя (доступен всем)."""
    serializer_class = UserRegisterSerializer
    queryset = User.objects.all()
    permission_classes = [AllowAny]  # Разрешаем доступ неавторизованным пользователям
