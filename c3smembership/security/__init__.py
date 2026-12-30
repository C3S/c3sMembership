import os
import secrets
import tempfile

from pyramid.authentication import AuthTktAuthenticationPolicy
from pyramid.authorization import (
    Allow,
    # Deny,
)
from pyramid.authorization import ALL_PERMISSIONS
from pyramid.exceptions import ConfigurationError

# Staff is logged out after this time of inactivity, in seconds.
AUTH_TIMEOUT = 14 * 24 * 60 * 60
# Minimum age in seconds after which the login cookie is renewed on usage.
AUTH_REISSUE_TIME = 10 * 60


def _create_auth_secret_file(path):
    """
    Create the file with a new random secret unless it already exists.

    The secret is written to a temporary file first and then linked to its
    destination. Processes starting at the same time therefore never see an
    incomplete file and all end up with the same secret.
    """
    # mkstemp creates the file readable and writable by the owner only
    handle, temp_path = tempfile.mkstemp(
        prefix=os.path.basename(path) + '.',
        dir=os.path.dirname(os.path.abspath(path)))
    try:
        with os.fdopen(handle, 'w') as temp_file:
            temp_file.write(secrets.token_hex(32))
        try:
            os.link(temp_path, path)
        except FileExistsError:
            # another process was faster, its secret is used
            pass
    finally:
        os.unlink(temp_path)


def get_auth_secret(path=None):
    """
    Get the secret which is used to sign the login cookie.

    The secret is generated on first use and stored in a file in order to keep
    staff logged in when the application is restarted. Losing the file is
    harmless as it only requires staff to log in again.

    Args:
        path: the path of the file storing the secret. If not set, a random
            secret is returned which is not stored.

    Returns:
        str: the secret
    """
    if not path:
        return secrets.token_hex(32)
    if not os.path.exists(path):
        _create_auth_secret_file(path)
    with open(path) as secret_file:
        secret = secret_file.read().strip()
    if not secret:
        raise ConfigurationError(
            f'The auth secret file "{path}" is empty. Delete it and restart '
            'the application to generate a new secret.')
    return secret


def create_authentication_policy(settings):
    """
    Create the policy which authenticates staff by a signed login cookie.

    Args:
        settings: the application settings

    Returns:
        AuthTktAuthenticationPolicy: the authentication policy
    """
    url = settings.get('c3smembership.url', '')
    return AuthTktAuthenticationPolicy(
        get_auth_secret(settings.get('c3smembership.auth_secret_file')),
        callback=groupfinder,
        # Browsers only send secure cookies via https. They must not be used
        # if the application is run via http, e.g. for development.
        secure=url.lower().startswith('https://'),
        http_only=True,
        timeout=AUTH_TIMEOUT,
        # keep the cookie when the browser is closed
        max_age=AUTH_TIMEOUT,
        reissue_time=AUTH_REISSUE_TIME)


def groupfinder(userid, request):
    """
    Find Groups for a user.

    Args:
        userid: the current userid
        request: the current request

    Returns:
        list: strings of group names
    """
    user = request.user
    if user:
        return ['%s' % g for g in user.groups]


# ### MAP GROUPS TO PERMISSIONS
class Root(object):
    """
    This is the Security Root object,
    where groups are given certain permissions.

    see also
    http://docs.pylonsproject.org/projects/pyramid/en/latest/narr/security.html#assigning-acls-to-your-resource-objects

    **__acl__**

    * Access Control List (ACL) consisting of Access Control Entries (ACE)
    """
    __acl__ = [
        (Allow, 'system.Everyone', 'view'),
        (Allow, 'group:staff', ALL_PERMISSIONS),
    ]

    def __init__(self, request):
        self.request = request
