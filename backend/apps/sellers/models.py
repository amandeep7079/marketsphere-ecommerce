import uuid
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class SellerProfile(models.Model):
    """Merchant store profile, KYC status, and payout bank metadata."""

    class KycStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        UNDER_REVIEW = "UNDER_REVIEW", "Under Review"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        SUSPENDED = "SUSPENDED", "Suspended"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="seller_profile",
    )
    store_name = models.CharField(max_length=150, unique=True)
    slug = models.SlugField(max_length=160, unique=True, db_index=True)
    description = models.TextField(blank=True)
    gstin = models.CharField(max_length=20, blank=True, db_index=True)
    pan = models.CharField(max_length=20, blank=True)
    bank_account_encrypted = models.TextField(blank=True, help_text="Fernet-encrypted bank account number.")
    ifsc_code = models.CharField(max_length=20, blank=True)
    kyc_status = models.CharField(
        max_length=20,
        choices=KycStatus.choices,
        default=KycStatus.PENDING,
        db_index=True,
    )
    rejection_reason = models.TextField(blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    rating_avg = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    is_cod_enabled = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "seller_profiles"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.store_name} ({self.kyc_status})"


class SellerDocument(models.Model):
    """KYC verification documents uploaded by a seller."""

    class DocStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    seller = models.ForeignKey(SellerProfile, on_delete=models.CASCADE, related_name="documents")
    doc_type = models.CharField(max_length=50)
    file_url = models.URLField(max_length=500)
    status = models.CharField(max_length=20, choices=DocStatus.choices, default=DocStatus.PENDING)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_seller_documents",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "seller_documents"


class CommissionRule(models.Model):
    """Platform commission rules scoped by category, seller, or global default."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    category = models.ForeignKey(
        "catalog.Category",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="commission_rules",
    )
    seller = models.ForeignKey(
        SellerProfile,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="commission_rules",
    )
    rate_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    effective_from = models.DateTimeField()
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "commission_rules"
        indexes = [
            models.Index(fields=["category", "seller", "is_active"]),
        ]
        constraints = [
            models.CheckConstraint(
                check=models.Q(rate_percent__gte=0, rate_percent__lte=100),
                name="commission_rate_between_0_and_100",
            )
        ]

    def __str__(self):
        return f"Commission {self.rate_percent}%"


class SellerSettlement(models.Model):
    """Periodic payout batch aggregated from eligible delivered suborders."""

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PROCESSING = "PROCESSING", "Processing"
        PAID = "PAID", "Paid"
        FAILED = "FAILED", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    seller = models.ForeignKey(SellerProfile, on_delete=models.PROTECT, related_name="settlements")
    period_start = models.DateTimeField()
    period_end = models.DateTimeField()
    gross_amount = models.DecimalField(max_digits=12, decimal_places=2)
    commission_total = models.DecimalField(max_digits=12, decimal_places=2)
    refund_deductions = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    net_payout = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    utr_reference = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "seller_settlements"
        ordering = ["-created_at"]


class TransactionLedger(models.Model):
    """Double-entry-style seller financial ledger for sales, commissions, refunds, and payouts."""

    class EntryType(models.TextChoices):
        SALE_CREDIT = "SALE_CREDIT", "Sale Credit"
        COMMISSION_DEBIT = "COMMISSION_DEBIT", "Commission Debit"
        SHIPPING_DEBIT = "SHIPPING_DEBIT", "Shipping Debit"
        REFUND_DEBIT = "REFUND_DEBIT", "Refund Debit"
        SETTLEMENT_PAYOUT = "SETTLEMENT_PAYOUT", "Settlement Payout"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    seller = models.ForeignKey(SellerProfile, on_delete=models.PROTECT, related_name="ledger_entries")
    sub_order = models.ForeignKey(
        "orders.SubOrder",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="ledger_entries",
    )
    settlement = models.ForeignKey(
        SellerSettlement,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ledger_entries",
    )
    entry_type = models.CharField(max_length=30, choices=EntryType.choices, db_index=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    balance_after = models.DecimalField(max_digits=12, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "transaction_ledger"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["seller", "created_at"]),
        ]
