from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from users.models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    model = User
    # Какие поля показывать в списке пользователей в админке
    list_display = ('id', 'email', 'tg_chat_id', 'is_staff', 'is_active')
    # Сортировка по email вместо удаленного username
    ordering = ('email',)
    search_fields = ('email', 'tg_chat_id')

    # Поля при редактировании существующего пользователя
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Telegram и личные данные', {'fields': ('first_name', 'last_name', 'tg_chat_id')}),
        ('Права доступа', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Важные даты', {'fields': ('last_login', 'date_joined')}),
    )

    # Поля при создании нового пользователя через админку
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'tg_chat_id', 'password1', 'password2'),
        }),
    )
