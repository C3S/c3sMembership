# -*- coding: utf-8 -*-
"""
Test the c3smembership.security package
"""

import os
import shutil
import stat
import tempfile
import time
from unittest import TestCase, mock

from pyramid import testing
from pyramid.authentication import AuthTktCookieHelper
from pyramid.exceptions import ConfigurationError
from pyramid.request import Request
from pyramid.response import Response

from c3smembership.security import (
    AUTH_REISSUE_TIME,
    AUTH_TIMEOUT,
    create_authentication_policy,
    get_auth_secret,
)


class TestGetAuthSecret(TestCase):
    """
    Test the get_auth_secret function
    """

    def setUp(self):
        self.directory = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.directory)
        self.path = os.path.join(self.directory, 'auth_secret')

    def test_create_and_reuse(self):
        """
        The secret is created once, private to the owner, and then reused.
        """
        secret = get_auth_secret(self.path)
        self.assertEqual(len(secret), 64)
        self.assertEqual(
            stat.S_IMODE(os.stat(self.path).st_mode), 0o600)
        self.assertEqual(get_auth_secret(self.path), secret)
        # no temporary files are left behind
        self.assertEqual(os.listdir(self.directory), ['auth_secret'])

    def test_new_secret_after_deletion(self):
        """
        A different secret is created if the file was deleted.
        """
        secret = get_auth_secret(self.path)
        os.unlink(self.path)
        self.assertNotEqual(get_auth_secret(self.path), secret)

    def test_concurrent_creation(self):
        """
        The secret of another process is used if that process was faster.
        """
        with open(self.path, 'w') as secret_file:
            secret_file.write('other process')
        with mock.patch(
                'c3smembership.security.os.path.exists', return_value=False):
            self.assertEqual(get_auth_secret(self.path), 'other process')
        self.assertEqual(os.listdir(self.directory), ['auth_secret'])

    def test_empty_file(self):
        """
        An empty file is rejected instead of signing with an empty secret.
        """
        with open(self.path, 'w') as secret_file:
            secret_file.write('\n')
        with self.assertRaises(ConfigurationError):
            get_auth_secret(self.path)

    def test_without_path(self):
        """
        Without a path a new random secret is returned each time.
        """
        self.assertEqual(len(get_auth_secret()), 64)
        self.assertNotEqual(get_auth_secret(), get_auth_secret())


class TestAuthenticationPolicy(TestCase):
    """
    Test the policy created by create_authentication_policy
    """

    def setUp(self):
        testing.setUp()
        self.addCleanup(testing.tearDown)
        self.policy = create_authentication_policy(
            {'c3smembership.url': 'http://example.com'})

    @staticmethod
    def _login(policy):
        """
        Log in and return the Set-Cookie header.
        """
        headers = policy.remember(Request.blank('/'), 'rut')
        return headers[0][1]

    @staticmethod
    def _request(set_cookie):
        """
        Create a request which sends the cookie of the Set-Cookie header.
        """
        return Request.blank(
            '/', headers={'Cookie': set_cookie.split(';')[0]})

    def test_http_only(self):
        """
        The cookie is not accessible to JavaScript.
        """
        self.assertIn('HttpOnly', self._login(self.policy))

    def test_persistent(self):
        """
        The cookie is kept for the timeout when the browser is closed.
        """
        self.assertIn(
            f'Max-Age={AUTH_TIMEOUT};', self._login(self.policy))

    def test_secure(self):
        """
        The cookie is restricted to https only if the URL uses https.
        """
        for url, expected in (
                ('https://example.com', True),
                ('HTTPS://example.com', True),
                ('http://example.com', False),
                ('localhost', False)):
            with self.subTest(url=url):
                policy = create_authentication_policy(
                    {'c3smembership.url': url})
                attributes = self._login(policy).lower().split('; ')
                self.assertEqual('secure' in attributes, expected)
        self.assertNotIn(
            'secure', self._login(create_authentication_policy({})).lower())

    def test_login_accepted(self):
        """
        A cookie issued by the policy is accepted.
        """
        request = self._request(self._login(self.policy))
        self.assertEqual(self.policy.unauthenticated_userid(request), 'rut')

    def test_former_secret_rejected(self):
        """
        A cookie forged with the publicly known former secret is rejected.
        """
        forged = AuthTktCookieHelper(
            's0secret!!', hashalg='sha512').remember(
                Request.blank('/'), 'rut')[0][1]
        self.assertIsNone(
            self.policy.unauthenticated_userid(self._request(forged)))

    def test_timeout(self):
        """
        The cookie expires after the timeout.
        """
        set_cookie = self._login(self.policy)
        now = time.time()
        for age, expected in (
                (AUTH_TIMEOUT - 60, 'rut'),
                (AUTH_TIMEOUT + 60, None)):
            with self.subTest(age=age), mock.patch(
                    'pyramid.authentication.time_mod.time',
                    return_value=now + age):
                self.assertEqual(
                    self.policy.unauthenticated_userid(
                        self._request(set_cookie)),
                    expected)

    def test_reissue(self):
        """
        The cookie is renewed on usage and then valid for the full timeout.
        """
        set_cookie = self._login(self.policy)
        now = time.time()
        with mock.patch('pyramid.authentication.time_mod.time') as time_mock:
            # recently issued: not renewed
            time_mock.return_value = now + AUTH_REISSUE_TIME - 60
            request = self._request(set_cookie)
            self.policy.unauthenticated_userid(request)
            self.assertEqual(len(request.response_callbacks), 0)

            # used shortly before the timeout: renewed
            time_mock.return_value = now + AUTH_TIMEOUT - 60
            request = self._request(set_cookie)
            self.policy.unauthenticated_userid(request)
            response = Response()
            request._process_response_callbacks(response)
            renewed = response.headers['Set-Cookie']
            self.assertIn('HttpOnly', renewed)
            self.assertIn(f'Max-Age={AUTH_TIMEOUT};', renewed)

            # the renewed cookie outlives the original one
            time_mock.return_value = now + AUTH_TIMEOUT + 60
            self.assertEqual(
                self.policy.unauthenticated_userid(self._request(renewed)),
                'rut')
