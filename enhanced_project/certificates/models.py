from django.db import models
import hashlib, json, datetime
from django.urls import reverse

def compute_file_hash(file_obj) -> str:
    """SHA-256 of actual certificate FILE bytes — real digital fingerprint."""
    sha256 = hashlib.sha256()
    file_obj.seek(0)
    while chunk := file_obj.read(8192):
        sha256.update(chunk)
    file_obj.seek(0)
    return sha256.hexdigest()


def compute_data_hash(data: dict) -> str:
    """Fallback — hash from text fields only (when no file uploaded)."""
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


class Authority(models.Model):
    name       = models.CharField(max_length=200, unique=True)
    email      = models.EmailField(unique=True)
    password   = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        db_table = 'authority'
        verbose_name_plural = 'Authorities'
    def __str__(self): return self.name


class Company(models.Model):
    name       = models.CharField(max_length=200, unique=True)
    email      = models.EmailField(unique=True)
    password   = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        db_table = 'company'
        verbose_name_plural = 'Companies'
    def __str__(self): return self.name


class Student(models.Model):
    student_id = models.CharField(max_length=50, unique=True)
    name       = models.CharField(max_length=200)
    email      = models.EmailField(unique=True)
    password   = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        db_table = 'student'
    def __str__(self): return f"{self.student_id} — {self.name}"


def _cert_upload_path(instance, filename):
    """Save each certificate with unique filename: certificates/studentID_timestamp.ext"""
    import os, time
    ext = os.path.splitext(filename)[1].lower()  # e.g. .pdf .jpg .png
    student_id = instance.student.student_id if instance.student_id else 'unknown'
    timestamp  = int(time.time())
    new_name   = f"{student_id}_{timestamp}{ext}"
    return f"certificates/{new_name}"


class Certificate(models.Model):
   
    student          = models.ForeignKey(Student,   on_delete=models.CASCADE, related_name='certificates')
    authority        = models.ForeignKey(Authority, on_delete=models.CASCADE, related_name='issued_certs')
    course           = models.CharField(max_length=300)
    grade            = models.CharField(max_length=20, blank=True, default='')
    year             = models.CharField(max_length=10)
    certificate_file = models.FileField(upload_to=_cert_upload_path, null=True, blank=True)

    # SHA-256 hash of the actual certificate FILE (set in views.py before save)
    blockchain_hash  = models.CharField(max_length=64, unique=True, blank=True)

    # Ethereum transaction hash from Ganache blockchain
    eth_tx_hash      = models.CharField(max_length=66, blank=True, default='')

    # Ganache block number where transaction was mined
    eth_block_number = models.IntegerField(null=True, blank=True)

    # 'file' = hashed from real file | 'data' = hashed from text (fallback)
    hash_source      = models.CharField(max_length=10, default='file')

    prev_hash    = models.CharField(max_length=64, blank=True, default='0'*64)
    is_verified  = models.BooleanField(default=False)
    issued_at    = models.DateTimeField(auto_now_add=True)
    updated_at   = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'certificate'

    def save(self, *args, **kwargs):
        # Hash is set in views.py BEFORE calling save()
        # This fallback runs only if hash was somehow not set
        if not self.blockchain_hash:
            data = {
                'student_id': self.student.student_id if self.student_id else '',
                'course': self.course, 'grade': self.grade, 'year': self.year,
                'authority': self.authority.name if self.authority_id else '',
                'issued_at': str(datetime.datetime.now()),
            }
            self.blockchain_hash = compute_data_hash(data)
            self.hash_source = 'data'
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student.name} — {self.course} ({self.year})"


class AccessRequest(models.Model):
    STATUS_CHOICES = [('Pending','Pending'),('Accepted','Accepted'),('Rejected','Rejected')]
    company      = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='requests')
    student      = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='requests')
    message      = models.TextField(blank=True, default='')
    status       = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    requested_at = models.DateTimeField(auto_now_add=True)
    responded_at = models.DateTimeField(null=True, blank=True)
    class Meta:
        db_table = 'access_request'
        unique_together = ('company', 'student')
    def __str__(self): return f"{self.company.name} → {self.student.student_id} [{self.status}]"


class VerificationLog(models.Model):
    company     = models.ForeignKey(Company,     on_delete=models.CASCADE,  related_name='verifications')
    student     = models.ForeignKey(Student,     on_delete=models.CASCADE,  related_name='verifications')
    certificate = models.ForeignKey(Certificate, on_delete=models.SET_NULL, null=True, blank=True)
    result      = models.CharField(max_length=20)
    verified_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        db_table = 'verification_log'
    def __str__(self): return f"{self.company.name} verified {self.student.student_id} — {self.result}"
