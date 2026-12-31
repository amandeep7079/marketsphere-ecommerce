import uuid
from django.db import models


class Inventory(models.Model):
    """Real-time stock tracking per SKU variant with row-level constraint against overselling."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    variant = models.OneToOneField(
        "catalog.ProductVariant",
        on_delete=models.CASCADE,
        related_name="inventory",
    )
    stock_on_hand = models.PositiveIntegerField(default=0)
    stock_reserved = models.PositiveIntegerField(default=0)
    low_stock_threshold = models.PositiveIntegerField(default=5)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "inventory"
        verbose_name_plural = "inventories"
        constraints = [
            models.CheckConstraint(
                check=models.Q(stock_reserved__lte=models.F("stock_on_hand")),
                name="inventory_reserved_lte_on_hand",
            )
        ]

    @property
    def available_stock(self) -> int:
        return max(0, self.stock_on_hand - self.stock_reserved)

    def __str__(self):
        return f"Inventory({self.variant.sku}: {self.available_stock} avail)"


class StockReservation(models.Model):
    """Time-bound stock hold created during checkout to prevent concurrent overselling."""

    class Status(models.TextChoices):
        HELD = "HELD", "Held"
        COMMITTED = "COMMITTED", "Committed"
        RELEASED = "RELEASED", "Released"
        EXPIRED = "EXPIRED", "Expired"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.CASCADE,
        related_name="reservations",
    )
    order = models.ForeignKey(
        "orders.Order",
        on_delete=models.CASCADE,
        related_name="stock_reservations",
    )
    quantity = models.PositiveIntegerField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.HELD, db_index=True)
    expires_at = models.DateTimeField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "stock_reservations"
        indexes = [
            models.Index(fields=["status", "expires_at"]),
        ]


class InventoryMovement(models.Model):
    """Immutable audit trail of stock additions, deductions, reservations, and releases."""

    class Reason(models.TextChoices):
        RESTOCK = "RESTOCK", "Restock"
        ORDER_RESERVE = "ORDER_RESERVE", "Order Reserve"
        ORDER_COMMIT = "ORDER_COMMIT", "Order Commit"
        ORDER_RELEASE = "ORDER_RELEASE", "Order Release"
        ORDER_CANCEL = "ORDER_CANCEL", "Order Cancel"
        RETURN_RESTOCK = "RETURN_RESTOCK", "Return Restock"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.CASCADE,
        related_name="movements",
    )
    delta = models.IntegerField()
    reason = models.CharField(max_length=30, choices=Reason.choices, db_index=True)
    reference_id = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "inventory_movements"
        ordering = ["-created_at"]
