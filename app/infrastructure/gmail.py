from __future__ import annotations

import email
import imaplib
import re
from dataclasses import dataclass
from email.header import decode_header, make_header
from email.message import Message
from email.utils import parseaddr
from html import unescape


@dataclass(frozen=True)
class GmailMessage:
    uid: str
    message_id: str
    sender_email: str
    sender_name: str | None
    subject: str
    body: str
    company: str | None


class GmailImapClient:
    PERSONAL_EMAIL_DOMAINS = {
        "aol.com",
        "gmail.com",
        "hotmail.com",
        "icloud.com",
        "live.com",
        "outlook.com",
        "proton.me",
        "protonmail.com",
        "yahoo.com",
    }

    def __init__(
        self,
        *,
        host: str,
        port: int,
        username: str,
        password: str,
        mailbox: str = "INBOX",
    ) -> None:
        self._host = host
        self._port = port
        self._username = username
        self._password = password
        self._mailbox = mailbox

    def fetch_unread_messages(self) -> list[GmailMessage]:
        client = self._connect()
        try:
            client.select(self._mailbox)
            _, data = client.uid("search", None, "UNSEEN")
            unread_uids = data[0].decode().split()

            messages: list[GmailMessage] = []
            for uid in unread_uids:
                _, message_data = client.uid("fetch", uid, "(RFC822)")
                raw_message = self._extract_raw_message(message_data)
                if raw_message is None:
                    continue

                parsed_message = email.message_from_bytes(raw_message)
                messages.append(self._parse_message(uid=uid, message=parsed_message))

            return messages
        finally:
            client.logout()

    def mark_as_seen(self, uid: str) -> None:
        client = self._connect()
        try:
            client.select(self._mailbox)
            client.uid("store", uid, "+FLAGS", "(\\Seen)")
        finally:
            client.logout()

    def _connect(self) -> imaplib.IMAP4_SSL:
        client = imaplib.IMAP4_SSL(self._host, self._port)
        client.login(self._username, self._password)
        return client

    def _extract_raw_message(self, message_data: list[object]) -> bytes | None:
        for item in message_data:
            if isinstance(item, tuple) and len(item) > 1 and isinstance(item[1], bytes):
                return item[1]
        return None

    def _parse_message(self, *, uid: str, message: Message) -> GmailMessage:
        sender_name, sender_email = parseaddr(message.get("From", ""))
        sender_email = sender_email.strip().lower()
        subject = self._decode_header_value(message.get("Subject", ""))
        body = self._extract_body(message)
        message_id = message.get("Message-ID", "").strip() or f"imap-uid:{uid}"
        company = self._detect_company(sender_email)

        return GmailMessage(
            uid=uid,
            message_id=message_id,
            sender_email=sender_email,
            sender_name=sender_name.strip() or None,
            subject=subject.strip(),
            body=body.strip(),
            company=company,
        )

    def _decode_header_value(self, value: str) -> str:
        if not value:
            return ""

        return str(make_header(decode_header(value)))

    def _extract_body(self, message: Message) -> str:
        text_parts: list[str] = []
        html_parts: list[str] = []

        if message.is_multipart():
            for part in message.walk():
                content_disposition = str(part.get("Content-Disposition", ""))
                if "attachment" in content_disposition.lower():
                    continue

                content_type = part.get_content_type()
                payload = part.get_payload(decode=True)
                if payload is None:
                    continue

                charset = part.get_content_charset() or "utf-8"
                decoded_payload = payload.decode(charset, errors="ignore")

                if content_type == "text/plain":
                    text_parts.append(decoded_payload)
                elif content_type == "text/html":
                    html_parts.append(decoded_payload)
        else:
            payload = message.get_payload(decode=True)
            if payload is not None:
                charset = message.get_content_charset() or "utf-8"
                decoded_payload = payload.decode(charset, errors="ignore")
                if message.get_content_type() == "text/html":
                    html_parts.append(decoded_payload)
                else:
                    text_parts.append(decoded_payload)

        if text_parts:
            return "\n".join(part.strip() for part in text_parts if part.strip())

        if html_parts:
            return "\n".join(self._html_to_text(part) for part in html_parts if part.strip())

        return ""

    def _html_to_text(self, value: str) -> str:
        without_tags = re.sub(r"<[^>]+>", " ", value)
        normalized = re.sub(r"\s+", " ", unescape(without_tags))
        return normalized.strip()

    def _detect_company(self, sender_email: str) -> str | None:
        _, separator, domain = sender_email.partition("@")
        if not separator or not domain or domain in self.PERSONAL_EMAIL_DOMAINS:
            return None

        company_label = domain.split(".", 1)[0]
        normalized = re.sub(r"[-_]+", " ", company_label).strip()
        return normalized.title() if normalized else None
