import hashlib, smtplib, sys, os, datetime
from email.mime.text import MIMEText
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.utils import timezone
from django.contrib import messages
from django.http import HttpResponse
from django.views.decorators.clickjacking import xframe_options_exempt

from .models import (Authority, Company, Student, Certificate,
                     AccessRequest, VerificationLog,
                     compute_file_hash, compute_data_hash)
from .qr_utils import generate_qr_svg, generate_cert_qr_data, make_cert_qr, get_cert_url

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'blockchain'))

try:
    from blockchain_utils import (
        hash_certificate_file, store_on_blockchain,
        verify_on_blockchain, get_blockchain_status, is_ganache_running,
    )
    BLOCKCHAIN_AVAILABLE = True
except ImportError:
    BLOCKCHAIN_AVAILABLE = False

def hash_password(raw): return hashlib.sha256(raw.encode()).hexdigest()

def send_email_notification(to_email, subject, body):
    try:
        from django.conf import settings
        msg = MIMEText(body)
        msg['Subject'] = subject
        msg['From'] = settings.EMAIL_HOST_USER
        msg['To']   = to_email
        with smtplib.SMTP(settings.EMAIL_HOST, settings.EMAIL_PORT) as s:
            s.starttls()
            s.login(settings.EMAIL_HOST_USER, settings.EMAIL_HOST_PASSWORD)
            s.sendmail(settings.EMAIL_HOST_USER, to_email, msg.as_string())
    except Exception:
        pass

# ── HOME ─────────────────────────────────────────────
def home(request):
    return render(request, 'certificates/index.html')

# ── AUTHORITY ────────────────────────────────────────
def authority_signup(request):
    if request.method == 'POST':
        name     = request.POST.get('name','').strip()
        email    = request.POST.get('email','').strip()
        password = request.POST.get('password','').strip()
        if not all([name, email, password]):
            messages.error(request, 'All fields are required.')
            return render(request, 'certificates/authority_signup.html')
        if Authority.objects.filter(name=name).exists():
            messages.error(request, 'Authority name already registered.')
            return render(request, 'certificates/authority_signup.html')
        Authority.objects.create(name=name, email=email, password=hash_password(password))
        messages.success(request, 'Signup successful! Please login.')
        return redirect('authority_login')
    return render(request, 'certificates/authority_signup.html')

def authority_login(request):
    if request.method == 'POST':
        name     = request.POST.get('name','').strip()
        password = request.POST.get('password','').strip()
        try:
            auth = Authority.objects.get(name=name, password=hash_password(password))
            request.session['authority_id']   = auth.id
            request.session['authority_name'] = auth.name
            return redirect('authority_dashboard')
        except Authority.DoesNotExist:
            messages.error(request, 'Invalid credentials. Please signup first.')
    return render(request, 'certificates/authority_login.html')

def authority_dashboard(request):
    if not request.session.get('authority_id'):
        return redirect('authority_login')
    bc_status = get_blockchain_status() if BLOCKCHAIN_AVAILABLE else {'connected': False}
    return render(request, 'certificates/authority_dashboard.html', {
        'authority_name': request.session.get('authority_name'),
        'blockchain_status': bc_status,
    })

