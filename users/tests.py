from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from users.models import User


class UserTestCase(APITestCase):
    """Тестирование регистрации и авторизации пользователей."""

    def test_user_register_and_login(self):
        register_url = reverse('users:register')
        data = {
            'email': 'newuser@mail.ru',
            'password': 'strongpassword123',
            'tg_chat_id': '987654'
        }
        response = self.client.post(register_url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(User.objects.count(), 1)

        login_url = reverse('users:login')
        login_res = self.client.post(login_url, {
            'email': 'newuser@mail.ru',
            'password': 'strongpassword123'
        })
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)
        self.assertIn('access', login_res.data)
