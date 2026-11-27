"""
24/7 Background Scheduler & Watchdog Service (EVT-02)
Periodically polls connected Gmail inbox for new client requirements,
maintains watchdog heartbeats, and surfaces operational alerts.
"""
import asyncio
import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from app.integrations.google.google_client import google_client
from app.services.inbound_service import inbound_service

logger = logging.getLogger("condigence.services.scheduler")


class SchedulerService:
    def __init__(self, poll_interval_seconds: int = 120):
        self.poll_interval_seconds = poll_interval_seconds
        self._task: Optional[asyncio.Task] = None
        self._running = False
        self.last_heartbeat: Optional[str] = None
        self.last_gmail_sync: Optional[str] = None
        self.total_cycles: int = 0
        self.emails_processed: int = 0

    async def start(self):
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._run_loop())
        logger.info(f"24/7 Watchdog & Gmail Sync Scheduler started (interval={self.poll_interval_seconds}s).")

    async def stop(self):
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
        logger.info("24/7 Watchdog Scheduler stopped cleanly.")

    async def _run_loop(self):
        # Short initial delay so server startup finishes first
        await asyncio.sleep(5)
        while self._running:
            try:
                await self.run_cycle()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Scheduler cycle error: {e}")
            await asyncio.sleep(self.poll_interval_seconds)

    async def run_cycle(self):
        self.total_cycles += 1
        now_iso = datetime.now(timezone.utc).isoformat()
        self.last_heartbeat = now_iso

        # Restore Google token from MongoDB Atlas if local file vanished on container restart
        await google_client.restore_token_from_db()

        if google_client.is_connected():
            try:
                unread = google_client.fetch_unread_emails(max_results=5)
                if unread:
                    logger.info(f"[SCHEDULER] Found {len(unread)} unread Gmail inquiry email(s). Dispatching agents...")
                    for email in unread:
                        msg_id = email["id"]
                        await inbound_service.process_inbound_inquiry(
                            source="gmail",
                            sender_email=email["sender_email"],
                            sender_name=email["sender_name"],
                            requirement=f"Subject: {email['subject']}\n\n{email['body'] or email['snippet']}",
                            raw_message_id=msg_id,
                            auto_run_agents=True
                        )
                        google_client.mark_email_as_read(msg_id)
                        self.emails_processed += 1
                self.last_gmail_sync = now_iso
            except Exception as e:
                logger.warning(f"[SCHEDULER] Gmail background poll skipped/failed: {e}")

    def get_status(self) -> Dict[str, Any]:
        return {
            "running": self._running,
            "poll_interval_seconds": self.poll_interval_seconds,
            "total_cycles": self.total_cycles,
            "emails_processed": self.emails_processed,
            "last_heartbeat": self.last_heartbeat,
            "last_gmail_sync": self.last_gmail_sync,
            "gmail_connected": google_client.is_connected(),
        }


scheduler_service = SchedulerService(poll_interval_seconds=120)