def upload_certificate(request):
    if not request.session.get('authority_id'):
        return redirect('authority_login')
    if request.method == 'POST':
        student_id = request.POST.get('student_id','').strip()
        course     = request.POST.get('course','').strip()
        grade      = request.POST.get('grade','').strip()
        year       = request.POST.get('year','').strip()
        cert_file  = request.FILES.get('certificate_file')
        if not all([student_id, course, year]):
            messages.error(request, 'Student ID, Course and Year are required.')
            return render(request, 'certificates/upload_certificate.html')
        try:
            student = Student.objects.get(student_id=student_id)
        except Student.DoesNotExist:
            messages.error(request, f'No student found with ID "{student_id}". Student must register first.')
            return render(request, 'certificates/upload_certificate.html')
        authority = Authority.objects.get(id=request.session['authority_id'])
        cert = Certificate(student=student, authority=authority, course=course, grade=grade, year=year)
        if cert_file:
            file_hash = compute_file_hash(cert_file)
            # ── Duplicate certificate check ──
            if Certificate.objects.filter(blockchain_hash=file_hash).exists():
                messages.warning(request, f'This certificate file has already been uploaded before. Duplicate certificates are not allowed.')
                return render(request, 'certificates/upload_certificate.html')
            cert.blockchain_hash  = file_hash
            cert.hash_source      = 'file'
            cert.certificate_file = cert_file
            if BLOCKCHAIN_AVAILABLE and is_ganache_running():
                bc_result = store_on_blockchain(
                    file_hash_hex=file_hash, student_id=student.student_id,
                    course=course, year=year, issued_by=authority.name,
                )
                if bc_result['success']:
                    cert.eth_tx_hash      = bc_result['tx_hash']
                    cert.eth_block_number = bc_result['block_number']
        else:
            data = {'student_id': student.student_id, 'course': course,
                    'grade': grade, 'year': year, 'authority': authority.name,
                    'issued_at': str(datetime.datetime.now())}
            data_hash = compute_data_hash(data)

            # ── Duplicate certificate check (no file) ──
            if Certificate.objects.filter(blockchain_hash=data_hash).exists():
                messages.warning(request, f'A certificate for student "{student_id}" with the same course, grade and year already exists.')
                return render(request, 'certificates/upload_certificate.html')

            cert.blockchain_hash = data_hash
            cert.hash_source     = 'data'
            
        cert.save()
        send_email_notification(
            student.email, 'New Certificate Uploaded',
            f'Dear {student.name},\n\nCertificate for "{course}" ({year}) uploaded by {authority.name}.\nHash: {cert.blockchain_hash}'
        )
        request.session['last_cert_id']    = cert.id
        request.session['last_cert_hash']  = cert.blockchain_hash
        request.session['last_eth_tx']     = cert.eth_tx_hash
        request.session['last_eth_block']  = cert.eth_block_number
        return redirect('upload_success')
    return render(request, 'certificates/upload_certificate.html')

def upload_success(request):
    cert_id = request.session.get('last_cert_id')
    cert    = None
    qr_img  = None
    if cert_id:
        try:
            cert   = Certificate.objects.select_related('student','authority').get(id=cert_id)
            qr_data = generate_cert_qr_data(cert)
            qr_img  = generate_qr_svg(qr_data)
        except Certificate.DoesNotExist:
            pass
    return render(request, 'certificates/upload_success.html', {
        'cert'      : cert,
        'cert_hash' : request.session.get('last_cert_hash'),
        'eth_tx'    : request.session.get('last_eth_tx'),
        'eth_block' : request.session.get('last_eth_block'),
        'qr_img'    : qr_img,
    })

def view_certificates(request):
    if not request.session.get('authority_id'):
        return redirect('authority_login')
    authority = Authority.objects.get(id=request.session['authority_id'])
    certs = Certificate.objects.filter(authority=authority).select_related('student').order_by('-issued_at')
    # Generate QR for each cert
    cert_data = []
    for c in certs:
        qr_data = generate_cert_qr_data(c)
        cert_data.append({'cert': c, 'qr': generate_qr_svg(qr_data)})
    return render(request, 'certificates/view_certificates.html', {
        'cert_data': cert_data,
        'authority_name': authority.name,
    })

