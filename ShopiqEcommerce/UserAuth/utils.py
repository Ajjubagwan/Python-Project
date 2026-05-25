from django.core.mail import EmailMultiAlternatives
from django.utils.html import strip_tags
from .logger import user_logger
from django.shortcuts import render, redirect
from django.http import HttpResponseForbidden
from django.contrib import messages


def send_email(subject, html_content, recipient_list, pdf_file=None, file_name='order_confirmation.pdf'):
    """
    Method to send the email in the application
    """
    try:
        text_content = strip_tags(html_content)  # Strip the HTML to get the plain text message
        email = EmailMultiAlternatives(
            subject, text_content, 'developer.ajaychetu@gmail.com', recipient_list
        )
        email.attach_alternative(html_content, "text/html")
        
        if pdf_file:
            print('pdf file: ',pdf_file)
            # Attach the PDF file with a dynamic name
            email.attach(file_name, pdf_file.getvalue(), 'application/pdf')

        email.send()
        return True
    except Exception as e:
        user_logger.error(f"An exception occurred while sending email: {str(e)}")
        return False
