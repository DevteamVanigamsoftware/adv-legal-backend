import datetime
from django.shortcuts import render
from django.core.mail import send_mail
from django.conf import settings
from django.http import HttpResponse
from users.models import ExtendUser

# Create your views here.


def verify_email(request, email):
    print(email)
    user = ExtendUser.objects.get(email=email)
    expiration_time = datetime.datetime.now() + datetime.timedelta(hours=72)
    timestamp = expiration_time.timestamp()
    print("timestamp", timestamp)
    subject = 'Verify Your Email for Aavanam-Document-Viewer'
    verification_link = f'http://localhost:3005/auth/verify-email/{email}/{user.id}/{timestamp}/'  # Replace with your actual verification link
    button_text = 'Verify Email' 
    message = f"""
    <html>
    <body>
        <p>Hi <b>{user.username}</b>,</p>
        <p>We just need to verify your email address before you can access Aavanam-Document-Viewer.</p>
        <p>
            <a href="{verification_link}" style="background-color: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px; font-weight: bold;">
                {button_text}
            </a>
        </p>
        <p>Thanks,</p> 
        <p>The Aavanam-Document-Viewer team</p>
    </body>
    </html>
"""
    from_email = settings.DEFAULT_FROM_EMAIL
    recipient_list = [email]
    
    send_mail(subject, '', from_email, recipient_list, html_message=message)
    return HttpResponse("ok")