def cert_detail(request, cert_id):
    """
    Public certificate page — opened when mobile scans QR code.
    URL: /cert/<id>/?hash=<blockchain_hash>
    Verifies the hash matches database to confirm authenticity.
    """
    cert = get_object_or_404(Certificate, id=cert_id)
    # Verify hash if passed (from QR scan)
    scanned_hash = request.GET.get('hash', '')
    is_genuine   = False
    hash_mismatch = False
    if scanned_hash:
        if scanned_hash == cert.blockchain_hash:
            is_genuine = True
        else:
            hash_mismatch = True
    else:
        is_genuine = True  # direct link without hash — show cert normally

    qr_img     = make_cert_qr(cert, request)
    verify_url = get_cert_url(cert, request)

    return render(request, 'certificates/cert_detail.html', {
        'cert': cert,
        'qr_img': qr_img,
        'is_genuine': is_genuine,
        'hash_mismatch': hash_mismatch,
        'scanned_hash': scanned_hash,
        'verify_url': verify_url,
    })

def authority_logout(request):
    request.session.flush()
    return redirect('home')

def delete_certificate(request, cert_id):
    if not request.session.get('authority_id'):
        return redirect('authority_login')
    cert = get_object_or_404(Certificate, id=cert_id, authority__id=request.session['authority_id'])
    cert.delete()
    messages.success(request, 'Certificate deleted.')
    return redirect('view_certificates')

# ── COMPANY ──────────────────────────────────────────
def company_signup(request):
    if request.method == 'POST':
        name     = request.POST.get('name','').strip()
        email    = request.POST.get('email','').strip()
        password = request.POST.get('password','').strip()
        if not all([name, email, password]):
            messages.error(request, 'All fields are required.')
            return render(request, 'certificates/company_signup.html')
        if Company.objects.filter(name=name).exists():
            messages.error(request, 'Company already registered.')
            return render(request, 'certificates/company_signup.html')
        Company.objects.create(name=name, email=email, password=hash_password(password))
        messages.success(request, 'Signup successful! Please login.')
        return redirect('company_login')
    return render(request, 'certificates/company_signup.html')

def company_login(request):
    if request.method == 'POST':
        name     = request.POST.get('name','').strip()
        password = request.POST.get('password','').strip()
        try:
            comp = Company.objects.get(name=name, password=hash_password(password))
            request.session['company_id']   = comp.id
            request.session['company_name'] = comp.name
            return redirect('company_dashboard')
        except Company.DoesNotExist:
            messages.error(request, 'Invalid credentials. Please signup first.')
    return render(request, 'certificates/company_login.html')

def company_dashboard(request):
    if not request.session.get('company_id'):
        return redirect('company_login')
    return render(request, 'certificates/company_dashboard.html', {
        'company_name': request.session.get('company_name')
    })

def send_request(request):
    if not request.session.get('company_id'):
        return redirect('company_login')
    if request.method == 'POST':
        student_id = request.POST.get('student_id','').strip()
        message    = request.POST.get('message','').strip()
        try:
            student = Student.objects.get(student_id=student_id)
        except Student.DoesNotExist:
            messages.error(request, 'Student not found.')
            return render(request, 'certificates/send_request.html')
        company = Company.objects.get(id=request.session['company_id'])
        req, created = AccessRequest.objects.get_or_create(
            company=company, student=student, defaults={'message': message})
        if not created:
            messages.warning(request, 'Request already sent to this student.')
        else:
            send_email_notification(
                student.email,
                f'Certificate Access Request from {company.name}',
                f'Dear {student.name},\n\n{company.name} has requested access to your certificates.\nMessage: {message}'
            )
            messages.success(request, f'Request sent to {student.name} successfully.')
        return redirect('send_request')
    return render(request, 'certificates/send_request.html')

