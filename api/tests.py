import re
from importlib import import_module

from django.apps import apps as global_apps
from django.contrib.auth.hashers import check_password
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase
from rest_framework.test import APIClient

from .models import UpscUser, generateUserId

USER = {'username': 'alice', 'password': 's3cret-pass', 'email': 'alice@example.com'}


def create_user(client, **overrides):
    return client.post('/user', {**USER, **overrides}, format='json')


class CreateUserTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_create_returns_201_without_password(self):
        res = create_user(self.client)
        self.assertEqual(res.status_code, 201)
        self.assertNotIn('password', res.data)
        self.assertRegex(res.data['userId'], r'^USER-[0-9A-F]{12}$')
        self.assertIsNotNone(res.data['createdAt'])
        self.assertIsNotNone(res.data['updatedAt'])

    def test_password_is_stored_hashed(self):
        create_user(self.client)
        stored = UpscUser.objects.get(username='alice').password
        self.assertNotEqual(stored, USER['password'])
        self.assertTrue(stored.startswith('argon2$'))
        self.assertTrue(check_password(USER['password'], stored))

    def test_invalid_payload_returns_400(self):
        res = self.client.post('/user', {'username': 'bob'}, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertIn('password', res.data)
        self.assertIn('email', res.data)
        self.assertFalse(UpscUser.objects.exists())

    def test_duplicate_username_returns_400(self):
        create_user(self.client)
        res = create_user(self.client, email='other@example.com')
        self.assertEqual(res.status_code, 400)
        self.assertIn('username', res.data)

    def test_client_cannot_set_user_id(self):
        res = create_user(self.client, userId='USER-HACKED')
        self.assertNotEqual(res.data['userId'], 'USER-HACKED')


class LookupTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user_id = create_user(self.client).data['userId']

    def test_find_user_by_user_id(self):
        res = self.client.get(f'/user/{self.user_id}')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['username'], 'alice')
        self.assertNotIn('password', res.data)

    def test_find_missing_user_returns_404(self):
        self.assertEqual(self.client.get('/user/USER-DOESNOTEXIST').status_code, 404)

    def test_list_users_hides_passwords(self):
        create_user(self.client, username='bob', email='bob@example.com')
        res = self.client.get('/users')
        self.assertEqual(res.status_code, 200)
        self.assertEqual([u['username'] for u in res.data], ['alice', 'bob'])
        self.assertTrue(all('password' not in u for u in res.data))


class LoginTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        create_user(self.client)

    def test_login_success_json(self):
        res = self.client.post('/login/user/', {'username': 'alice', 'password': USER['password']}, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['username'], 'alice')
        self.assertNotIn('password', res.data)

    def test_login_success_form_data(self):
        res = self.client.post('/login/user/', {'username': 'alice', 'password': USER['password']})
        self.assertEqual(res.status_code, 200)

    def test_wrong_password_returns_401(self):
        res = self.client.post('/login/user/', {'username': 'alice', 'password': 'nope'}, format='json')
        self.assertEqual(res.status_code, 401)

    def test_unknown_user_returns_401(self):
        res = self.client.post('/login/user/', {'username': 'ghost', 'password': 'x'}, format='json')
        self.assertEqual(res.status_code, 401)

    def test_missing_fields_returns_400(self):
        self.assertEqual(self.client.post('/login/user/', {}, format='json').status_code, 400)


class ModelTests(TestCase):
    def test_generated_user_ids_are_unique_and_well_formed(self):
        ids = {generateUserId() for _ in range(1000)}
        self.assertEqual(len(ids), 1000)
        self.assertTrue(all(re.fullmatch(r'USER-[0-9A-F]{12}', i) for i in ids))

    def test_updated_at_changes_on_save(self):
        user = UpscUser.objects.create(username='u', password='x', email='u@example.com')
        before = user.updatedAt
        user.email = 'u2@example.com'
        user.save()
        self.assertGreater(user.updatedAt, before)


class DataMigrationTests(TestCase):
    """Runs the 0004 forwards function directly against rows in the test DB."""

    def test_hashes_plaintext_and_keeps_unique_user_ids(self):
        # bulk_create bypasses the serializer, so these passwords are stored as plain text.
        UpscUser.objects.bulk_create([
            UpscUser(userId='TEMP-1', username='a', password='plain-a', email='a@example.com'),
            UpscUser(userId='TEMP-2', username='b', password='plain-b', email='b@example.com'),
        ])
        migration = import_module('api.migrations.0004_dedupe_userids_hash_passwords')
        migration.forwards(global_apps, None)

        a = UpscUser.objects.get(username='a')
        self.assertTrue(check_password('plain-a', a.password))
        self.assertEqual(a.userId, 'TEMP-1')

        # Running again must not double-hash.
        hashed = a.password
        migration.forwards(global_apps, None)
        self.assertEqual(UpscUser.objects.get(username='a').password, hashed)


class DedupeMigrationTests(TransactionTestCase):
    """Rolls the schema back to before the unique constraint, inserts duplicates, then migrates forward."""

    before = [('api', '0003_upscuser_timestamps')]
    after = [('api', '0005_alter_upscuser_userid_unique')]

    def test_duplicate_user_ids_are_reassigned(self):
        executor = MigrationExecutor(connection)
        executor.migrate(self.before)
        old_apps = executor.loader.project_state(self.before).apps
        OldUser = old_apps.get_model('api', 'UpscUser')
        OldUser.objects.create(userId='USER-1111', username='first', password='p1', email='1@example.com')
        OldUser.objects.create(userId='USER-1111', username='second', password='p2', email='2@example.com')

        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(self.after)

        first = UpscUser.objects.get(username='first')
        second = UpscUser.objects.get(username='second')
        self.assertEqual(first.userId, 'USER-1111')
        self.assertRegex(second.userId, r'^USER-[0-9A-F]{12}$')
        self.assertTrue(check_password('p2', second.password))
