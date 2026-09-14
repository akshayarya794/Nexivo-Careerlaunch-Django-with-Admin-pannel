import uuid
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404, HttpResponse
from django.contrib import messages
from django.db.models import Q
from .models import Certificate
from .services import generate_certificate_pdf


@login_required
def student_certificate_list(request):
    """
    PRD Section 9.9: Student Certificate Portal.
    Lists all certificates earned/issued to the student with download links
    and direct verification references.
    """
    user = request.user
    certificates = Certificate.objects.filter(student=user).order_by('-issue_date')

    return render(request, 'certificates/certificate_list.html', {
        'certificates': certificates,
    })


@login_required
def certificate_download(request, certificate_id):
    """
    PRD Section 9.9: Serves or streams stored Certificate PDF.
    Regenerates automatically if file is missing.
    """
    user = request.user

    # Allow lookup by UUID or credential_id
    certificate = None
    try:
        val = uuid.UUID(str(certificate_id))
        certificate = Certificate.objects.filter(certificate_id=val).first()
    except (ValueError, AttributeError):
        certificate = Certificate.objects.filter(credential_id__iexact=str(certificate_id)).first()

    if not certificate:
        raise Http404("Certificate not found.")

    # Access control: user must own the certificate or be staff
    if certificate.student != user and not (user.is_staff or user.is_superuser):
        messages.error(request, "You do not have authorization to download this certificate.")
        return redirect('certificates:student_list')

    # Ensure PDF exists on disk
    if not certificate.pdf_file or not certificate.pdf_file.storage.exists(certificate.pdf_file.name):
        generate_certificate_pdf(certificate, request=request)
        certificate.refresh_from_db()

    response = FileResponse(
        certificate.pdf_file.open('rb'),
        content_type='application/pdf'
    )
    filename = f"Nexivo-Certificate-{certificate.credential_id}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


def public_verify_certificate(request, certificate_id=None):
    """
    PRD Section 16/17: Public Certificate Verification Page (No login required).
    Displays certificate authenticity, student name, program track, issue date,
    and verified status. Accepts lookup by UUID or credential_id (e.g. NXV26WEB10248)
    via URL path or ?id= query param.
    """
    query_id = request.GET.get('id', '').strip()
    lookup_val = (certificate_id or query_id).strip()

    certificate = None
    is_valid = False

    if lookup_val:
        # Try UUID first
        try:
            val_uuid = uuid.UUID(lookup_val)
            certificate = Certificate.objects.filter(certificate_id=val_uuid).first()
        except (ValueError, AttributeError):
            pass

        # Try credential_id (case-insensitive e.g. NXV26WEB10248)
        if not certificate:
            certificate = Certificate.objects.filter(credential_id__iexact=lookup_val).first()

        if certificate and certificate.is_verified:
            is_valid = True

    context = {
        'lookup_id': lookup_val,
        'certificate': certificate,
        'is_valid': is_valid,
    }
    return render(request, 'certificates/verify_certificate.html', context)
