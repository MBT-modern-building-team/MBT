from django.db import migrations

# Piotr Tonder zastępuje Łukasza Liszkę i Jarosława Wawrzyka.

POSITION_TRANSLATIONS = {
    'en': 'Sales Manager',
    'de': 'Vertriebsmanager',
    'cs': 'Obchodní manažer',
    'sk': 'Obchodný manažér',
    'hu': 'Értékesítési vezető',
    'uk': 'Менеджер з продажу',
}


def forwards(apps, schema_editor):
    SalesRepresentative = apps.get_model('MBTApp', 'SalesRepresentative')
    SalesRepresentative.objects.filter(email__in=['l.liszka@mbt.pl', 'j.wawrzyk@mbt.pl']).delete()
    SalesRepresentative.objects.update_or_create(
        email='p.tonder@mbt.pl',
        defaults={
            'name': 'Piotr Tonder',
            'position': 'Manager ds. handlowych',
            't_position': POSITION_TRANSLATIONS,
            'phone': '+48 881 202 551',
            'photo': '',
            'order': 3,
        },
    )


class Migration(migrations.Migration):

    dependencies = [('MBTApp', '0033_panel_inwestycji_bezpieczenstwo')]

    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