def authenticate_certificate(request):
    if not request.session.get('company_id'):
        return redirect('company_login')
    result = None
    if request.method == 'POST':
        student_id = request.POST.get('student_id','').strip()
        company    = Company.objects.get(id=request.session['company_id'])
        try:
            student = Student.objects.get(student_id=student_id)
        except Student.DoesNotExist:
            result = {'status': 'error', 'message': 'Student not found.'}
            return render(request, 'certificates/authenticate_certificate.html', {'result': result})
        try:
            access = AccessRequest.objects.get(company=company, student=student)
            if access.status != 'Accepted':
                result = {'status': 'no_access', 'message': f'Student has not approved your request. Status: {access.status}'}
                VerificationLog.objects.create(company=company, student=student, result='No Access')
                return render(request, 'certificates/authenticate_certificate.html', {'result': result})
        except AccessRequest.DoesNotExist:
            result = {'status': 'no_access', 'message': 'You have not sent an access request to this student.'}
            VerificationLog.objects.create(company=company, student=student, result='No Access')
            return render(request, 'certificates/authenticate_certificate.html', {'result': result})
        certs = Certificate.objects.filter(student=student).select_related('authority')
        if not certs.exists():
            result = {'status': 'error', 'message': 'No certificates found for this student.'}
            VerificationLog.objects.create(company=company, student=student, result='Failed')
        else:
            cert_data = []
            for cert in certs:
                qr = generate_qr_svg(generate_cert_qr_data(cert))
                cert_data.append({'cert': cert, 'qr': qr})
                VerificationLog.objects.create(company=company, student=student, certificate=cert, result='Verified')
            result = {
                'status': 'verified',
                'message': 'Verified — Student is Eligible (No Forgery Detected)',
                'student': student,
                'cert_data': cert_data,
            }
    return render(request, 'certificates/authenticate_certificate.html', {'result': result})

def verification_history(request):
    if not request.session.get('company_id'):
        return redirect('company_login')
    company = Company.objects.get(id=request.session['company_id'])
    logs = VerificationLog.objects.filter(company=company).select_related('student','certificate').order_by('-verified_at')
    return render(request, 'certificates/verification_history.html', {
        'logs': logs, 'company_name': company.name,
    })

def company_logout(request):
    request.session.flush()
    return redirect('home')

# ── STUDENT ──────────────────────────────────────────
def student_signup(request):
    if request.method == 'POST':
        student_id = request.POST.get('student_id','').strip()
        name       = request.POST.get('name','').strip()
        email      = request.POST.get('email','').strip()
        password   = request.POST.get('password','').strip()
        if not all([student_id, name, email, password]):
            messages.error(request, 'All fields are required.')
            return render(request, 'certificates/student_signup.html')
        if Student.objects.filter(student_id=student_id).exists():
            messages.error(request, 'Student ID already registered.')
            return render(request, 'certificates/student_signup.html')
        Student.objects.create(student_id=student_id, name=name, email=email, password=hash_password(password))
        messages.success(request, 'Signup successful! Please login.')
        return redirect('student_login')
    return render(request, 'certificates/student_signup.html')

def student_login(request):
    if request.method == 'POST':
        student_id = request.POST.get('student_id','').strip()
        password   = request.POST.get('password','').strip()
        try:
            student = Student.objects.get(student_id=student_id, password=hash_password(password))
            request.session['student_id']   = student.id
            request.session['student_code'] = student.student_id
            request.session['student_name'] = student.name
            return redirect('student_dashboard')
        except Student.DoesNotExist:
            messages.error(request, 'Invalid credentials.')
    return render(request, 'certificates/student_login.html')

def student_dashboard(request):
    if not request.session.get('student_id'):
        return redirect('student_login')
    student     = Student.objects.get(id=request.session['student_id'])
    requests_qs = AccessRequest.objects.filter(student=student).select_related('company').order_by('-requested_at')
    certs       = Certificate.objects.filter(student=student).select_related('authority').order_by('-issued_at')
    cert_data   = []
    for c in certs:
        qr = generate_qr_svg(generate_cert_qr_data(c))
        cert_data.append({'cert': c, 'qr': qr})
    if request.method == 'POST':
        action     = request.POST.get('action')
        request_id = request.POST.get('request_id')
        try:
            access_req = AccessRequest.objects.get(id=request_id, student=student)
            if action == 'approve':
                access_req.status = 'Accepted'
                access_req.responded_at = timezone.now()
                access_req.save()
                messages.success(request, f'Access approved for {access_req.company.name}.')
            elif action == 'reject':
                access_req.status = 'Rejected'
                access_req.responded_at = timezone.now()
                access_req.save()
                messages.success(request, f'Access rejected for {access_req.company.name}.')
        except AccessRequest.DoesNotExist:
            messages.error(request, 'Request not found.')
        return redirect('student_dashboard')
    return render(request, 'certificates/student_dashboard.html', {
        'student': student,
        'access_requests': requests_qs,
        'cert_data': cert_data,
    })

