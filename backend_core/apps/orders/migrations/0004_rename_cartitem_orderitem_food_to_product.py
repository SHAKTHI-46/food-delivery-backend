# Hand-authored migration: rename the FK columns food_id -> product_id
# on CartItem and OrderItem (non-destructive).
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('orders', '0003_order_razorpay_order_id_order_razorpay_payment_id_and_more'),
        ('restaurants', '0007_product_rename_and_new_models'),
    ]

    operations = [
        migrations.RenameField(
            model_name='cartitem',
            old_name='food',
            new_name='product',
        ),
        migrations.RenameField(
            model_name='orderitem',
            old_name='food',
            new_name='product',
        ),
    ]
