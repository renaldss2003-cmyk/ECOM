from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("delivery_partners", "0002_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="deliverypartnerprofile",
            name="is_available",
            field=models.BooleanField(default=False),
        ),
    ]
