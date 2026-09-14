import os
import io
import uuid
import qrcode
from django.conf import settings
from django.core.files.base import ContentFile
from django.utils import timezone
from reportlab.lib.pagesizes import landscape, A4
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.utils import ImageReader


def generate_qr_code_image_bytes(verification_url):
    """Generate high-resolution PNG bytes for a QR code."""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=6,
        border=1,
    )
    qr.add_data(verification_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    buffer.seek(0)
    return buffer.getvalue()


def render_reportlab_certificate_pdf(certificate, request=None):
    """
    Renders the exact official Nexivo Technology certificate design
    provided in the reference specification.
    Output size: A4 Landscape (841.89 x 595.27 points).
    """
    w, h = landscape(A4)
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=(w, h))

    # Color Palette matching reference certificate
    dark_green = colors.HexColor('#07241e')    # Outer dark teal-forest green
    gold = colors.HexColor('#c69c58')          # Metallic gold border
    cream_bg = colors.HexColor('#faf9f6')      # Certificate paper background
    charcoal = colors.HexColor('#0f172a')      # Main headings
    slate_dark = colors.HexColor('#334155')    # Body text
    slate_light = colors.HexColor('#64748b')   # Captions & subtitles
    nexivo_blue = colors.HexColor('#0284c7')   # Brand highlight cyan-blue

    # 1. Outer Dark Forest Green Background
    c.setFillColor(dark_green)
    c.rect(0, 0, w, h, fill=True, stroke=False)

    # 2. Main Inner Certificate Paper Surface
    c.setFillColor(cream_bg)
    c.roundRect(22, 22, w - 44, h - 44, 4, fill=True, stroke=False)

    # 3. Double Gold Border with Stepped Indented Corners
    def draw_stepped_border(canvas_obj, inset, corner_size, stroke_width, color):
        canvas_obj.setStrokeColor(color)
        canvas_obj.setLineWidth(stroke_width)
        p = canvas_obj.beginPath()
        x1, y1 = inset, inset
        x2, y2 = w - inset, h - inset
        cs = corner_size

        # Bottom-left to bottom-right
        p.moveTo(x1 + cs, y1)
        p.lineTo(x2 - cs, y1)
        p.lineTo(x2 - cs, y1 + cs)
        p.lineTo(x2, y1 + cs)
        # Right edge
        p.lineTo(x2, y2 - cs)
        p.lineTo(x2 - cs, y2 - cs)
        p.lineTo(x2 - cs, y2)
        # Top edge
        p.lineTo(x1 + cs, y2)
        p.lineTo(x1 + cs, y2 - cs)
        p.lineTo(x1, y2 - cs)
        # Left edge
        p.lineTo(x1, y1 + cs)
        p.lineTo(x1 + cs, y1 + cs)
        p.close()
        canvas_obj.drawPath(p)

    draw_stepped_border(c, inset=38, corner_size=20, stroke_width=1.8, color=gold)
    draw_stepped_border(c, inset=44, corner_size=17, stroke_width=0.8, color=gold)

    # 4. Official Nexivo Logo at Top Center
    logo_path = os.path.join(settings.BASE_DIR, 'static', 'images', 'branding', 'nexivo_logo.jpg')
    if os.path.exists(logo_path):
        c.drawImage(logo_path, (w / 2) - 30, h - 110, width=60, height=60, preserveAspectRatio=True, mask='auto')

    # Brand Title & Tagline
    c.setFont('Helvetica-Bold', 11)
    c.setFillColor(charcoal)
    c.drawCentredString(w / 2, h - 124, 'N E X I V O   T E C H N O L O G Y')
    c.setFont('Helvetica-Bold', 7)
    c.setFillColor(slate_dark)
    c.drawCentredString(w / 2, h - 136, 'L E A R N   |   B U I L D   |   G R O W')

    # 5. Top-Right "SKILLS FOR A BETTER TOMORROW" Badge
    c.setStrokeColor(colors.HexColor('#cbd5e1'))
    c.setLineWidth(0.8)
    c.rect(w - 118, h - 90, 56, 40, stroke=True, fill=False)
    c.setFont('Helvetica-Bold', 6)
    c.setFillColor(slate_dark)
    c.drawCentredString(w - 90, h - 62, 'SKILLS')
    c.drawCentredString(w - 90, h - 70, 'FOR A')
    c.drawCentredString(w - 90, h - 78, 'BETTER')
    c.drawCentredString(w - 90, h - 86, 'TOMORROW')

    # 6. Certificate Title
    c.setFont('Times-Bold', 22)
    c.setFillColor(dark_green)
    if certificate.certificate_type == 'course_completion':
        c.drawCentredString(w / 2, h - 176, 'C E R T I F I C A T E   O F   C O M P L E T I O N')
    else:
        c.drawCentredString(w / 2, h - 176, 'C E R T I F I C A T E   O F   C O M P L E T I O N')

    # Subtitle
    c.setFont('Helvetica-Bold', 7.5)
    c.setFillColor(slate_dark)
    c.drawCentredString(w / 2, h - 196, 'T H I S   C E R T I F I C A T E   I S   P R O U D L Y   A W A R D E D   T O')

    # 7. Student Name in Bold Spaced Caps
    recipient_name = certificate.get_recipient_name().upper()
    spaced_name = "   ".join(list(recipient_name)) if len(recipient_name) < 22 else recipient_name
    c.setFont('Times-Bold', 25)
    c.setFillColor(charcoal)
    c.drawCentredString(w / 2, h - 238, spaced_name)

    # 8. Award Statement
    c.setFont('Helvetica', 10.5)
    c.setFillColor(slate_dark)
    if certificate.certificate_type == 'internship':
        c.drawCentredString(w / 2, h - 275, 'has successfully completed the Internship Program at')
    else:
        c.drawCentredString(w / 2, h - 275, 'has successfully completed the Professional Course at')

    c.setFont('Helvetica-Bold', 12)
    c.setFillColor(nexivo_blue)
    c.drawCentredString(w / 2, h - 294, 'Nexivo Technology')

    c.setFont('Helvetica', 9.5)
    c.setFillColor(slate_dark)
    c.drawCentredString(w / 2, h - 312, 'in recognition of their dedication, hard work and commitment to learning.')

    # 9. Track Domain & Duration
    c.setFont('Helvetica-Bold', 8)
    c.setFillColor(slate_light)
    track_label = 'I N T E R N S H I P   I N' if certificate.certificate_type == 'internship' else 'C O U R S E   I N'
    c.drawCentredString(w / 2, h - 336, track_label)

    c.setFont('Helvetica-Bold', 17)
    c.setFillColor(charcoal)
    c.drawCentredString(w / 2, h - 358, certificate.track_title or 'Web Development')

    c.setFont('Helvetica-Bold', 8)
    c.setFillColor(slate_dark)
    duration_str = certificate.duration_text if certificate.duration_text else "4 WEEKS"
    c.drawCentredString(w / 2, h - 378, f"DURATION: {duration_str.upper()}")

    # 10. Verification QR Code & Left Footer
    verification_url = certificate.get_verification_url(request)
    qr_bytes = generate_qr_code_image_bytes(verification_url)
    c.drawImage(ImageReader(io.BytesIO(qr_bytes)), 65, 115, width=50, height=50)

    issue_date_str = certificate.issue_date.strftime('%B %d, %Y').upper() if certificate.issue_date else timezone.now().strftime('%B %d, %Y').upper()
    c.setFont('Helvetica-Bold', 7.5)
    c.setFillColor(slate_dark)
    c.drawString(65, 96, f'Certificate issued on : {issue_date_str}')
    display_verify_url = f'naxivotechnology.com/verify?id={certificate.credential_id}'
    c.drawString(65, 84, f'Verify this certificate at: {display_verify_url}')

    # 11. Founder & CEO Signature (Right Footer)
    sig_path = os.path.join(settings.BASE_DIR, 'static', 'images', 'branding', 'founder_signature.png')
    if os.path.exists(sig_path):
        c.drawImage(sig_path, w - 210, 95, width=120, height=40, preserveAspectRatio=True, mask='auto')

    c.setStrokeColor(charcoal)
    c.setLineWidth(0.8)
    c.line(w - 215, 92, w - 75, 92)

    c.setFont('Helvetica-Bold', 8)
    c.setFillColor(charcoal)
    c.drawCentredString(w - 145, 80, 'M U K E S H   K U M A R')
    c.setFont('Helvetica-Bold', 6.5)
    c.setFillColor(slate_light)
    c.drawCentredString(w - 145, 71, 'FOUNDER & CEO')
    c.drawCentredString(w - 145, 62, 'N E X I V O   T E C H N O L O G Y')

    c.showPage()
    c.save()
    buffer.seek(0)
    return buffer.getvalue()


