import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

sender_email = "s6aidsminiproject@gmail.com"
sender_password = "lfis audy vult qrhu"

msg = MIMEMultipart()
msg["From"] = sender_email
msg["To"] = sender_email
msg["Subject"] = "Test"
msg.attach(MIMEText("Test", "plain"))

try:
    server = smtplib.SMTP_SSL("smtp.gmail.com", 465)
    server.login(sender_email, sender_password)
    server.sendmail(sender_email, sender_email, msg.as_string())
    server.quit()
    print("Success")
except Exception as e:
    print("Error:", e)
