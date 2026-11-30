import re
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.db.models import Q, Sum

from core.models import Sequence, UploadedDocument
from core.utils import D, today


class Course(models.Model):
    code = models.CharField("Course ID", max_length=20, unique=True, blank=True)
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=80, blank=True)
    standard_fee = models.DecimalField(max_digits=10, decimal_places=2)
    duration_days = models.PositiveIntegerField("Default duration (days)", default=90)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [models.CheckConstraint(condition=Q(standard_fee__gte=0), name="course_fee_non_negative")]

    def __str__(self):
        return f"{self.name}"

    def save(self, *args, **kwargs):
        if not self.code:
            self.code = f"CRS-{Sequence.next('course'):04d}"
        super().save(*args, **kwargs)


MOBILE_RE = re.compile(r"^[6-9]\d{9}$")


def normalize_mobile(value):
    digits = re.sub(r"[\s\-()]", "", value or "")
    if digits.startswith("+91"):
        digits = digits[3:]
    elif digits.startswith("91") and len(digits) == 12:
        digits = digits[2:]
    elif digits.startswith("0") and len(digits) == 11:
        digits = digits[1:]
    return digits


def validate_mobile(value):
    if not MOBILE_RE.match(value or ""):
        raise ValidationError("Enter a valid 10-digit Indian mobile number.")


class Student(models.Model):
    student_id = models.CharField(max_length=20, unique=True, blank=True)
    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    mobile = models.CharField(max_length=15, validators=[validate_mobile])
    alt_mobile = models.CharField("Alternate mobile", max_length=15, blank=True)
    # Portal login (role STUDENT). Created by the Founder, or by a Manager with Founder approval.
    user = models.OneToOneField(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="student_profile")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.student_id} - {self.full_name}"

    def save(self, *args, **kwargs):
        if not self.student_id:
            year = today().year
            self.student_id = f"E2E-{year}-{Sequence.next('student', str(year)):04d}"
        super().save(*args, **kwargs)