def student_logout(request):
    request.session.flush()
    return redirect('home')

# ── PUBLIC VERIFY (no login needed) ──────────────────
def public_verify(request):
    """Anyone can verify a certificate by entering its hash."""
    result = None
    if request.method == 'POST' or request.GET.get('hash'):
        cert_hash = (request.POST.get('cert_hash') or request.GET.get('hash') or '').strip()
        if cert_hash:
            try:
                cert = Certificate.objects.select_related('student','authority').get(blockchain_hash=cert_hash)
                qr   = generate_qr_svg(generate_cert_qr_data(cert))
                result = {'found': True, 'cert': cert, 'qr': qr}
            except Certificate.DoesNotExist:
                result = {'found': False, 'message': 'No certificate found with this hash. It may be fake or tampered.'}
    return render(request, 'certificates/public_verify.html', {'result': result})


# ═══════════════════════════════════════════════════════════════
#  FORGOT PASSWORD — EMAIL OTP VERIFICATION
#  Flow: Enter Email → Get OTP in Gmail → Enter OTP → Reset Password
# ═══════════════════════════════════════════════════════════════

import random, time
from django.core.mail import send_mail
from django.conf import settings as django_settings

def _send_otp_email(to_email: str, otp: str, user_type: str) -> bool:
    """Send OTP email using Django's email backend."""
    try:
        subject = f"EduVerify — Your Password Reset OTP"
        body = f"""Hello,

You requested a password reset for your EduVerify {user_type} account.

Your OTP (One-Time Password) is:

    ╔══════════════╗
    ║   {otp}   ║
    ╚══════════════╝

This OTP is valid for 10 minutes only.

If you did not request this, please ignore this email.

— EduVerify Team
"""
        send_mail(
            subject,
            body,
            django_settings.EMAIL_HOST_USER,
            [to_email],
            fail_silently=False,
        )
        return True
    except Exception as e:
        return False


def _make_otp() -> str:
    """Generate 6-digit OTP."""
    return str(random.randint(100000, 999999))


def _otp_expired(sent_at: float) -> bool:
    """Check if OTP older than 10 minutes."""
    return (time.time() - sent_at) > 600


# ── AUTHORITY FORGOT PASSWORD ────────────────────────────────