def generate_certificate_pdf(certificate, request=None, save_to_model=True):
    """
    Main PDF generation entrypoint.
    Tries WeasyPrint HTML/CSS generation; if unavailable (missing C-libraries on Windows),
    falls back cleanly to ReportLab high-fidelity vector generation.
    Saves binary output into certificate.pdf_file.
    """
    pdf_bytes = None

    # Attempt WeasyPrint if available
    try:
        from django.template.loader import render_to_string
        import weasyprint

        context = {
            'certificate': certificate,
            'recipient_name': certificate.get_recipient_name().upper(),
            'domain_name': certificate.track_title,
            'duration_text': certificate.duration_text,
            'issue_date_str': certificate.issue_date.strftime('%B %d, %Y').upper() if certificate.issue_date else timezone.now().strftime('%B %d, %Y').upper(),
            'verification_url': certificate.get_verification_url(request),
            'credential_id': certificate.credential_id,
        }
        html_string = render_to_string('certificates/certificate_pdf_template.html', context)
        html = weasyprint.HTML(string=html_string, base_url=str(settings.BASE_DIR))
        pdf_bytes = html.write_pdf()
    except (ImportError, OSError, Exception):
        # Graceful fallback to ReportLab
        pdf_bytes = render_reportlab_certificate_pdf(certificate, request=request)

    if save_to_model and pdf_bytes:
        filename = f"Certificate_{certificate.credential_id}.pdf"
        certificate.pdf_file.save(filename, ContentFile(pdf_bytes), save=True)

    return pdf_bytes
