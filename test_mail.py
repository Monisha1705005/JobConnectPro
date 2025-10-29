from flask import Flask
from flask_mailman import Mail, EmailMessage

app = Flask(__name__)

app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'anushasacharya2005@gmail.com'  # your email
app.config['MAIL_PASSWORD'] = 'jzaw vsmr dfor ptci'  # 16-char app password

mail = Mail(app)

with app.app_context():
    try:
        msg = EmailMessage(
            subject="Test OTP",
            body="Your OTP is 123456",
            from_email=app.config['MAIL_USERNAME'],
            to=['YOUR_OTHER_EMAIL@gmail.com']  # test recipient
        )
        msg.send()
        print("✅ Email sent successfully!")
    except Exception as e:
        print("❌ Error:", e)
