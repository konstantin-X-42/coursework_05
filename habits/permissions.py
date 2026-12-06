from rest_framework.permissions import BasePermission


class IsOwner(BasePermission):
    """Проверка, что текущий пользователь является владельцем объекта."""
    message = 'Вы не являетесь владельцем этой привычки.'

    def has_object_permission(self, request, view, obj):
        return obj.user == request.user
