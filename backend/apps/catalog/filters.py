from django.db.models import Q
import django_filters
from apps.catalog.models import Category, Product


class ProductFilter(django_filters.FilterSet):
    """Supports filtering by category slug (including subcategories), brand, price range, rating, and stock."""

    category = django_filters.CharFilter(method="filter_by_category_slug")
    brand = django_filters.CharFilter(field_name="brand", lookup_expr="iexact")
    min_price = django_filters.NumberFilter(field_name="min_price", lookup_expr="gte")
    max_price = django_filters.NumberFilter(field_name="min_price", lookup_expr="lte")
    min_rating = django_filters.NumberFilter(field_name="avg_rating", lookup_expr="gte")
    in_stock = django_filters.BooleanFilter(method="filter_in_stock")

    class Meta:
        model = Product
        fields = ["category", "brand", "min_price", "max_price", "min_rating", "in_stock"]

    def filter_by_category_slug(self, queryset, name, value):
        cat = Category.objects.filter(slug=value, is_active=True).first()
        if not cat:
            return queryset.none()
        child_ids = list(cat.children.filter(is_active=True).values_list("id", flat=True))
        return queryset.filter(Q(category_id=cat.id) | Q(category_id__in=child_ids))

    def filter_in_stock(self, queryset, name, value):
        if value is True:
            return queryset.filter(total_available_stock__gt=0)
        if value is False:
            return queryset.filter(total_available_stock__lte=0)
        return queryset
