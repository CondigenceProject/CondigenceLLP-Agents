"""
Google Workspace OAuth 2.0 Connection Utility for Condigence LLP
Authorizes Gmail and Google Sheets access, generating and saving config/google_token.json.
"""
import os
import sys
import json
import webbrowser
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

# Ensure UTF-8 output on Windows
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from google_auth_oauthlib.flow import Flow
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

from app.config import settings

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/spreadsheets.readonly",
    "https://www.googleapis.com/auth/userinfo.email"
]

LOCAL_PORT = 8080
LOCAL_REDIRECT_URI = f"http://localhost:{LOCAL_PORT}/"


class OAuthCallbackHandler(BaseHTTPRequestHandler):
    auth_code = None

    def do_GET(self):
        query = urlparse(self.path).query
        params = parse_qs(query)
        if "code" in params:
            OAuthCallbackHandler.auth_code = params["code"][0]
            self.send_response(200)
            self.send_header("Content-type", "text/html")
            self.end_headers()
            html = """
            <html>
            <body style="font-family: Arial, sans-serif; text-align: center; padding: 50px; background: #0f172a; color: #f8fafc;">
                <h2 style="color: #10b981;">✓ Google Account Connected Successfully!</h2>
                <p>Condigence AI Operations System has received your OAuth authorization.</p>
                <p style="color: #94a3b8;">You can now close this tab and return to the terminal.</p>
            </body>
            </html>
            """
            self.wfile.write(html.encode("utf-8"))
        else:
            self.send_response(400)
            self.end_headers()
            self.wfile.write(b"Failed: No authorization code received.")

    def log_message(self, format, *args):
        return  # Silence server access logs


def main():
    print("=" * 70)
    print(" CONDIGENCE LLP — GOOGLE WORKSPACE (GMAIL & SHEETS) CONNECTOR SETUP")
    print("=" * 70)

    creds_path = "config/google_credentials.json"
    if not os.path.exists(creds_path):
        if settings.GMAIL_CREDENTIALS_JSON_PATH and os.path.exists(settings.GMAIL_CREDENTIALS_JSON_PATH):
            creds_path = settings.GMAIL_CREDENTIALS_JSON_PATH
        else:
            print(f"\n[ERROR] Credentials file not found at '{creds_path}' or GMAIL_CREDENTIALS_JSON_PATH.")
            sys.exit(1)

    print(f"\n1. Using credentials definition: {creds_path}")
    with open(creds_path, "r") as f:
        data = json.load(f)
    client_type = list(data.keys())[0]
    client_info = data[client_type]
    print(f"   - OAuth Client Type: {client_type}")
    print(f"   - Google Project ID: {client_info.get('project_id')}")
    print(f"   - Client ID: {client_info.get('client_id')[:35]}...")

    # Determine redirect URI
    # Default to localhost callback
    redirect_uri = settings.GOOGLE_REDIRECT_URI
    if "--local-server" in sys.argv:
        redirect_uri = LOCAL_REDIRECT_URI

    print(f"\n2. Configuring OAuth Flow (Redirect URI: {redirect_uri})")
    try:
        flow = Flow.from_client_secrets_file(
            creds_path,
            scopes=SCOPES,
            redirect_uri=redirect_uri
        )
    except Exception as e:
        print(f"[ERROR] Failed to initialize Google OAuth flow: {e}")
        sys.exit(1)

    auth_url, state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent"
    )

    print("\n3. Please authorize Google Workspace access:")
    print("   Open the following URL in your web browser:\n")
    print(auth_url)
    print("\n" + "-" * 70)

    try:
        webbrowser.open(auth_url)
        print("   -> Opened browser automatically. Log in and click 'Continue'/'Allow'.")
    except Exception:
        pass

    auth_code = None

    if "--local-server" in sys.argv:
        print(f"\n   Waiting for redirect on {redirect_uri} ...")
        httpd = HTTPServer(("localhost", LOCAL_PORT), OAuthCallbackHandler)
        while not OAuthCallbackHandler.auth_code:
            httpd.handle_request()
        auth_code = OAuthCallbackHandler.auth_code
    else:
        print("\n   After clicking 'Allow', you will be redirected.")
        print("   If your browser redirects to a URL like 'http://localhost:8000/api/v1/connectors/google/callback?code=...':")
        print("   Copy the entire redirected URL or just the 'code=' parameter value.")
        pasted = input("\n   Paste the redirected URL or Code here: ").strip()

        if "code=" in pasted:
            p = urlparse(pasted)
            q = parse_qs(p.query)
            auth_code = q.get("code", [None])[0]
        else:
            auth_code = pasted

    if not auth_code:
        print("\n[ERROR] No valid authorization code provided.")
        sys.exit(1)

    print("\n4. Exchanging authorization code for persistent offline tokens...")
    try:
        flow.fetch_token(code=auth_code)
        credentials = flow.credentials

        token_path = "config/google_token.json"
        os.makedirs(os.path.dirname(token_path) or ".", exist_ok=True)
        with open(token_path, "w", encoding="utf-8") as f:
            f.write(credentials.to_json())

        print(f"   ✓ Tokens successfully saved to {token_path}")

        # Test Gmail Profile
        service = build("gmail", "v1", credentials=credentials, cache_discovery=False)
        profile = service.users().getProfile(userId="me").execute()
        user_email = profile.get("emailAddress")
        print(f"\n[SUCCESS] Connected Google Account: {user_email}")
        print(f"          Total Messages in Mailbox: {profile.get('messagesTotal')}")
        print("\nCondigence AI Agents are now fully connected to your Gmail & Google Sheets!")

    except Exception as e:
        print(f"\n[ERROR] Token exchange failed: {e}")
        if "redirect_uri_mismatch" in str(e):
            print("\nNOTE: Make sure the Redirect URI is registered in your Google Cloud Console:")
            print(f"      https://console.cloud.google.com/apis/credentials")
            print(f"      Add '{redirect_uri}' under 'Authorized redirect URIs'.")
        sys.exit(1)


if __name__ == "__main__":
    main()