class Admission(models.Model):
    # Admission approval status (kept separate from payment status)
    DRAFT, SUBMITTED, MANAGER_REVIEW, FOUNDER_PENDING = "DRAFT", "SUBMITTED", "MANAGER_REVIEW", "FOUNDER_PENDING"
    APPROVED, REJECTED, CORRECTION, CANCELLED = "APPROVED", "REJECTED", "CORRECTION", "CANCELLED"
    STATUSES = [
        (DRAFT, "Draft"), (SUBMITTED, "Submitted"), (MANAGER_REVIEW, "Manager Review"),
        (FOUNDER_PENDING, "Founder Approval Pending"), (APPROVED, "Approved"), (REJECTED, "Rejected"),
        (CORRECTION, "Correction Required"), (CANCELLED, "Cancelled"),
    ]
    EDITABLE = (DRAFT, CORRECTION)
    OPEN_STATUSES = (DRAFT, SUBMITTED, MANAGER_REVIEW, FOUNDER_PENDING, APPROVED, CORRECTION)

    # Payment status
    UNPAID, PARTIAL, PAID, VERIFICATION_PENDING, REFUNDED = "UNPAID", "PARTIAL", "PAID", "VERIFICATION_PENDING", "REFUNDED"
    PAYMENT_STATUSES = [
        (UNPAID, "Unpaid"), (PARTIAL, "Partially Paid"), (PAID, "Paid"),
        (VERIFICATION_PENDING, "Verification Pending"), (REFUNDED, "Refunded"),
    ]

    CASH, BANK, UPI, CARD, CHEQUE, ONLINE = "CASH", "BANK_TRANSFER", "UPI", "CARD", "CHEQUE", "ONLINE"
    METHODS = [(CASH, "Cash"), (BANK, "Bank transfer"), (UPI, "UPI"), (CARD, "Card"), (CHEQUE, "Cheque"), (ONLINE, "Online gateway")]

    MONTHLY, WEEKLY = "MONTHLY", "WEEKLY"
    FREQUENCIES = [(MONTHLY, "Monthly"), (WEEKLY, "Weekly")]

    student = models.ForeignKey(Student, on_delete=models.PROTECT, related_name="admissions")
    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name="admissions")
    course_name = models.CharField(max_length=150, blank=True)  # snapshot: later course edits never change history
    course_category = models.CharField(max_length=80, blank=True)
    batch_name = models.CharField(max_length=80, blank=True)
    admission_date = models.DateField(default=today)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)

    original_fee = models.DecimalField(max_digits=10, decimal_places=2)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    final_fee = models.DecimalField(max_digits=10, decimal_places=2)
    initial_amount = models.DecimalField("Initial amount claimed as received", max_digits=10, decimal_places=2, default=Decimal("0.00"))
    payment_method = models.CharField(max_length=15, choices=METHODS, blank=True)
    payment_reference = models.CharField(max_length=80, blank=True)
    payment_date = models.DateField(null=True, blank=True)
    payment_proof = models.ForeignKey(UploadedDocument, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    bde = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="admissions")
    manager_reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    founder_approver = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    discount_authorized_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    status = models.CharField(max_length=20, choices=STATUSES, default=DRAFT, db_index=True)
    payment_status = models.CharField(max_length=22, choices=PAYMENT_STATUSES, default=UNPAID, db_index=True)

    emi_applicable = models.BooleanField(default=False)
    emi_installments = models.PositiveSmallIntegerField(default=3)
    emi_frequency = models.CharField(max_length=10, choices=FREQUENCIES, default=MONTHLY)
    emi_first_due = models.DateField(null=True, blank=True)

    notes = models.TextField("Internal notes", blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(condition=Q(discount_amount__gte=0), name="adm_discount_non_negative"),
            models.CheckConstraint(condition=Q(final_fee__gte=0), name="adm_final_fee_non_negative"),
            models.CheckConstraint(condition=Q(initial_amount__gte=0), name="adm_initial_non_negative"),
            models.CheckConstraint(condition=Q(initial_amount__lte=models.F("final_fee")), name="adm_initial_le_final"),
        ]
        indexes = [models.Index(fields=["status", "payment_status"]), models.Index(fields=["admission_date"])]

    def __str__(self):
        return f"{self.student.student_id} / {self.course_name or self.course.name}"

    def save(self, *args, **kwargs):
        self.final_fee = D(self.original_fee) - D(self.discount_amount)
        if self.course_id:
            self.course_name = self.course_name or self.course.name
            self.course_category = self.course_category or self.course.category
        super().save(*args, **kwargs)

    # ----- money helpers (only VERIFIED payments count as received) -----
    def verified_received(self):
        return self.payments.filter(status="VERIFIED").aggregate(t=Sum("amount"))["t"] or Decimal("0.00")

    def refunded_total(self):
        return self.refunds.filter(status="APPROVED").aggregate(t=Sum("amount"))["t"] or Decimal("0.00")

    def balance(self):
        return max(D(self.final_fee) - self.verified_received(), Decimal("0.00"))

    def discount_percent(self):
        if not D(self.original_fee):
            return Decimal("0")
        return (D(self.discount_amount) / D(self.original_fee) * 100).quantize(Decimal("0.01"))

    def discount_exceeds_limit(self, org=None):
        from core.models import OrganizationSettings

        org = org or OrganizationSettings.load()
        return self.discount_percent() > D(org.max_discount_percent)

    def recompute_payment_status(self, save=True):
        received = self.verified_received()
        refunded = self.refunded_total()
        pending = self.payments.filter(status="REPORTED").exists()
        if refunded > 0 and received > 0 and refunded >= received:
            status = self.REFUNDED
        elif received >= D(self.final_fee) and D(self.final_fee) > 0:
            status = self.PAID
        elif received > 0:
            status = self.PARTIAL
        elif pending:
            status = self.VERIFICATION_PENDING
        else:
            status = self.UNPAID
        if status != self.payment_status:
            self.payment_status = status
            if save:
                self.save(update_fields=["payment_status", "updated_at"])
        return status

    @property
    def is_editable(self):
        return self.status in self.EDITABLE