def authority_forgot(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        try:
            auth = Authority.objects.get(email=email)
        except Authority.DoesNotExist:
            messages.error(request, '❌ No authority account found with this email.')
            return render(request, 'certificates/forgot_step1.html', {
                'user_type': 'Authority',
                'forgot_action': reverse('authority_forgot'),
            })
        otp = _make_otp()
        ok  = _send_otp_email(email, otp, 'Authority')
        request.session['otp']        = otp
        request.session['otp_email']  = email
        request.session['otp_sent_at']= time.time()
        request.session['otp_type']   = 'authority'
        if ok:
            messages.success(request, f'✅ OTP sent to {email} — check your Gmail inbox.')
        else:
            messages.warning(request, '⚠️ Could not send email. Check EMAIL settings in settings.py. OTP: ' + otp)
        return redirect('authority_verify_otp')
    return render(request, 'certificates/forgot_step1.html', {
        'user_type': 'Authority',
        'forgot_action': reverse('authority_forgot'),
    })


def authority_verify_otp(request):
    if request.session.get('otp_type') != 'authority':
        return redirect('authority_forgot')
    if request.method == 'POST':
        entered = request.POST.get('otp', '').strip()
        if _otp_expired(request.session.get('otp_sent_at', 0)):
            messages.error(request, '⏰ OTP expired. Please request a new one.')
            return redirect('authority_forgot')
        if entered == request.session.get('otp'):
            request.session['otp_verified'] = True
            return redirect('authority_reset_pw')
        messages.error(request, '❌ Wrong OTP. Please try again.')
    email = request.session.get('otp_email', '')
    dev_otp = request.session.get('otp_dev_show', '')
    return render(request, 'certificates/forgot_step2.html', {
        'email': email, 'user_type': 'Authority',
        'verify_action': reverse('authority_verify_otp'),
        'resend_action': reverse('authority_forgot'),
        'dev_otp': dev_otp,
    })


def authority_reset_pw(request):
    if not request.session.get('otp_verified') or request.session.get('otp_type') != 'authority':
        return redirect('authority_forgot')
    if request.method == 'POST':
        pw1 = request.POST.get('password1', '').strip()
        pw2 = request.POST.get('password2', '').strip()
        if not pw1 or not pw2:
            messages.error(request, 'Both fields required.')
        elif pw1 != pw2:
            messages.error(request, '❌ Passwords do not match.')
        elif len(pw1) < 6:
            messages.error(request, '❌ Password must be at least 6 characters.')
        else:
            email = request.session.get('otp_email')
            Authority.objects.filter(email=email).update(password=hash_password(pw1))
            for k in ['otp','otp_email','otp_sent_at','otp_verified','otp_type']:
                request.session.pop(k, None)
            messages.success(request, '✅ Password reset successfully! Please login.')
            return redirect('authority_login')
    return render(request, 'certificates/forgot_step3.html', {
        'user_type': 'Authority',
        'reset_action': reverse('authority_reset_pw'),
    })


# ── COMPANY FORGOT PASSWORD ──────────────────────────────────

def company_forgot(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        try:
            Company.objects.get(email=email)
        except Company.DoesNotExist:
            messages.error(request, '❌ No company account found with this email.')
            return render(request, 'certificates/forgot_step1.html', {
                'user_type': 'Company',
                'forgot_action': reverse('company_forgot'),
            })
        otp = _make_otp()
        ok  = _send_otp_email(email, otp, 'Company')
        request.session['otp']         = otp
        request.session['otp_email']   = email
        request.session['otp_sent_at'] = time.time()
        request.session['otp_type']    = 'company'
        if ok:
            messages.success(request, f'✅ OTP sent to {email} — check your Gmail inbox.')
            request.session['otp_dev_show'] = ''
        else:
            request.session['otp_dev_show'] = otp
            messages.warning(request, f'⚠️ Email not configured. Use OTP below to continue.')
        return redirect('company_verify_otp')
    return render(request, 'certificates/forgot_step1.html', {
        'user_type': 'Company',
        'forgot_action': reverse('company_forgot'),
    })


def company_verify_otp(request):
    if request.session.get('otp_type') != 'company':
        return redirect('company_forgot')
    if request.method == 'POST':
        entered = request.POST.get('otp', '').strip()
        if _otp_expired(request.session.get('otp_sent_at', 0)):
            messages.error(request, '⏰ OTP expired. Please request a new one.')
            return redirect('company_forgot')
        if entered == request.session.get('otp'):
            request.session['otp_verified'] = True
            return redirect('company_reset_pw')
        messages.error(request, '❌ Wrong OTP. Please try again.')
    email = request.session.get('otp_email', '')
    dev_otp = request.session.get('otp_dev_show', '')
    return render(request, 'certificates/forgot_step2.html', {
        'email': email, 'user_type': 'Company',
        'verify_action': reverse('company_verify_otp'),
        'resend_action': reverse('company_forgot'),
        'dev_otp': dev_otp,
    })


def company_reset_pw(request):
    if not request.session.get('otp_verified') or request.session.get('otp_type') != 'company':
        return redirect('company_forgot')
    if request.method == 'POST':
        pw1 = request.POST.get('password1', '').strip()
        pw2 = request.POST.get('password2', '').strip()
        if not pw1 or not pw2:
            messages.error(request, 'Both fields required.')
        elif pw1 != pw2:
            messages.error(request, '❌ Passwords do not match.')
        elif len(pw1) < 6:
            messages.error(request, '❌ Minimum 6 characters.')
        else:
            email = request.session.get('otp_email')
            Company.objects.filter(email=email).update(password=hash_password(pw1))
            for k in ['otp','otp_email','otp_sent_at','otp_verified','otp_type']:
                request.session.pop(k, None)
            messages.success(request, '✅ Password reset! Please login.')
            return redirect('company_login')
    return render(request, 'certificates/forgot_step3.html', {
        'user_type': 'Company',
        'reset_action': reverse('company_reset_pw'),
    })


# ── STUDENT FORGOT PASSWORD ──────────────────────────────────

def student_forgot(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        try:
            Student.objects.get(email=email)
        except Student.DoesNotExist:
            messages.error(request, '❌ No student account found with this email.')
            return render(request, 'certificates/forgot_step1.html', {
                'user_type': 'Student',
                'forgot_action': reverse('student_forgot'),
            })
        otp = _make_otp()
        ok  = _send_otp_email(email, otp, 'Student')
        request.session['otp']         = otp
        request.session['otp_email']   = email
        request.session['otp_sent_at'] = time.time()
        request.session['otp_type']    = 'student'
        if ok:
            messages.success(request, f'✅ OTP sent to {email} — check your Gmail inbox.')
            request.session['otp_dev_show'] = ''
        else:
            request.session['otp_dev_show'] = otp
            messages.warning(request, f'⚠️ Email not configured. Use OTP below to continue.')
        return redirect('student_verify_otp')
    return render(request, 'certificates/forgot_step1.html', {
        'user_type': 'Student',
        'forgot_action': reverse('student_forgot'),
    })


def student_verify_otp(request):
    if request.session.get('otp_type') != 'student':
        return redirect('student_forgot')
    if request.method == 'POST':
        entered = request.POST.get('otp', '').strip()
        if _otp_expired(request.session.get('otp_sent_at', 0)):
            messages.error(request, '⏰ OTP expired. Please request a new one.')
            return redirect('student_forgot')
        if entered == request.session.get('otp'):
            request.session['otp_verified'] = True
            return redirect('student_reset_pw')
        messages.error(request, '❌ Wrong OTP. Please try again.')
    email = request.session.get('otp_email', '')
    dev_otp = request.session.get('otp_dev_show', '')
    return render(request, 'certificates/forgot_step2.html', {
        'email': email, 'user_type': 'Student',
        'verify_action': reverse('student_verify_otp'),
        'resend_action': reverse('student_forgot'),
        'dev_otp': dev_otp,
    })


def student_reset_pw(request):
    if not request.session.get('otp_verified') or request.session.get('otp_type') != 'student':
        return redirect('student_forgot')
    if request.method == 'POST':
        pw1 = request.POST.get('password1', '').strip()
        pw2 = request.POST.get('password2', '').strip()
        if not pw1 or not pw2:
            messages.error(request, 'Both fields required.')
        elif pw1 != pw2:
            messages.error(request, '❌ Passwords do not match.')
        elif len(pw1) < 6:
            messages.error(request, '❌ Minimum 6 characters.')
        else:
            email = request.session.get('otp_email')
            Student.objects.filter(email=email).update(password=hash_password(pw1))
            for k in ['otp','otp_email','otp_sent_at','otp_verified','otp_type']:
                request.session.pop(k, None)
            messages.success(request, '✅ Password reset! Please login.')
            return redirect('student_login')
    return render(request, 'certificates/forgot_step3.html', {
        'user_type': 'Student',
        'reset_action': reverse('student_reset_pw'),
    })
