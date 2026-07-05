"""
Run this script ONCE to fix existing certificate records with wrong file paths.

Usage:  python fix_media.py
"""
import os, sys, django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'blockchain_cert_project.settings')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
django.setup()

from django.conf import settings
from certificates.models import Certificate

# Create media/certificates folder if missing
media_cert = os.path.join(settings.MEDIA_ROOT, 'certificates')
os.makedirs(media_cert, exist_ok=True)
print(f"✅ Media folder ready: {media_cert}")

# Check all certs and report broken file links
certs = Certificate.objects.all()
broken = 0
for c in certs:
    if c.certificate_file:
        full_path = os.path.join(settings.MEDIA_ROOT, str(c.certificate_file))
        if not os.path.exists(full_path):
            print(f"❌ Missing file: {c.certificate_file}  (cert ID={c.id}, student={c.student.student_id})")
            broken += 1
        else:
            print(f"✅ OK: {c.certificate_file}")

print(f"\nTotal: {certs.count()} certificates, {broken} broken file links")
if broken > 0:
    print("\nFix: Re-upload those certificates through the authority upload page.")
