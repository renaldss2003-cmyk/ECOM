from django.db import migrations, models

from apps.delivery_partners.models import generate_tracking_token


def populate_tracking_tokens(apps, schema_editor):
    DeliveryOrder = apps.get_model("delivery_partners", "DeliveryOrder")
    database = schema_editor.connection.alias
    for order in DeliveryOrder.objects.using(database).filter(
        tracking_token__isnull=True
    ).iterator():
        order.tracking_token = generate_tracking_token()
        order.save(using=database, update_fields=["tracking_token"])


class Migration(migrations.Migration):

    dependencies = [
        ("delivery_partners", "0005_deliveryorder_last_location_latitude_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="deliveryorder",
            name="tracking_token",
            field=models.CharField(blank=True, max_length=43, null=True),
        ),
        migrations.RunPython(
            populate_tracking_tokens,
            migrations.RunPython.noop,
        ),
        migrations.AlterField(
            model_name="deliveryorder",
            name="tracking_token",
            field=models.CharField(
                default=generate_tracking_token,
                editable=False,
                max_length=43,
                unique=True,
            ),
        ),
    ]
