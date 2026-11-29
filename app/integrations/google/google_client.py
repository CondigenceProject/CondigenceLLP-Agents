"""
Google Workspace Integration Client (Gmail API & Google Sheets API)
Handles OAuth 2.0 authentication, token refresh, reading unread client emails,
sending approved emails, and reading responses from Google Sheets.
"""
import os
import io
import json
import base64
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime, timezone

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from app.config import settings

logger = logging.getLogger("condigence.integrations.google")

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/spreadsheets.readonly",
    "https://www.googleapis.com/auth/userinfo.email"
]


class GoogleClient:
    def __init__(self):
        self._credentials: Optional[Credentials] = None
        self._gmail_service = None
        self._sheets_service = None
        self._connected_email: Optional[str] = None

    def _get_credentials_path(self) -> str:
        """Finds credentials file path from env, local config, or GOOGLE_CREDENTIALS_JSON env var."""
        if settings.GMAIL_CREDENTIALS_JSON_PATH and os.path.exists(settings.GMAIL_CREDENTIALS_JSON_PATH):
            return settings.GMAIL_CREDENTIALS_JSON_PATH
        local_path = os.path.join("config", "google_credentials.json")
        if os.path.exists(local_path):
            return local_path
        if getattr(settings, "GOOGLE_CREDENTIALS_JSON", None):
            try:
                os.makedirs("config", exist_ok=True)
                with open(local_path, "w", encoding="utf-8") as f:
                    f.write(settings.GOOGLE_CREDENTIALS_JSON)
                return local_path
            except Exception as e:
                logger.warning(f"Failed to materialize GOOGLE_CREDENTIALS_JSON: {e}")
        return ""

    def _schedule_token_persist(self, token_json: str):
        """Persists OAuth token JSON asynchronously to MongoDB Atlas so it survives container restarts."""
        try:
            import asyncio
            from app.core.db import db_manager
            db = db_manager.get_database()
            if db is not None:
                loop = asyncio.get_running_loop()

                async def _save():
                    try:
                        await db.integrations_tokens.replace_one(
                            {"_id": "google_workspace"},
                            {"_id": "google_workspace", "token_json": token_json, "updated_at": datetime.now(timezone.utc)},
                            upsert=True,
                        )
                    except Exception as inner_e:
                        logger.warning(f"MongoDB Google token persist failed: {inner_e}")

                loop.create_task(_save())
        except Exception:
            pass

    async def restore_token_from_db(self) -> bool:
        """Restores config/google_token.json from MongoDB Atlas if missing on ephemeral cloud disk."""
        token_path = self._get_token_path()
        if os.path.exists(token_path):
            return True
        try:
            from app.core.db import db_manager
            db = db_manager.get_database()
            if db is not None:
                doc = await db.integrations_tokens.find_one({"_id": "google_workspace"})
                if doc and doc.get("token_json"):
                    os.makedirs(os.path.dirname(token_path) or ".", exist_ok=True)
                    with open(token_path, "w", encoding="utf-8") as f:
                        f.write(doc["token_json"])
                    logger.info("Restored Google Workspace OAuth token from MongoDB Atlas.")
                    return True
        except Exception as e:
            logger.warning(f"Failed to restore Google token from MongoDB: {e}")
        return False

    def _get_token_path(self) -> str:
        """Returns path to the saved user OAuth token."""
        return settings.GOOGLE_TOKEN_JSON_PATH or os.path.join("config", "google_token.json")

    def has_client_credentials(self) -> bool:
        """Checks if client_secrets.json exists."""
        return bool(self._get_credentials_path())

    def get_auth_url(self, redirect_uri: Optional[str] = None) -> Dict[str, str]:
        """
        Builds Google OAuth consent URL.
        """
        creds_path = self._get_credentials_path()
        if not creds_path:
            raise FileNotFoundError("Google client credentials JSON not found in config/ or env.")

        uri = redirect_uri or settings.GOOGLE_REDIRECT_URI
        flow = Flow.from_client_secrets_file(
            creds_path,
            scopes=SCOPES,
            redirect_uri=uri
        )
        auth_url, state = flow.authorization_url(
            access_type="offline",
            include_granted_scopes="true",
            prompt="consent"
        )
        return {"auth_url": auth_url, "state": state, "redirect_uri": uri}

    def exchange_code(self, code: str, redirect_uri: Optional[str] = None) -> Dict[str, Any]:
        """
        Exchanges authorization code for access & refresh tokens, saves token.json,
        and retrieves connected user's email.
        """
        creds_path = self._get_credentials_path()
        if not creds_path:
            raise FileNotFoundError("Google client credentials JSON not found.")

        uri = redirect_uri or settings.GOOGLE_REDIRECT_URI
        flow = Flow.from_client_secrets_file(
            creds_path,
            scopes=SCOPES,
            redirect_uri=uri
        )
        flow.fetch_token(code=code)
        credentials = flow.credentials

        token_path = self._get_token_path()
        os.makedirs(os.path.dirname(token_path) or ".", exist_ok=True)
        token_json = credentials.to_json()
        with open(token_path, "w", encoding="utf-8") as f:
            f.write(token_json)
        self._schedule_token_persist(token_json)

        self._credentials = credentials
        self._gmail_service = None
        self._sheets_service = None

        user_email = self.get_profile_email()
        logger.info(f"Google Workspace connected successfully for account: {user_email}")
        return {"status": "CONNECTED", "email": user_email}

    def load_credentials(self) -> Optional[Credentials]:
        """Loads and refreshes OAuth tokens from disk if present."""
        token_path = self._get_token_path()
        creds = None

        if os.path.exists(token_path):
            try:
                creds = Credentials.from_authorized_user_file(token_path, SCOPES)
            except Exception as e:
                logger.warning(f"Error loading {token_path}: {e}")

        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                token_json = creds.to_json()
                with open(token_path, "w", encoding="utf-8") as f:
                    f.write(token_json)
                self._schedule_token_persist(token_json)
                logger.info("Refreshed Google OAuth access token successfully.")
            except Exception as e:
                logger.error(f"Failed to refresh Google OAuth token: {e}")
                creds = None

        self._credentials = creds
        return creds

    def is_connected(self) -> bool:
        """Returns True if valid authenticated Google credentials are available."""
        creds = self.load_credentials()
        return creds is not None and creds.valid

    def get_gmail_service(self):
        """Builds Gmail v1 service."""
        if not self._gmail_service:
            creds = self.load_credentials()
            if not creds or not creds.valid:
                return None
            self._gmail_service = build("gmail", "v1", credentials=creds, cache_discovery=False)
        return self._gmail_service

    def get_sheets_service(self):
        """Builds Sheets v4 service."""
        if not self._sheets_service:
            creds = self.load_credentials()
            if not creds or not creds.valid:
                return None
            self._sheets_service = build("sheets", "v4", credentials=creds, cache_discovery=False)
        return self._sheets_service

    def get_profile_email(self) -> str:
        """Fetches connected Google account email."""
        if self._connected_email:
            return self._connected_email
        service = self.get_gmail_service()
        if not service:
            return ""
        try:
            profile = service.users().getProfile(userId="me").execute()
            self._connected_email = profile.get("emailAddress", "")
            return self._connected_email
        except Exception as e:
            logger.error(f"Failed to get Gmail profile: {e}")
            return ""

    def get_status(self) -> Dict[str, Any]:
        """Returns current connection health and details."""
        has_client = self.has_client_credentials()
        connected = self.is_connected()
        email = self.get_profile_email() if connected else None

        return {
            "has_credentials_file": has_client,
            "connected": connected,
            "account_email": email,
            "scopes": SCOPES if connected else [],
            "credentials_file": os.path.basename(self._get_credentials_path()) if has_client else None
        }

    def fetch_unread_emails(self, max_results: int = 10) -> List[Dict[str, Any]]:
        """
        Fetches unread emails from Gmail inbox.
        """
        service = self.get_gmail_service()
        if not service:
            logger.warning("Gmail service not available. Please connect Google account.")
            return []

        try:
            results = service.users().messages().list(
                userId="me",
                q="is:unread label:INBOX",
                maxResults=max_results
            ).execute()

            messages = results.get("messages", [])
            emails = []

            for msg_meta in messages:
                msg_id = msg_meta["id"]
                msg = service.users().messages().get(userId="me", id=msg_id, format="full").execute()
                
                headers = {h["name"].lower(): h["value"] for h in msg.get("payload", {}).get("headers", [])}
                sender = headers.get("from", "")
                subject = headers.get("subject", "No Subject")
                date_str = headers.get("date", "")
                snippet = msg.get("snippet", "")

                # Extract plain text body + safe lightweight attachment text (docx/xlsx/csv/txt <= 2MB)
                body_text = snippet
                attachment_extracts: List[str] = []
                payload = msg.get("payload", {})
                parts = payload.get("parts", [])
                if parts:
                    for part in parts:
                        mime = part.get("mimeType", "")
                        filename = part.get("filename", "")
                        p_body = part.get("body", {})
                        if mime == "text/plain" and not filename and "data" in p_body:
                            body_text = base64.urlsafe_b64decode(p_body["data"]).decode("utf-8", errors="ignore")
                        elif filename and filename.lower().endswith((".txt", ".csv", ".docx", ".xlsx")):
                            att_id = p_body.get("attachmentId")
                            att_size = int(p_body.get("size", 0))
                            if att_id and att_size <= 2_000_000:
                                try:
                                    att_obj = service.users().messages().attachments().get(
                                        userId="me", messageId=msg_id, id=att_id
                                    ).execute()
                                    raw_bytes = base64.urlsafe_b64decode(att_obj.get("data", ""))
                                    parsed_att = self._extract_attachment_text(filename, raw_bytes)
                                    if parsed_att:
                                        attachment_extracts.append(f"[Attachment: {filename}]\n{parsed_att}")
                                except Exception as att_err:
                                    logger.warning(f"Failed parsing attachment {filename}: {att_err}")
                elif "data" in payload.get("body", {}):
                    body_text = base64.urlsafe_b64decode(payload["body"]["data"]).decode("utf-8", errors="ignore")

                if attachment_extracts:
                    body_text = f"{body_text.strip()}\n\n" + "\n\n".join(attachment_extracts)

                # Parse email address from 'Sender Name <email@domain.com>'
                clean_email = sender
                clean_name = sender
                if "<" in sender and ">" in sender:
                    clean_name = sender.split("<")[0].strip().strip('"')
                    clean_email = sender.split("<")[1].split(">")[0].strip()

                emails.append({
                    "id": msg_id,
                    "thread_id": msg.get("threadId"),
                    "sender_name": clean_name or clean_email,
                    "sender_email": clean_email.lower(),
                    "subject": subject,
                    "date": date_str,
                    "snippet": snippet,
                    "body": body_text.strip()
                })

            return emails

        except Exception as e:
            logger.error(f"Error fetching unread emails from Gmail: {e}")
            return []

    def mark_email_as_read(self, message_id: str) -> bool:
        """Removes the UNREAD label from a message."""
        service = self.get_gmail_service()
        if not service:
            return False
        try:
            service.users().messages().modify(
                userId="me",
                id=message_id,
                body={"removeLabelIds": ["UNREAD"]}
            ).execute()
            return True
        except Exception as e:
            logger.error(f"Failed to mark email {message_id} as read: {e}")
            return False

    def _extract_attachment_text(self, filename: str, raw_bytes: bytes) -> str:
        """Safely extracts text from inbound .txt, .csv, .docx, or .xlsx email attachments."""
        fn = filename.lower()
        try:
            if fn.endswith((".txt", ".csv")):
                return raw_bytes.decode("utf-8", errors="ignore")[:3000]
            if fn.endswith(".docx"):
                from docx import Document as DocxDoc
                doc = DocxDoc(io.BytesIO(raw_bytes))
                return "\n".join([p.text for p in doc.paragraphs if p.text.strip()])[:3000]
            if fn.endswith(".xlsx"):
                from openpyxl import load_workbook
                wb = load_workbook(io.BytesIO(raw_bytes), read_only=True, data_only=True)
                ws = wb.active
                lines = []
                for idx, row in enumerate(ws.iter_rows(values_only=True)):
                    if idx >= 40:
                        break
                    lines.append(" | ".join([str(c or "") for c in row]))
                return "\n".join(lines)[:3000]
        except Exception as e:
            logger.warning(f"Attachment text parse failed ({filename}): {e}")
        return ""

    def send_email(
        self,
        to_email: str,
        subject: str,
        body: str,
        attachments: Optional[List[Tuple[bytes, str, str]]] = None,
    ) -> Dict[str, Any]:
        """
        Sends an email using the authorized Gmail account, optionally attaching
        multi-format deliverables (PDF, DOCX, XLSX, ODS, PNG) up to 25 MB total.
        attachments: list of (file_bytes, mime_type, filename)
        """
        service = self.get_gmail_service()
        if not service:
            logger.warning(f"[MOCK FALLBACK] Gmail not connected. Mocking send to {to_email}: '{subject}' (attachments={len(attachments or [])})")
            return {
                "status": "MOCK_SENT",
                "message_id": f"mock_gmail_{int(datetime.now().timestamp())}",
                "to": to_email,
                "attachments_count": len(attachments or []),
            }

        try:
            if attachments:
                message = MIMEMultipart()
                message["to"] = to_email
                message["subject"] = subject
                message.attach(MIMEText(body, "plain", "utf-8"))
                total_size = 0
                for file_bytes, mime_type, filename in attachments:
                    if not file_bytes or total_size + len(file_bytes) > 22_000_000:
                        continue
                    total_size += len(file_bytes)
                    maintype, subtype = mime_type.split("/", 1) if "/" in mime_type else ("application", "octet-stream")
                    part = MIMEBase(maintype, subtype)
                    part.set_payload(file_bytes)
                    encoders.encode_base64(part)
                    part.add_header("Content-Disposition", f'attachment; filename="{filename}"')
                    message.attach(part)
            else:
                message = MIMEText(body, "plain", "utf-8")
                message["to"] = to_email
                message["subject"] = subject

            raw = base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")

            sent_msg = service.users().messages().send(
                userId="me",
                body={"raw": raw}
            ).execute()

            logger.info(f"Successfully sent live email via Gmail to {to_email} (Msg ID: {sent_msg.get('id')}, attachments={len(attachments or [])})")
            return {
                "status": "SENT",
                "message_id": sent_msg.get("id"),
                "to": to_email,
                "attachments_count": len(attachments or []),
            }

        except HttpError as error:
            logger.error(f"Gmail API error sending email to {to_email}: {error}")
            raise error

    def fetch_sheet_rows(self, spreadsheet_id: str, range_name: str = "A2:Z") -> List[List[Any]]:
        """
        Fetches rows from a Google Sheet (e.g., filled out via Google Form).
        """
        service = self.get_sheets_service()
        if not service:
            logger.warning("Sheets service not available. Please connect Google account.")
            return []

        try:
            sheet = service.spreadsheets()
            result = sheet.values().get(spreadsheetId=spreadsheet_id, range=range_name).execute()
            rows = result.get("values", [])
            return rows
        except Exception as e:
            logger.error(f"Error fetching rows from Google Sheet {spreadsheet_id}: {e}")
            return []

    def disconnect(self):
        """Clears saved OAuth tokens."""
        token_path = self._get_token_path()
        if os.path.exists(token_path):
            try:
                os.remove(token_path)
            except Exception as e:
                logger.warning(f"Error removing {token_path}: {e}")
        self._credentials = None
        self._gmail_service = None
        self._sheets_service = None
        self._connected_email = None


google_client = GoogleClient()

