from unittest.mock import patch
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from habits.models import Habit
from habits.tasks import send_habit_reminders
from users.models import User


class HabitTestCase(APITestCase):
    """Тестирование CRUD, прав доступа, валидации и задач для привычек."""

    def setUp(self):
        self.user = User.objects.create(email='test@mail.ru', tg_chat_id='123456')
        self.user.set_password('testpass123')
        self.user.save()

        self.other_user = User.objects.create(email='other@mail.ru')
        self.other_user.set_password('testpass123')
        self.other_user.save()

        self.habit = Habit.objects.create(
            user=self.user,
            place='Дом',
            time='12:00:00',
            action='Читать книгу',
            duration=60,
            periodicity=1,
            is_public=True
        )
        self.client.force_authenticate(user=self.user)

    def test_habit_create(self):
        """Тест успешного создания привычки."""
        url = reverse('habits:habit_create')
        data = {
            'place': 'Парк',
            'time': '08:00:00',
            'action': 'Бег',
            'duration': 90,
            'periodicity': 2,
            'reward': 'Смузи'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Habit.objects.count(), 2)

    def test_habit_list(self):
        """Тест получения списка своих привычек с пагинацией."""
        url = reverse('habits:habit_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)

    def test_public_habit_list(self):
        """Тест получения списка публичных привычек."""
        url = reverse('habits:public_habit_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)

    def test_habit_update_and_delete(self):
        """Тест обновления и удаления своей привычки."""
        update_url = reverse('habits:habit_update', args=[self.habit.pk])
        response = self.client.patch(update_url, {'place': 'Офис'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.habit.refresh_from_db()
        self.assertEqual(self.habit.place, 'Офис')

        delete_url = reverse('habits:habit_delete', args=[self.habit.pk])
        response = self.client.delete(delete_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Habit.objects.count(), 0)

    def test_habit_permission_other_user(self):
        """Тест запрета на изменение чужой привычки."""
        self.client.force_authenticate(user=self.other_user)
        update_url = reverse('habits:habit_update', args=[self.habit.pk])
        response = self.client.patch(update_url, {'place': 'Взлом'})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_validators(self):
        """Тест всех бизнес-валидаторов привычки."""
        url = reverse('habits:habit_create')
        pleasant = Habit.objects.create(
            user=self.user, place='Дом', time='13:00:00',
            action='Съесть яблоко', is_pleasant=True, duration=30
        )

        # 1. Одновременно reward и related_habit
        res = self.client.post(url, {
            'place': 'Дом', 'time': '10:00:00', 'action': 'Йога',
            'duration': 60, 'reward': 'Чай', 'related_habit': pleasant.pk
        })
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

        # 2. Длительность > 120 секунд
        res = self.client.post(url, {
            'place': 'Дом', 'time': '10:00:00', 'action': 'Йога', 'duration': 150
        })
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

        # 3. Связанная привычка не является приятной
        res = self.client.post(url, {
            'place': 'Дом', 'time': '10:00:00', 'action': 'Йога',
            'duration': 60, 'related_habit': self.habit.pk
        })
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

        # 4. У приятной привычки указано вознаграждение
        res = self.client.post(url, {
            'place': 'Дом', 'time': '10:00:00', 'action': 'Ванна',
            'duration': 60, 'is_pleasant': True, 'reward': 'Кофе'
        })
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

        # 5. Периодичность > 7 дней
        res = self.client.post(url, {
            'place': 'Дом', 'time': '10:00:00', 'action': 'Йога',
            'duration': 60, 'periodicity': 10
        })
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    @patch('habits.tasks.send_telegram_message')
    def test_send_habit_reminders_task(self, mock_send):
        """Тест задачи Celery по рассылке напоминаний."""
        from django.utils import timezone
        now = timezone.localtime(timezone.now())
        Habit.objects.create(
            user=self.user, place='Кухня', time=now.time(),
            action='Выпить воду', duration=30, reward='Улыбка'
        )
        send_habit_reminders()
        self.assertTrue(mock_send.called)
