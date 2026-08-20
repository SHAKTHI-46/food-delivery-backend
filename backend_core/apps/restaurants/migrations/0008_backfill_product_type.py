# Hand-authored DATA migration: backfill Product.type and ProductVariant.type
# so existing rows are correctly classified and kept consistent.
#   Product.type       <- Product.restaurant.business_type
#   ProductVariant.type <- ProductVariant.product.type
from django.db import migrations


def backfill_types(apps, schema_editor):
    Product = apps.get_model('restaurants', 'Product')
    ProductVariant = apps.get_model('restaurants', 'ProductVariant')

    # Seed Product.type from the owning restaurant's business_type
    for product in Product.objects.select_related('restaurant').iterator():
        if product.restaurant and product.restaurant.business_type:
            product.type = product.restaurant.business_type
        product.save(update_fields=['type'])

    # Keep every variant's type consistent with its parent product
    for variant in ProductVariant.objects.select_related('product').iterator():
        if variant.product and variant.product.type:
            variant.type = variant.product.type
            variant.save(update_fields=['type'])


def noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('restaurants', '0007_product_rename_and_new_models'),
    ]

    operations = [
        migrations.RunPython(backfill_types, noop),
    ]
