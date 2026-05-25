# utils.py

from django.template.loader import render_to_string
from django.http import HttpResponse
from weasyprint import HTML
import tempfile


def generate_pdf(template_path, context, filename="invoice.pdf", return_http_response=True):
    """
    Generates a PDF from a Django template and context data.
    
    Parameters:
        template_path (str): Path to the Django HTML template (e.g., "invoices/pdf_template.html").
        context (dict): Context data to render in the template.
        filename (str): Name of the PDF file.
        return_http_response (bool): Whether to return a downloadable HTTP response or just the PDF file content.
    
    Returns:
        HttpResponse or bytes: Either a downloadable PDF HTTP response or raw PDF bytes.
    """
    html_string = render_to_string(template_path, context)
    
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=True) as output:
        HTML(string=html_string).write_pdf(output.name)
        output.seek(0)
        pdf_data = output.read()
    
    if return_http_response:
        response = HttpResponse(pdf_data, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response
    else:
        return pdf_data
