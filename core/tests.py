from django.test import TestCase

from django.contrib.auth import get_user_model

from .models import SystemLog


class SystemLogModelTest(TestCase):
	def test_create_system_log(self):
		User = get_user_model()
		user = User.objects.create_user(username='testuser', password='testpass')

		initial_count = SystemLog.objects.count()

		SystemLog.objects.create(
			user=user,
			level='INFO',
			action='TEST',
			description='Prueba de creación de SystemLog',
		)

		self.assertEqual(SystemLog.objects.count(), initial_count + 1)
