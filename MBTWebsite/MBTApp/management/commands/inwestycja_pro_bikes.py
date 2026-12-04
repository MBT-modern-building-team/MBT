"""Zakłada / odświeża inwestycję PRO BIKES w panelu inwestycji.

    python manage.py inwestycja_pro_bikes --login pro-bike --haslo '...'
Hasło podaje się w komendzie (nie jest zapisane w kodzie).
"""
import datetime
import os

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from MBTApp.models import Investment

FACTS = [
    ('Działka i teren', 'Lokalizacja', 'Kokotów, działka nr 92/3', False),
    ('Działka i teren', 'Powierzchnia działki', '5 152 m²', True),
    ('Działka i teren', 'Utwardzenia (kostka betonowa)', '2 438,42 m²', False),
    ('Działka i teren', 'Zieleń', '613,86 m²', False),
    ('Działka i teren', 'Wjazd', 'z drogi gminnej 561150K (od zachodu)', False),
    ('Działka i teren', 'Miejsca postojowe', '10 (w tym 1 dla osób z niepełnosprawnością)', False),
    ('Budynek', 'Powierzchnia zabudowy', '2 099,72 m²', True),
    ('Budynek', 'Część 1 — biurowa', '16,52 × 23,00 m, 3 kondygnacje', False),
    ('Budynek', 'Część 2A — magazynowa', '11,97 × 16,52 m, 2 kondygnacje', False),
    ('Budynek', 'Część 2B — wiata magazynowa', '35,00 × 43,45 m, dach dwuspadowy 6°', False),
    ('Budynek', 'Wysokość', '+11,90 m (209,00 m n.p.m.)', False),
    ('Budynek', 'Doki przeładunkowe', '4 (strona NE)', False),
    ('Projekt', 'Projektant', 'eM Architektura', False),
    ('Projekt', 'Dokumentacja', 'PAB i PZT z 18.09.2026', False),
    ('Projekt', 'Generalny wykonawca', 'MBT Modern Building Team', False),
]
# kafelki w nagłówku: parametr -> krótka wartość
KPIS = {'Powierzchnia działki': '5 152 m²', 'Powierzchnia zabudowy': '2 099,72 m²',
        'Wysokość': '11,90 m', 'Doki przeładunkowe': '4', 'Miejsca postojowe': '10'}
STAGES = [
    # (etap, status, data końca, waga w postępie całkowitym)
    ('Projekt architektoniczny (PAB, PZT)', 'zakonczony', datetime.date(2026, 9, 18), 2),
    ('Model 3D i makieta AR', 'zakonczony', datetime.date(2026, 12, 3), 1),
    ('Pozwolenie na budowę', 'planowany', None, 2),
    ('Roboty ziemne i fundamenty', 'planowany', None, 6),
    ('Konstrukcja stalowa hali', 'planowany', None, 8),
    ('Obudowa ścian i dachu', 'planowany', None, 6),
    ('Instalacje', 'planowany', None, 6),
    ('Posadzki i wykończenie', 'planowany', None, 5),
    ('Zagospodarowanie terenu', 'planowany', None, 3),
    ('Odbiory i pozwolenie na użytkowanie', 'planowany', None, 1),
]


DOC_TITLES = {   # prefiks pliku -> nazwa w panelu
    'PZT_': 'Projekt zagospodarowania terenu (PZT) — komplet',
    '01.1': '01.1 Plan zagospodarowania terenu', '01.2': '01.2 Przekrój przez teren',
    '02_': '02 Rzut parteru — części 1 i 2A', '03_': '03 Rzut piętra 1 — części 1 i 2A',
    '04_': '04 Rzut piętra 2 — części 1 i 2A', '05_': '05 Rzut dachu — części 1 i 2A',
    '06_': '06 Przekrój A-A', '07_': '07 Przekrój B-B', '08_': '08 Przekrój C-C', '09_': '09 Przekrój D-D',
    '10_': '10 Elewacja SW — części 1 i 2A', '11_': '11 Elewacja NW — części 1 i 2A',
    '12_': '12 Elewacja SE — części 1 i 2A', '13_': '13 Rzut magazynu 2B', '14_': '14 Rzut dachu 2B',
    '15_': '15 Przekrój E-E — część 2B', '16_': '16 Elewacja NW — część 2B',
    '17_': '17 Elewacja SE — część 2B', '18_': '18 Elewacja NE — część 2B',
}


def doc_title(fn):
    for k, v in DOC_TITLES.items():
        if fn.startswith(k):
            return v
    return os.path.splitext(fn)[0].replace('_', ' ')


class Command(BaseCommand):
    help = 'Tworzy inwestycję PRO BIKES w panelu inwestycji i konto inwestora.'

    def add_arguments(self, p):
        p.add_argument('--login', default='pro-bike')
        p.add_argument('--haslo', help='hasło konta inwestora (pominięte = bez zmiany hasła)')

    def handle(self, *a, **o):
        inv, _ = Investment.objects.update_or_create(slug='pro-bikes', defaults=dict(
            name='PRO BIKES Kokotów', investor_name='PRO BIKES',
            investor_logo='/static/img/inwestycje/pro-bikes-logo.png',
            subtitle='Budynek biurowo-magazynowy', location='Kokotów, działka 92/3',
            map_query='Kokotów, gmina Wieliczka', status='projekt',
            model_web='inwestycje/pro-bikes/PRO_BIKES_web_1-200.bin',
            model_usdz='inwestycje/pro-bikes/PRO_BIKES_AR_1-200.usdz', model_scale='1:200',
            description='Zwarty obiekt z trzech oddylatowanych części: biurowej (1), magazynowej (2A) '
                        'i wiaty magazynowej (2B) z czterema dokami.'))
        inv.facts.all().delete(); inv.stages.all().delete(); inv.documents.all().delete()
        for i, (g, l, v, _) in enumerate(FACTS):
            inv.facts.create(group=g, label=l, value=v, highlight=l in KPIS,
                             short_value=KPIS.get(l, ''), order=i)
        for i, (n, st, d, w) in enumerate(STAGES):
            inv.stages.create(name=n, status=st, date_end=d, weight=w, order=i)
        if not inv.updates.exists():
            inv.updates.create(date=datetime.date(2026, 12, 3), title='Model 3D i makieta AR gotowe',
                               text='Model bryłowy zgodny z PAB/PZT jest dostępny w panelu, także w AR na iPhonie.')
        folder = os.path.join(settings.BASE_DIR, 'private', 'inwestycje', 'pro-bikes', 'dokumenty')
        for i, fn in enumerate(sorted(os.listdir(folder))):
            if not fn.lower().endswith('.pdf'):
                continue
            inv.documents.create(title=doc_title(fn), category='projekt', order=0 if fn.startswith('PZT_') else i + 1,
                                 file=f'inwestycje/pro-bikes/dokumenty/{fn}', date=datetime.date(2026, 9, 18),
                                 size_bytes=os.path.getsize(os.path.join(folder, fn)))
        user, created = User.objects.get_or_create(username=o['login'])
        if o['haslo']:
            user.set_password(o['haslo'])
        user.is_staff = False
        user.save()
        inv.users.add(user)
        self.stdout.write(self.style.SUCCESS(f'Inwestycja {inv.slug}, konto {user.username} ({"nowe" if created else "istniejące"}).'))
