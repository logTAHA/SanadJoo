import os
from django.core.exceptions import ValidationError

def validate_file_extension(value):
    """
    Validator to check if the uploaded file is a .pdf or .docx
    """
    ext = os.path.splitext(value.name)[1]  # Get file extension
    valid_extensions = ['.pdf', '.docx']
    if not ext.lower() in valid_extensions:
        raise ValidationError('Unsupported file extension. Allowed extensions are: .pdf, .docx')
