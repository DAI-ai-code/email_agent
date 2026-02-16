import imaplib
import email
from email.header import decode_header
from bs4 import BeautifulSoup
import datetime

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
            # Search for all emails
            status, messages = self.mail.search(None, "ALL")
            if status != "OK":
                return []
            
            email_ids = messages[0].split()
            # Get the latest 'limit' emails
            latest_email_ids = email_ids[-limit:]
            latest_email_ids.reverse() # Show newest first

            emails = []
            for e_id in latest_email_ids:
                res, msg_data = self.mail.fetch(e_id, "(RFC822)")
                for response_part in msg_data:
                    if isinstance(response_part, tuple):
                        msg = email.message_from_bytes(response_part[1])
                        
                        # Decode subject
                        subject, encoding = decode_header(msg["Subject"])[0]
                        if isinstance(subject, bytes):
                            subject = subject.decode(encoding if encoding else "utf-8")
                        
                        # Decode sender
                        from_ = msg.get("From")
                        
                        # Date
                        date_ = msg.get("Date")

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
            
            email_data = {}
            attachments = []
            
            for response_part in msg_data:
                if isinstance(response_part, tuple):
                    msg = email.message_from_bytes(response_part[1])
                    
                    # Extract Body
                    body = ""
                    if msg.is_multipart():
                        for part in msg.walk():
                            content_type = part.get_content_type()
                            content_disposition = str(part.get("Content-Disposition"))

                            if "attachment" not in content_disposition:
                                if content_type == "text/plain":
                                    try:
                                        body += part.get_payload(decode=True).decode()
                                    except: pass
                                elif content_type == "text/html":
                                    try:
                                        html_body = part.get_payload(decode=True).decode()
                                        soup = BeautifulSoup(html_body, "html.parser")
                                        body += soup.get_text()
                                    except: pass
                            else:
                                # Extract Attachment
                                filename = part.get_filename()
                                if filename:
                                    file_data = part.get_payload(decode=True)
                                    attachments.append({
                                        "filename": filename,
                                        "content_type": content_type,
                                        "data": file_data
                                    })
                    else:
                        content_type = msg.get_content_type()
                        try:
                            if content_type == "text/plain":
                                body = msg.get_payload(decode=True).decode()
                            elif content_type == "text/html":
                                html_body = msg.get_payload(decode=True).decode()
                                soup = BeautifulSoup(html_body, "html.parser")
                                body = soup.get_text()
                        except: pass

            email_data["body"] = body.strip()
            email_data["attachments"] = attachments
            return email_data

        except Exception as e:
            print(f"Error getting email details: {e}")
            return None
