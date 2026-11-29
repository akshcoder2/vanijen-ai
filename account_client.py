"""Desktop browser OAuth and in-memory Vanijen session client."""
import json
import os
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *_args, **_kwargs):
        return None


class AccountClient:
    def __init__(self, home):
        self.config = home / 'google-desktop-client.json'
        self.base = os.getenv('VANIJEN_ACCOUNT_URL', '').rstrip('/')
        self.token = None

    @property
    def configured(self):
        parsed = urlsplit(self.base)
        return (parsed.scheme == 'https' and bool(parsed.hostname) and not parsed.username
                and not parsed.query and not parsed.fragment and self.config.is_file())

    def request(self, path, data=None):
        if not self.configured:
            raise RuntimeError('Account sign-in is not configured')
        headers = {'Accept': 'application/json'}
        if self.token:
            headers['Authorization'] = 'Bearer ' + self.token
        if data is not None:
            headers['Content-Type'] = 'application/json'
        req = Request(self.base + path, data=None if data is None else json.dumps(data).encode(), headers=headers)
        with build_opener(NoRedirect()).open(req, timeout=15) as response:
            return json.loads(response.read(16384))

    def sign_in(self):
        if not self.configured:
            raise RuntimeError('Account sign-in is not configured')
        from google_auth_oauthlib.flow import InstalledAppFlow

        flow = InstalledAppFlow.from_client_secrets_file(str(self.config), scopes=['openid'],
                                                         autogenerate_code_verifier=True)
        credentials = flow.run_local_server(host='127.0.0.1', port=0, timeout_seconds=120,
                                            authorization_prompt_message=None, access_type='online',
                                            prompt='select_account')
        if not credentials.id_token:
            raise RuntimeError('No Google identity was returned')
        self.token = self.request('/v1/auth/google', {'id_token': credentials.id_token})['session_token']
        return self.status()

    def status(self):
        return self.request('/v1/account')

    def sign_out(self):
        try:
            if self.token:
                self.request('/v1/auth/logout', {})
        finally:
            self.token = None
