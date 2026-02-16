import imaplib
import email
from email.header import decode_header
from bs4 import BeautifulSoup
import base64


def decode_mime_header(header):
    """Safely decode MIME-encoded email headers."""
    if not header:
        return ""
    decoded_parts = decode_header(header)
    result = ""
    for part, encoding in decoded_parts:
        if isinstance(part, bytes):
            result += part.decode(encoding or "utf-8", errors="ignore")
        else:
            result += part
    return result


class EmailClient:
    def __init__(self, email_user, email_pass, imap_server):
        self.email_user = email_user
        self.email_pass = email_pass
        self.imap_server = imap_server
        self.mail = None

    def connect(self):
        try:
            self.mail = imaplib.IMAP4_SSL(self.imap_server)
            self.mail.login(self.email_user, self.email_pass)
            return True, "Connected successfully"
        except Exception as e:
            return False, str(e)

    def disconnect(self):
        if self.mail:
            try:
                self.mail.logout()
            except:
                pass

    def fetch_emails(self, limit=10):
        if not self.mail:
            return []

        try:
            self.mail.select("inbox")
            status, messages = self.mail.search(None, "ALL")
            if status != "OK":
                return []

            email_ids = messages[0].split()
            latest_email_ids = email_ids[-limit:]
            latest_email_ids.reverse()

            emails = []
            for e_id in latest_email_ids:
                res, msg_data = self.mail.fetch(e_id, "(RFC822)")
                for response_part in msg_data:
                    if isinstance(response_part, tuple):
                        msg = email.message_from_bytes(response_part[1])

                        subject = decode_mime_header(msg.get("Subject"))
                        from_ = decode_mime_header(msg.get("From"))
                        date_ = msg.get("Date", "")

                        emails.append({
                            "id": e_id.decode(),
                            "subject": subject,
                            "from": from_,
                            "date": date_
                        })
            return emails

        except Exception as e:
            print(f"Error fetching emails: {e}")
            return []

    def get_email_details(self, email_id):
        if not self.mail:
            return None

        try:
            self.mail.select("inbox")
            res, msg_data = self.mail.fetch(email_id.encode(), "(RFC822)")

            body = ""
            attachments = []

            for response_part in msg_data:
                if not isinstance(response_part, tuple):
                    continue

                msg = email.message_from_bytes(response_part[1])

                if msg.is_multipart():
                    for part in msg.walk():
                        content_type = part.get_content_type()
                        content_disposition = str(part.get("Content-Disposition", ""))

                        # ---------- BODY ----------
                        if "attachment" not in content_disposition.lower():
                            payload = part.get_payload(decode=True)
                            if not payload:
                                continue

                            charset = part.get_content_charset() or "utf-8"

                            if content_type == "text/plain":
                                body += payload.decode(charset, errors="ignore")

                            elif content_type == "text/html":
                                html = payload.decode(charset, errors="ignore")
                                soup = BeautifulSoup(html, "html.parser")
                                body += soup.get_text(separator="\n")

                        # ---------- ATTACHMENTS ----------
                        else:
                            filename = part.get_filename()
                            if filename:
                                file_data = part.get_payload(decode=True)
                                encoded_data = base64.b64encode(file_data).decode("ascii")

                                attachments.append({
                                    "filename": decode_mime_header(filename),
                                    "content_type": content_type,
                                    "data": encoded_data
                                })

                else:
                    payload = msg.get_payload(decode=True)
                    if payload:
                        charset = msg.get_content_charset() or "utf-8"

                        if msg.get_content_type() == "text/plain":
                            body = payload.decode(charset, errors="ignore")

                        elif msg.get_content_type() == "text/html":
                            html = payload.decode(charset, errors="ignore")
                            soup = BeautifulSoup(html, "html.parser")
                            body = soup.get_text(separator="\n")

            return {
                "body": body.strip(),
                "attachments": attachments
            }

        except Exception as e:
            print(f"Error getting email details: {e}")
            return None
