"""Modele Django dla strony MBT.

Dane edytujesz w panelu admina (/admin). Widoki czytają je przez ORM
(MBTApp/mbt_orm.py) z fallbackiem do mbt_data.py, więc kontrakt danych
(dict) jest zachowany — szablony działają bez zmian.
"""
from django.db import models


class Project(models.Model):
    """Realizacja (hala, magazyn, biurowiec...).

    Wielojęzyczność: atrybuty tekstowe (title, opis, czas, status, formula) mają
    pomocnicze pola JSON z mapą język→tekst, np. {"pl":"BTS Park","en":"BTS Park",...}.
    Szablon pobiera właściwy wariant przez gettext + fallback na polski.
    """

    TYPE_CHOICES = [
        ('realizacja-zrealizow', 'Zrealizowane'),
        ('realizacja-w-trakcie', 'W trakcie realizacji'),
    ]

    title = models.CharField('Tytuł (PL)', max_length=200)
    slug = models.SlugField('Slug (adres URL)', max_length=200, unique=True)
    type = models.CharField('Typ', max_length=40, choices=TYPE_CHOICES, default='realizacja-zrealizow')
    status = models.CharField('Status (PL)', max_length=80, default='Zrealizowane')
    czas = models.CharField('Czas realizacji (PL)', max_length=120, blank=True)
    formula = models.CharField('Formuła (PL)', max_length=120, blank=True)
    opis = models.TextField('Opis (specyfikacja) PL', blank=True)
    logo = models.CharField('Logo firmy (URL)', max_length=500, blank=True)
    hero = models.CharField('Zdjęcie główne (URL)', max_length=500, blank=True)
    gallery = models.JSONField('Galeria (lista URL-i)', default=list, blank=True)
    latitude = models.FloatField('Szerokość geogr. (Latitude)', null=True, blank=True, help_text='Np. 52.2297 dla Warszawy')
    longitude = models.FloatField('Długość geogr. (Longitude)', null=True, blank=True, help_text='Np. 21.0122 dla Warszawy')
    order = models.PositiveIntegerField('Kolejność', default=0)

    # Wielojęzyczność (JSON: {lang: text}). Puste = fallback na PL.
    t_title = models.JSONField('Tytuł — tłumaczenia', default=dict, blank=True,
                               help_text='JSON np. {"en":"...","de":"...","cs":"...","sk":"...","hu":"..."}')
    t_status = models.JSONField('Status — tłumaczenia', default=dict, blank=True)
    t_czas = models.JSONField('Czas realizacji — tłumaczenia', default=dict, blank=True)
    t_formula = models.JSONField('Formuła — tłumaczenia', default=dict, blank=True)
    t_opis = models.JSONField('Opis — tłumaczenia', default=dict, blank=True)

    class Meta:
        ordering = ['order', 'title']
        verbose_name = 'Realizacja'
        verbose_name_plural = 'Realizacje'

    def __str__(self):
        return self.title


class Job(models.Model):
    """Oferta pracy w dziale Kariera."""

    title = models.CharField('Stanowisko (PL)', max_length=200)
    slug = models.SlugField('Slug (adres URL)', max_length=200, unique=True)
    text = models.TextField('Treść oferty (PL)')
    order = models.PositiveIntegerField('Kolejność', default=0)

    # Wielojęzyczność (JSON: {lang: text}). Puste = fallback na PL.
    t_title = models.JSONField('Stanowisko — tłumaczenia', default=dict, blank=True,
                               help_text='JSON np. {"en":"...","de":"...","cs":"...","sk":"...","hu":"..."}')
    t_text = models.JSONField('Treść oferty — tłumaczenia', default=dict, blank=True)

    class Meta:
        ordering = ['order', 'title']
        verbose_name = 'Oferta pracy'
        verbose_name_plural = 'Oferty pracy'

    def __str__(self):
        return self.title


class Worker(models.Model):
    """Pracownik — sekcja Zespół."""

    name = models.CharField('Imię i nazwisko', max_length=200)
    position = models.CharField('Stanowisko (PL)', max_length=200)
    opis = models.TextField('Opis (PL)', blank=True)
    photo = models.CharField('Zdjęcie (URL)', max_length=500, blank=True)
    linkedin = models.URLField('LinkedIn (URL)', blank=True)
    order = models.PositiveIntegerField('Kolejność', default=0)

    # Wielojęzyczność (JSON: {lang: text}). Puste = fallback na PL.
    t_position = models.JSONField('Stanowisko — tłumaczenia', default=dict, blank=True,
                                  help_text='JSON np. {"en":"...","de":"...","cs":"...","sk":"...","hu":"..."}')
    t_opis = models.JSONField('Opis — tłumaczenia', default=dict, blank=True)

    class Meta:
        ordering = ['order', 'name']
        verbose_name = 'Pracownik'
        verbose_name_plural = 'Pracownicy'

    def __str__(self):
        return self.name


class Reference(models.Model):
    """Opinia klienta — sekcja Opinie."""

    firma = models.CharField('Firma', max_length=200)
    tresc = models.TextField('Treść opinii (PL)')
    osoba = models.CharField('Osoba (PL)', max_length=200, blank=True)
    stanowisko = models.CharField('Stanowisko (PL)', max_length=200, blank=True)
    order = models.PositiveIntegerField('Kolejność', default=0)

    # Wielojęzyczność (JSON: {lang: text}). Puste = fallback na PL.
    t_tresc = models.JSONField('Treść opinii — tłumaczenia', default=dict, blank=True,
                               help_text='JSON np. {"en":"...","de":"...","cs":"...","sk":"...","hu":"..."}')
    t_osoba = models.JSONField('Osoba — tłumaczenia', default=dict, blank=True)
    t_stanowisko = models.JSONField('Stanowisko — tłumaczenia', default=dict, blank=True)

    class Meta:
        ordering = ['order', 'firma']
        verbose_name = 'Opinia klienta'
        verbose_name_plural = 'Opinie klientów'

    def __str__(self):
        return self.firma


class Article(models.Model):
    """Artykuł na blogu."""

    title = models.CharField('Tytuł (PL)', max_length=300)
    slug = models.SlugField('Slug (adres URL)', max_length=300, unique=True)
    excerpt = models.CharField('Skrót (podgląd) PL', max_length=400, blank=True)
    text = models.TextField('Treść artykułu (PL)')
    image = models.CharField('Zdjęcie główne (URL)', max_length=500, blank=True)
    gallery = models.JSONField('Galeria (lista URL-i)', default=list, blank=True)
    published = models.BooleanField('Opublikowany', default=True)
    created = models.DateTimeField('Data dodania', auto_now_add=True)
    order = models.PositiveIntegerField('Kolejność', default=0)

    # Wielojęzyczność (JSON: {lang: text}). Puste = fallback na PL.
    t_title = models.JSONField('Tytuł — tłumaczenia', default=dict, blank=True,
                               help_text='JSON np. {"en":"...","de":"...","cs":"...","sk":"...","hu":"..."}')
    t_excerpt = models.JSONField('Skrót — tłumaczenia', default=dict, blank=True)
    t_text = models.JSONField('Treść artykułu — tłumaczenia', default=dict, blank=True)

    class Meta:
        ordering = ['-created']
        verbose_name = 'Artykuł'
        verbose_name_plural = 'Artykuły'

    def __str__(self):
        return self.title


class SiteConfig(models.Model):
    """Dane firmy (telefon, adresy, liczniki, social) — jeden rekord."""

    phone = models.CharField('Telefon', max_length=40, default='+48 881 444 333')
    phone_href = models.CharField('Telefon (href)', max_length=40, default='+48881444333')
    email = models.EmailField('E-mail', default='biuro@mbt.pl')
    hours = models.CharField('Godziny (krótko)', max_length=60, default='Pon - Pt / 8:00 - 16:00')
    hours_long = models.CharField('Godziny (długo)', max_length=60, default='Pon-Pt: 8:00 do 16:00')

    office_zabrze = models.CharField('Biuro Zabrze', max_length=200, default='Roosevelta 81, 41-800 Zabrze')
    office_katowice = models.CharField('Siedziba Katowice', max_length=200, default='Jankego 176/1A, 40-663 Katowice')
    office_krakow = models.CharField('Oddział Kraków', max_length=200, default='Zawiła 65, bud. X lok. 5, 30-390 Kraków')

    # Zdjęcia biur na stronie /kontakt/ (URL lub ścieżka statyczna)
    office_zabrze_photo = models.CharField('Zdjęcie biura Zabrze (URL)', max_length=500, blank=True,
                                           default='/static/img/mbt/o-nas-1.jpg')
    office_katowice_photo = models.CharField('Zdjęcie siedziby Katowice (URL)', max_length=500, blank=True,
                                             default='/static/img/mbt/o-nas-zespol.jpg')
    office_krakow_photo = models.CharField('Zdjęcie oddziału Kraków (URL)', max_length=500, blank=True,
                                           default='/static/img/mbt/o-nas-2.jpg')
    # 4. lokalizacja: "Twój plac budowy" (Twoja inwestycja)
    office_site_label = models.CharField('Plac budowy: nagłówek', max_length=120, blank=True,
                                         default='Twój plac budowy')
    office_site_adres = models.CharField('Plac budowy: adres', max_length=200, blank=True,
                                         default='Adres Twojej inwestycji')
    office_site_photo = models.CharField('Zdjęcie placu budowy (URL) - stare', max_length=500, blank=True,
                                         default='/static/img/mbt/DSC03738-scaled-c238f3f3.jpeg')
    office_site_gallery = models.JSONField('Galeria placu budowy (lista URL-i)', default=list, blank=True)

    nip = models.CharField('NIP', max_length=20, default='9542788822')
    regon = models.CharField('REGON', max_length=20, default='369557780')
    krs = models.CharField('KRS', max_length=20, default='0000720424')
    founded = models.CharField('Rok założenia', max_length=10, default='2005')
    tagline = models.CharField('Slogan', max_length=300, default='Z pasją budujemy Wasze biznesy. Jeden team – pełna realizacja. Od projektu aż po dach!')
    about_short = models.TextField('Opis firmy (stopka)', default='MBT Modern Building Team — generalny wykonawca hal magazynowych, produkcyjnych i usługowych. Terminowa budowa obiektów przemysłowych pod klucz.')

    # Tłumaczenia t_* (JSON {lang: text}) — używane gdy DB dostępne
    t_tagline = models.JSONField('Slogan — tłumaczenia', default=dict, blank=True,
                                help_text='JSON {pl: "...", en: "...", de: "...", cs: "...", sk: "...", hu: "..."}')
    t_about_short = models.JSONField('Opis firmy — tłumaczenia', default=dict, blank=True)
    t_counter_years_label = models.JSONField('Licznik "lata" — tłumaczenia', default=dict, blank=True)
    t_counter_projects_label = models.JSONField('Licznik "inwestycje" — tłumaczenia', default=dict, blank=True)
    t_counter_ontime_label = models.JSONField('Licznik "terminowość" — tłumaczenia', default=dict, blank=True)
    t_counter_brands_label = models.JSONField('Licznik "marki" — tłumaczenia', default=dict, blank=True)
    t_hours = models.JSONField('Godziny — tłumaczenia', default=dict, blank=True)
    t_hours_long = models.JSONField('Godziny długie — tłumaczenia', default=dict, blank=True)
    t_office_zabrze = models.JSONField('Biuro Zabrze — tłumaczenia', default=dict, blank=True)
    t_office_katowice = models.JSONField('Siedziba Katowice — tłumaczenia', default=dict, blank=True)
    t_office_krakow = models.JSONField('Oddział Kraków — tłumaczenia', default=dict, blank=True)

    counter_years = models.CharField('Licznik: lata', max_length=10, default='100%')
    counter_years_label = models.CharField('Licznik: lata (etykieta)', max_length=80, default='Zaangażowania')
    counter_projects = models.CharField('Licznik: inwestycje', max_length=10, default='100')
    counter_projects_label = models.CharField('Licznik: inwestycje (etykieta)', max_length=80, default='Zrealizowanych inwestycji')
    counter_ontime = models.CharField('Licznik: terminowość', max_length=10, default='100')
    counter_ontime_suffix = models.CharField('Licznik: terminowość (sufiks)', max_length=10, default='%')
    counter_ontime_label = models.CharField('Licznik: terminowość (etykieta)', max_length=80, default='Terminowości')
    counter_brands = models.CharField('Licznik: marki', max_length=10, default='16')
    counter_brands_label = models.CharField('Licznik: marki (etykieta)', max_length=80, default='Zaufanych marek')

    # Hero (Strona główna)
    hero_subtitle = models.CharField('Podtytuł hero', max_length=200, default='Z pasją budujemy Wasze biznesy')
    hero_title1 = models.CharField('Tytuł hero 1', max_length=200, default='Twój Generalny')
    hero_title2 = models.CharField('Tytuł hero 2', max_length=200, default='Wykonawca')
    hero_text = models.TextField('Tekst hero', default='Jeden team – pełna realizacja. <strong>Od projektu aż po dach!</strong> Budujemy hale magazynowe, produkcyjne i usługowe pod klucz.')

    t_hero_subtitle = models.JSONField('Podtytuł hero — tłum.', default=dict, blank=True)
    t_hero_title1 = models.JSONField('Tytuł hero 1 — tłum.', default=dict, blank=True)
    t_hero_title2 = models.JSONField('Tytuł hero 2 — tłum.', default=dict, blank=True)
    t_hero_text = models.JSONField('Tekst hero — tłum.', default=dict, blank=True)

    social_linkedin = models.URLField('LinkedIn', blank=True)
    social_youtube = models.URLField('YouTube', blank=True)
    social_facebook = models.URLField('Facebook', blank=True)
    social_instagram = models.URLField('Instagram', blank=True)

    # Film w tle strony głównej (hero) — URL wgranego pliku wideo
    hero_video = models.CharField('Film w tle (strona główna)', max_length=500, blank=True,
                                  help_text='Wgraj film MP4 (bez dźwięku, odtwarzany w pętli) — pojawi się zamiast zdjęcia w sekcji hero na stronie głównej.')

    class Meta:
        verbose_name = 'Dane firmy'
        verbose_name_plural = 'Dane firmy'

    def __str__(self):
        return 'Dane firmy (edytuj)'


def default_work_gallery():
    return [
        '/static/img/mbt/DSC03626-scaled-6f5bda4e.jpeg',
        '/static/img/mbt/DSC03726-scaled-04284a3e.jpeg',
        '/static/img/mbt/DSC03730-scaled-ee7d1094.jpeg',
        '/static/img/mbt/DSC03738-scaled-c238f3f3.jpeg',
        '/static/img/mbt/DSC03980-scaled-ea8b4933.jpeg',
        '/static/img/mbt/DJI_0174-scaled-5106e265.jpeg',
        '/static/img/mbt/DJI_0181-1-scaled-b366f7fb.jpeg',
        '/static/img/mbt/DJI_3-03272d0f.jpg',
    ]

class SitePhotos(models.Model):
    """Fotografie strony — każda podmienialna z poziomu admina (upload na R2).

    Jedno pole = jedno miejsce na stronie/podstronie. Puste pole = brak
    podmiany (używana domyślna ścieżka statyczna). Wzorzec jak SiteConfig.
    """

    home_hero_bg = models.CharField('Hero — tło/poszerzenie strony głównej', max_length=500, blank=True, default='/static/img/hero/hero_bg_3_1.webp')
    home_att8 = models.CharField('Oferta — zdjęcie zakładki Generalne Wykonawstwo', max_length=500, blank=True, default='https://media.mbt.pl/uploads/a8d6d2908191.webp')
    home_o_nas_2 = models.CharField('Dlaczego MBT — zdjęcie sekcji (o-nas-2)', max_length=500, blank=True, default='/static/img/mbt/o-nas-2.jpg')
    home_o_nas_zespol = models.CharField('Sekcja zespołu — tło/grupa (o-nas-zespol)', max_length=500, blank=True, default='https://media.mbt.pl/uploads/c4f9f468d740.webp')
    home_realizacja = models.CharField('Realizacje na stronie głównej — karta (eurosleeve)', max_length=500, blank=True, default='/static/img/mbt/realizacja-eurosleeve.jpg')
    home_bg_why = models.CharField('Tło sekcji Oferta (why-bg3-1)', max_length=500, blank=True, default='/static/img/bg/why-bg3-1.png')
    home_bg_cta = models.CharField('Tło sekcji CTA „Wyceń projekt" (cta-bg3-1)', max_length=500, blank=True, default='/static/img/bg/cta-bg3-1.png')
    home_bg_contact = models.CharField('Tło sekcji kontakt/aktualności (contact-bg3-1)', max_length=500, blank=True, default='/static/img/bg/contact-bg3-1.png')
    home_client_group = models.CharField('Opinie klientów — zdjęcie grupy (client_group_1-2)', max_length=500, blank=True, default='')
    home_testi_2 = models.CharField('Opinie klientów — zdjęcie (testi_2_2)', max_length=500, blank=True, default='/static/img/testimonial/testi_2_2.png')
    work_gallery = models.JSONField('Galeria pracy', default=default_work_gallery, blank=True)
    about_1 = models.CharField('O nas — zdjęcie główne (o-nas-1)', max_length=500, blank=True, default='/static/img/mbt/o-nas-1.jpg')
    service_1 = models.CharField('Oferta — zdjęcie 1 (Eurosleeve)', max_length=500, blank=True, default='/static/img/mbt/Eurosleeve-10-scaled-fd8f7247.jpg')
    service_2 = models.CharField('Oferta — zdjęcie 2 (budowa)', max_length=500, blank=True, default='/static/img/mbt/IMG_20220722_102326-scaled-1-fdde92f8.jpg')
    gw_hero = models.CharField('GW — tło hero (ATT-8)', max_length=500, blank=True, default='https://media.mbt.pl/uploads/41003d4cca6e.webp')
    gw_1 = models.CharField('GW — zdjęcie 1 (ATT-1)', max_length=500, blank=True, default='/static/img/mbt/ZREALIZOWANE-ATT-1-scaled-f12dacac.jpg')
    gw_2 = models.CharField('GW — zdjęcie 2 (ATT-3)', max_length=500, blank=True, default='/static/img/mbt/ZREALIZOWANE-ATT-3-scaled-b0f20287.jpg')
    gw_3 = models.CharField('GW — zdjęcie 3 (ATT-4)', max_length=500, blank=True, default='https://media.mbt.pl/uploads/a8d6d2908191.webp')
    gw_4 = models.CharField('GW — zdjęcie 4 (ATT-5)', max_length=500, blank=True, default='/static/img/mbt/ZREALIZOWANE-ATT-5-scaled-b27ef1aa.jpg')
    gw_5 = models.CharField('GW — zdjęcie 5 (ATT-6)', max_length=500, blank=True, default='/static/img/mbt/ZREALIZOWANE-ATT-6-scaled-e17253f9.jpg')
    gw_6 = models.CharField('GW — zdjęcie 6 (Fronton-1)', max_length=500, blank=True, default='/static/img/mbt/Fronton-1-scaled-42981731.jpg')
    gw_7 = models.CharField('GW — zdjęcie 7 (Fronton-2)', max_length=500, blank=True, default='/static/img/mbt/Fronton-2-scaled-de057284.jpg')
    gw_8 = models.CharField('GW — zdjęcie 8 (Huber)', max_length=500, blank=True, default='/static/img/mbt/Huber-6-scaled-b00b8b23.jpg')
    gw_9 = models.CharField('GW — zdjęcie 9 (3-2)', max_length=500, blank=True, default='/static/img/mbt/3-2-scaled-38947c85.jpg')
    gw_10 = models.CharField('GW — zdjęcie 10 (BREEAM)', max_length=500, blank=True, default='/static/img/mbt/breem-e659b8f2.jpg')
    gw_11 = models.CharField('GW — zdjęcie 11 (hala)', max_length=500, blank=True, default='/static/img/mbt/hala-1024x672-eb7144c9.jpg')
    gw_12 = models.CharField('GW — zdjęcie 12 (Stokado)', max_length=500, blank=True, default='/static/img/mbt/realizacja-stokado.jpg')
    bg_header = models.CharField('Tło nagłówka (header-1-bg)', max_length=500, blank=True, default='/static/img/bg/header-1-bg.png')
    bg_footer = models.CharField('Tło stopki (footer-bg1-1)', max_length=500, blank=True, default='/static/img/bg/footer-bg1-1.png')
    bg_breadcrumb = models.CharField('Tło breadcrumb / podstron (breadcrumb-bg)', max_length=500, blank=True, default='/static/img/bg/breadcrumb-bg.png')

    # Podstrony Ofertowe (Landing Pages)
    hale_przemyslowe_hero = models.CharField('Hale Przem. — hero', max_length=500, blank=True, default='https://media.mbt.pl/uploads/41003d4cca6e.webp')
    hale_przemyslowe_1 = models.CharField('Hale Przem. — zdjęcie 1', max_length=500, blank=True, default='https://media.mbt.pl/uploads/a8d6d2908191.webp')
    hale_przemyslowe_2 = models.CharField('Hale Przem. — zdjęcie 2 (ESG)', max_length=500, blank=True, default='/static/img/mbt/breem-e659b8f2.jpg')

    hale_magazynowe_hero = models.CharField('Hale Magaz. — hero', max_length=500, blank=True, default='https://media.mbt.pl/uploads/1648f91ebdc2.webp')
    hale_magazynowe_1 = models.CharField('Hale Magaz. — zdjęcie 1', max_length=500, blank=True, default='/static/img/mbt/LessMess-4-18feb603.jpg')

    obiekty_komercyjne_hero = models.CharField('Obiekty Komercyjne — hero', max_length=500, blank=True, default='https://media.mbt.pl/uploads/04bfb07ae41b.webp')
    obiekty_komercyjne_1 = models.CharField('Obiekty Komercyjne — zdjęcie 1', max_length=500, blank=True, default='/static/img/mbt/CANPACK-BSS-LAB-w-Brzesku-1-1-ee4bd957.jpg')
    obiekty_komercyjne_2 = models.CharField('Obiekty Komercyjne — zdjęcie 2 (wnętrza)', max_length=500, blank=True, default='/static/img/mbt/3-2-scaled-38947c85.jpg')

    general_contracting_1 = models.CharField('Generalne Wykonawstwo — magazyny', max_length=500, blank=True, default='/static/img/mbt/LessMess-1-3370ce84.jpg')
    general_contracting_2 = models.CharField('Generalne Wykonawstwo — self storage', max_length=500, blank=True, default='/static/img/mbt/realizacja-stokado.jpg')

    class Meta:
        verbose_name = 'Zdjęcia strony'
        verbose_name_plural = 'Zdjęcia strony'

    def __str__(self):
        return 'Zdjęcia strony (edytuj)'


# ============================================================
# Oznakowanie budowy — szablony banerów
# ============================================================

class BannerTemplate(models.Model):
    """Szablon banera (np. 2m×1m) — użytkownik wgrywa plik PNG/JPG z projektem,
    określa miejsce na logo. System nakłada logo kierownika na szablon."""

    SIZE_CHOICES = [
        ('200x100', '2 m × 1 m (banner standard)'),
        ('250x100', '2,5 m × 1 m'),
        ('300x100', '3 m × 1 m'),
        ('400x100', '4 m × 1 m'),
        ('400x200', '4 m × 2 m'),
        ('250x150_bhp', 'Baner BHP (2,5 m × 1,5 m)'),
        ('bioz', 'Tablica BIOZ'),
        ('informacyjna', 'Tablica informacyjna'),
        ('200x100_apology', 'Baner „Przepraszamy za utrudnienia" (2 m × 1 m)'),
        ('300x100_apology', 'Baner „Przepraszamy za utrudnienia" (3 m × 1 m)'),
        ('600x200_billboard', 'Billboard (6 m × 2 m)'),
        ('znak_wjazd_logo', 'Znak: Wjazd na budowę (z logiem)'),
        ('znak_wjazd_bez', 'Znak: Wjazd na budowę (bez loga)'),
        ('znak_biuro_logo', 'Znak: Biuro budowy (z logiem)'),
        ('znak_biuro_bez', 'Znak: Biuro budowy (bez loga)'),
        ('znak_kierunek_prawo', 'Znak kierunkowy: Prawo'),
        ('znak_kierunek_lewo', 'Znak kierunkowy: Lewo'),
        ('znak_kierunek_prosto', 'Znak kierunkowy: Prosto / Bez strzałek'),
    ]

    slug = models.SlugField('Slug', max_length=80, unique=True,
                            help_text='Identyfikator URL — np. "banner-2m", "apology"')
    title = models.CharField('Nazwa', max_length=120,
                             help_text='Np. „Banner 2 m × 1 m", „Przepraszamy za utrudnienia"')
    size = models.CharField('Rozmiar', max_length=20, choices=SIZE_CHOICES)
    template_image = models.FileField(
        'Plik szablonu (PNG/JPG)',
        upload_to='oznakowanie/szablony/',
        help_text='Szablon bez logo (dla personalizowanych) lub gotowy plik (dla ogólnych)',
    )
    is_personalized = models.BooleanField(
        'Czy personalizowany?', default=False,
        help_text='Zaznacz, jeśli to baner 2x1 lub 3x1 z miejscem na logo'
    )
    description = models.TextField('Opis (dla kierownika)', blank=True)
    is_active = models.BooleanField('Aktywny', default=True)
    order = models.PositiveSmallIntegerField('Kolejność', default=0)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    # tłumaczenia
    t_title = models.JSONField('Nazwa — tłumaczenia', default=dict, blank=True,
                               help_text='JSON {pl: "...", en: "...", de: "...", cs: "...", sk: "...", hu: "..."}')
    t_description = models.JSONField('Opis — tłumaczenia', default=dict, blank=True)

    class Meta:
        verbose_name = 'Szablon banera'
        verbose_name_plural = 'Szablony banerów'
        ordering = ['order', 'id']

    def __str__(self):
        return self.title


class BannerDownload(models.Model):
    """Log pobrania banera przez kierownika."""

    user = models.ForeignKey(
        'auth.User',
        on_delete=models.SET_NULL,
        null=True,
        related_name='banner_downloads',
        verbose_name='Kierownik',
    )
    user_email = models.EmailField('Email (kopia)', max_length=200,
                                   help_text='Kopia email — zostaje nawet po usunięciu usera')
    template = models.ForeignKey(
        BannerTemplate,
        on_delete=models.SET_NULL,
        null=True,
        related_name='downloads',
        verbose_name='Szablon',
    )
    template_title_snapshot = models.CharField('Nazwa szablonu (kopia)', max_length=200)
    downloaded_at = models.DateTimeField(auto_now_add=True, verbose_name='Data pobrania')
    ip_address = models.GenericIPAddressField('IP', null=True, blank=True)
    user_agent = models.CharField('User Agent', max_length=500, blank=True)

    class Meta:
        verbose_name = 'Pobranie banera'
        verbose_name_plural = 'Pobrania banerów'
        ordering = ['-downloaded_at']

    def __str__(self):
        return f'{self.user_email} → {self.template_title_snapshot} @ {self.downloaded_at:%Y-%m-%d %H:%M}'


class UserProfile(models.Model):
    """Profil użytkownika — flaga wymuszenia zmiany hasła przy pierwszym logowaniu."""

    user = models.OneToOneField(
        'auth.User',
        on_delete=models.CASCADE,
        related_name='profile',
        verbose_name='Użytkownik',
    )
    must_change_password = models.BooleanField(
        'Wymuś zmianę hasła przy pierwszym logowaniu',
        default=True,
    )
    is_kierownik = models.BooleanField(
        'Kierownik budowy (dostęp do /oznakowanie-budowy/)',
        default=False,
    )
    last_password_change = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'Profil użytkownika'
        verbose_name_plural = 'Profile użytkowników'

    def __str__(self):
        return f'Profil: {self.user.username}'


class SalesRepresentative(models.Model):
    """Handlowiec — sekcja kontakt i strona główna."""

    name = models.CharField('Imię i nazwisko', max_length=200)
    position = models.CharField('Stanowisko / Dział (PL)', max_length=200, default='Dział Handlowy')
    email = models.EmailField('E-mail')
    phone = models.CharField('Telefon', max_length=50, blank=True)
    photo = models.CharField('Zdjęcie (URL)', max_length=500, blank=True)
    order = models.PositiveIntegerField('Kolejność', default=0)

    # Wielojęzyczność (JSON: {lang: text}). Puste = fallback na PL.
    t_position = models.JSONField('Stanowisko — tłumaczenia', default=dict, blank=True,
                                  help_text='JSON np. {"en":"...","de":"...","cs":"...","sk":"...","hu":"..."}')

    class Meta:
        ordering = ['order', 'name']
        verbose_name = 'Handlowiec'
        verbose_name_plural = 'Handlowcy'

    def __str__(self):
        return self.name

class Award(models.Model):
    """Nagrody / Wyróżnienia / Partnerstwa — strona główna i o nas."""
    name = models.CharField('Nazwa', max_length=200)
    image = models.CharField('Logotyp (URL)', max_length=500, blank=True)
    order = models.PositiveIntegerField('Kolejność', default=0)
    is_active = models.BooleanField('Aktywne', default=True)

    class Meta:
        ordering = ['order', 'name']
        verbose_name = 'Wyróżnienie / Partnerstwo'
        verbose_name_plural = 'Wyróżnienia i Partnerstwa'

    def __str__(self):
        return self.name


class TrustedBrand(models.Model):
    """Logotypy marek w sekcji „Zaufali nam" na stronie głównej."""
    name = models.CharField('Nazwa', max_length=200)
    image = models.CharField('Logotyp (URL)', max_length=500, blank=True)
    order = models.PositiveIntegerField('Kolejność', default=0)
    is_active = models.BooleanField('Aktywne', default=True)

    class Meta:
        ordering = ['order', 'name']
        verbose_name = 'Marka (Zaufali nam)'
        verbose_name_plural = 'Zaufali nam (logotypy)'

    def __str__(self):
        return self.name


class Sector(models.Model):
    """Sektor B2B (np. Hale przemysłowe) — sekcja Nasze specjalizacje na stronie GW."""

    title = models.CharField('Nazwa sektora (PL)', max_length=200)
    slug = models.CharField('Slug (dla URL)', max_length=200, help_text='np. konstrukcje-stalowe', blank=True)
    view_name = models.CharField('Nazwa widoku', max_length=100, default='sectorDetail', help_text='np. sectorDetail, halePrzemyslowe')
    opis = models.TextField('Opis (PL)')
    icon = models.CharField('Ikona (klasa RemixIcon)', max_length=100, default='ri-building-2-line')
    image = models.CharField('Zdjęcie (URL)', max_length=500, blank=True)
    order = models.PositiveIntegerField('Kolejność', default=0)

    # Wielojęzyczność
    t_title = models.JSONField('Nazwa — tłumaczenia', default=dict, blank=True)
    t_opis = models.JSONField('Opis — tłumaczenia', default=dict, blank=True)

    class Meta:
        ordering = ['order']
        verbose_name = 'Sektor B2B'
        verbose_name_plural = 'Sektory B2B (Nasze Specjalizacje)'

    def __str__(self):
        return self.title


class SurveyResponse(models.Model):
    """Odpowiedź na Ankietę Wizerunkową MBT (/ankieta-wizerunek/)."""

    created_at = models.DateTimeField('Data wysłania', auto_now_add=True)
    company_name = models.CharField('Firma', max_length=300, blank=True)
    person_name = models.CharField('Imię i nazwisko', max_length=300, blank=True)
    answers = models.JSONField(
        'Odpowiedzi', default=list, blank=True,
        help_text='Lista {"question": ..., "answer": ...} w kolejności pytań',
    )
    email_sent = models.BooleanField('Mail wysłany', default=False)
    ip_address = models.GenericIPAddressField('IP', null=True, blank=True)
    user_agent = models.CharField('User Agent', max_length=500, blank=True)

    class Meta:
        verbose_name = 'Odpowiedź na ankietę wizerunkową'
        verbose_name_plural = 'Ankieta wizerunkowa — odpowiedzi'
        ordering = ['-created_at']

    def __str__(self):
        who = self.company_name or self.person_name or 'anonimowo'
        return f'{who} — {self.created_at:%Y-%m-%d %H:%M}'


# ============================================================
# PANEL INWESTYCJI (/panel-inwestycji/) — strefa inwestora
# ============================================================
# Inwestor loguje się zwykłym kontem Django (bez is_staff) i widzi tylko
# inwestycje, do których ma dostęp (Investment.users). Konta z is_staff
# widzą wszystkie inwestycje. Treści edytuje się w CMS (/admin/).
#
# Pola plików (dokumenty, model AR) przyjmują:
#   * pełny URL (https://…) — plik na R2, panel przekierowuje po sprawdzeniu dostępu,
#   * ścieżkę względną do katalogu MBTWebsite/private/ — plik w repozytorium,
#     panel wysyła go sam (limit odpowiedzi Vercel: 4,5 MB).

def _reject_public_media(obj, fields):
    """Panel inwestycji: pliki nie mogą leżeć w publicznym magazynie (media.mbt.pl / R2)."""
    from django.core.exceptions import ValidationError
    from MBTApp.storage import is_public_media_url
    errors = {f: 'Ten adres jest publiczny (media.mbt.pl / R2) — każdy może go pobrać. '
                 'Użyj przycisku „Wgraj do prywatnego magazynu” albo podaj ścieżkę w MBTWebsite/private/.'
              for f in fields if is_public_media_url(getattr(obj, f, ''))}
    if errors:
        raise ValidationError(errors)


class Investment(models.Model):
    STATUS_CHOICES = [
        ('przygotowanie', 'Przygotowanie inwestycji'),
        ('projekt', 'Projektowanie'),
        ('budowa', 'Budowa w toku'),
        ('odbiory', 'Odbiory'),
        ('zakonczona', 'Zakończona'),
    ]

    name = models.CharField('Nazwa inwestycji', max_length=200)
    slug = models.SlugField('Adres w panelu', max_length=120, unique=True,
                            help_text='Np. pro-bikes → /panel-inwestycji/pro-bikes/')
    investor_name = models.CharField('Inwestor', max_length=200, blank=True)
    investor_logo = models.CharField('Logo inwestora (URL)', max_length=500, blank=True,
                                     help_text='Najlepiej jasne logo na przezroczystym tle (nagłówek jest granatowy).')
    subtitle = models.CharField('Podtytuł', max_length=250, blank=True,
                                help_text='Np. Budynek biurowo-magazynowy')
    location = models.CharField('Lokalizacja', max_length=250, blank=True)
    map_query = models.CharField('Mapa — zapytanie Google Maps', max_length=250, blank=True,
                                 help_text='Np. Kokotów, gmina Wieliczka. Puste = bez mapy.')
    description = models.TextField('Opis inwestycji', blank=True)
    status = models.CharField('Etap', max_length=20, choices=STATUS_CHOICES, default='projekt')
    start_date = models.DateField('Planowany start budowy', null=True, blank=True)
    end_date = models.DateField('Planowane zakończenie', null=True, blank=True)
    hero_image = models.CharField('Zdjęcie / wizualizacja w nagłówku (URL)', max_length=500, blank=True)

    model_web = models.CharField('Model 3D do przeglądarki (.bin)', max_length=500, blank=True,
                                 help_text='Plik z export_ar_usdz.py (PRO_BIKES_web_1-200.bin).')
    model_usdz = models.CharField('Model AR dla iPhone (.usdz)', max_length=500, blank=True)
    model_scale = models.CharField('Skala makiety AR', max_length=20, blank=True, default='1:200')

    contact_name = models.CharField('Opiekun inwestycji — imię i nazwisko', max_length=120, blank=True)
    contact_role = models.CharField('Opiekun — stanowisko', max_length=120, blank=True)
    contact_phone = models.CharField('Opiekun — telefon', max_length=40, blank=True)
    contact_email = models.EmailField('Opiekun — e-mail', blank=True)

    users = models.ManyToManyField('auth.User', blank=True, related_name='investments',
                                   verbose_name='Konta inwestora z dostępem',
                                   help_text='Te konta widzą tylko tę inwestycję. Administratorzy (is_staff) widzą wszystkie.')
    is_active = models.BooleanField('Widoczna w panelu', default=True)
    order = models.PositiveIntegerField('Kolejność', default=0)
    updated_at = models.DateTimeField('Ostatnia zmiana', auto_now=True)

    class Meta:
        ordering = ['order', 'name']
        verbose_name = 'Inwestycja (panel inwestora)'
        verbose_name_plural = 'Inwestycje (panel inwestora)'

    def __str__(self):
        return self.name

    def clean(self):
        super().clean()
        _reject_public_media(self, ('model_web', 'model_usdz'))

    def can_view(self, user):
        if not (user and user.is_authenticated and user.is_active):
            return False
        if user.is_staff:
            return True
        return self.is_active and self.users.filter(pk=user.pk).exists()

    @property
    def progress(self):
        """Postęp całkowity = średnia postępu etapów ważona ich wagą."""
        stages = list(self.stages.all())
        total = sum(s.weight for s in stages)
        if not total:
            return 0
        return round(sum(s.weight * s.effective_progress for s in stages) / total)


class InvestmentFact(models.Model):
    investment = models.ForeignKey(Investment, on_delete=models.CASCADE, related_name='facts')
    group = models.CharField('Grupa', max_length=80, default='Budynek',
                             help_text='Np. Działka i teren, Budynek, Projekt')
    label = models.CharField('Parametr', max_length=120)
    value = models.CharField('Wartość', max_length=250)
    highlight = models.BooleanField('Pokaż jako kafelek na górze', default=False)
    short_value = models.CharField('Wartość na kafelku', max_length=40, blank=True,
                                   help_text='Krótka wersja do kafelka, np. „10” zamiast pełnego opisu. Puste = pełna wartość.')
    order = models.PositiveIntegerField('Kolejność', default=0)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'Parametr inwestycji'
        verbose_name_plural = 'Karta inwestycji — parametry'

    def __str__(self):
        return f'{self.label}: {self.value}'


class InvestmentStage(models.Model):
    STATUS_CHOICES = [
        ('planowany', 'Planowany'),
        ('w_toku', 'W toku'),
        ('zakonczony', 'Zakończony'),
    ]
    investment = models.ForeignKey(Investment, on_delete=models.CASCADE, related_name='stages')
    name = models.CharField('Etap', max_length=150)
    description = models.CharField('Opis', max_length=300, blank=True)
    status = models.CharField('Status', max_length=20, choices=STATUS_CHOICES, default='planowany')
    progress = models.PositiveSmallIntegerField('Postęp etapu %', default=0,
                                                help_text='Używany dla etapu „W toku”. Zakończony = 100%.')
    weight = models.PositiveSmallIntegerField('Waga w postępie całkowitym', default=1)
    date_start = models.DateField('Początek', null=True, blank=True)
    date_end = models.DateField('Koniec', null=True, blank=True)
    order = models.PositiveIntegerField('Kolejność', default=0)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'Etap'
        verbose_name_plural = 'Harmonogram — etapy'

    def __str__(self):
        return self.name

    @property
    def effective_progress(self):
        if self.status == 'zakonczony':
            return 100
        if self.status == 'planowany':
            return 0
        return min(max(self.progress, 0), 100)


class InvestmentUpdate(models.Model):
    investment = models.ForeignKey(Investment, on_delete=models.CASCADE, related_name='updates')
    date = models.DateField('Data')
    title = models.CharField('Tytuł', max_length=200)
    text = models.TextField('Treść', blank=True)
    photos = models.JSONField('Zdjęcia (lista URL-i)', default=list, blank=True)

    class Meta:
        ordering = ['-date', '-id']
        verbose_name = 'Aktualność z budowy'
        verbose_name_plural = 'Postęp budowy — aktualności'

    def __str__(self):
        return f'{self.date:%d.%m.%Y} — {self.title}'


class InvestmentDocument(models.Model):
    CATEGORY_CHOICES = [
        ('projekt', 'Projekt i rysunki'),
        ('umowy', 'Umowy i aneksy'),
        ('harmonogram', 'Harmonogramy'),
        ('protokoly', 'Protokoły i odbiory'),
        ('pozwolenia', 'Pozwolenia i decyzje'),
        ('inne', 'Inne'),
    ]
    investment = models.ForeignKey(Investment, on_delete=models.CASCADE, related_name='documents')
    title = models.CharField('Nazwa dokumentu', max_length=200)
    category = models.CharField('Kategoria', max_length=20, choices=CATEGORY_CHOICES, default='projekt')
    file = models.CharField('Plik', max_length=500,
                            help_text='Wgraj plik przyciskiem obok — trafi do prywatnego magazynu (wpis „r2:…”). '
                                      'Można też podać ścieżkę w katalogu MBTWebsite/private/. '
                                      'Nie używaj adresów media.mbt.pl — ten magazyn jest publiczny.')
    date = models.DateField('Data dokumentu', null=True, blank=True)
    note = models.CharField('Opis', max_length=250, blank=True)
    size_bytes = models.PositiveIntegerField('Rozmiar (bajty)', null=True, blank=True)
    order = models.PositiveIntegerField('Kolejność', default=0)

    class Meta:
        ordering = ['category', 'order', 'title']
        verbose_name = 'Dokument'
        verbose_name_plural = 'Dokumenty'

    def __str__(self):
        return self.title

    def clean(self):
        super().clean()
        _reject_public_media(self, ('file',))

    @property
    def extension(self):
        import os
        return os.path.splitext(self.file.split('?')[0])[1].lstrip('.').upper() or 'PLIK'


class InvestmentVisual(models.Model):
    KIND_CHOICES = [
        ('wizualizacja', 'Wizualizacja'),
        ('zdjecie', 'Zdjęcie z budowy'),
        ('dron', 'Ujęcie z drona'),
    ]
    investment = models.ForeignKey(Investment, on_delete=models.CASCADE, related_name='visuals')
    title = models.CharField('Podpis', max_length=200, blank=True)
    kind = models.CharField('Rodzaj', max_length=20, choices=KIND_CHOICES, default='wizualizacja')
    image = models.CharField('Obraz (URL)', max_length=500)
    order = models.PositiveIntegerField('Kolejność', default=0)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'Wizualizacja / zdjęcie'
        verbose_name_plural = 'Wizualizacje i zdjęcia'

    def __str__(self):
        return self.title or self.image


class InvestorLoginAttempt(models.Model):
    """Nieudane logowania do panelu inwestycji — blokada po serii prób."""
    username = models.CharField(max_length=150, db_index=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = 'Nieudane logowanie (panel inwestycji)'
        verbose_name_plural = 'Nieudane logowania (panel inwestycji)'


class InvestorSession(models.Model):
    """Zalogowane urządzenie w panelu inwestycji.

    Sesja Django jest w podpisanym ciasteczku, więc sama nie da się unieważnić.
    Ten wpis jest sprawdzany przy każdym wejściu do panelu: wylogowanie,
    „wyloguj ze wszystkich urządzeń” albo unieważnienie w CMS działa od razu.
    """
    user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='investor_sessions',
                             verbose_name='Użytkownik')
    key = models.CharField(max_length=64, unique=True, editable=False)
    device_id = models.CharField('Urządzenie', max_length=64, db_index=True, blank=True)
    is_app = models.BooleanField('Aplikacja z ekranu głównego', default=False)
    ip_address = models.GenericIPAddressField('IP', null=True, blank=True)
    user_agent = models.CharField('Przeglądarka', max_length=300, blank=True)
    created_at = models.DateTimeField('Zalogowano', auto_now_add=True)
    last_seen = models.DateTimeField('Ostatnio aktywna', auto_now_add=True)
    expires_at = models.DateTimeField('Wygasa')
    revoked_at = models.DateTimeField('Unieważniona', null=True, blank=True)

    class Meta:
        ordering = ['-last_seen']
        verbose_name = 'Sesja inwestora'
        verbose_name_plural = 'Sesje inwestorów (urządzenia)'

    def __str__(self):
        return f'{self.user} · {self.device_label}'

    @property
    def is_active(self):
        from django.utils import timezone
        return self.revoked_at is None and self.expires_at > timezone.now()

    @property
    def device_label(self):
        ua = self.user_agent or ''
        if 'iPhone' in ua:
            dev = 'iPhone'
        elif 'iPad' in ua:
            dev = 'iPad'
        elif 'Android' in ua:
            dev = 'Android'
        elif 'Macintosh' in ua:
            dev = 'Mac'
        elif 'Windows' in ua:
            dev = 'Windows'
        elif 'Linux' in ua:
            dev = 'Linux'
        else:
            dev = 'Urządzenie'
        return f'{dev} · {"aplikacja" if self.is_app else "przeglądarka"}'


class InvestorAccessLog(models.Model):
    """Dziennik dostępu do panelu inwestycji: logowania i pobrania plików."""
    ACTION_CHOICES = [
        ('login', 'Logowanie'),
        ('login_new_device', 'Logowanie z nowego urządzenia'),
        ('logout', 'Wylogowanie'),
        ('logout_all', 'Wylogowanie ze wszystkich urządzeń'),
        ('revoked', 'Sesja unieważniona'),
        ('view', 'Otwarcie panelu'),
        ('download', 'Pobranie dokumentu'),
        ('preview', 'Podgląd dokumentu'),
        ('model_ar', 'Model AR'),
        ('rate_limited', 'Zablokowane — za dużo pobrań'),
    ]
    created_at = models.DateTimeField('Kiedy', auto_now_add=True, db_index=True)
    user = models.ForeignKey('auth.User', on_delete=models.SET_NULL, null=True, blank=True,
                             related_name='investor_access_logs', verbose_name='Użytkownik')
    username = models.CharField('Login', max_length=150, blank=True)
    action = models.CharField('Zdarzenie', max_length=20, choices=ACTION_CHOICES, db_index=True)
    investment = models.ForeignKey(Investment, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name='access_logs', verbose_name='Inwestycja')
    document = models.ForeignKey(InvestmentDocument, on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name='access_logs', verbose_name='Dokument')
    detail = models.CharField('Szczegóły', max_length=300, blank=True)
    ip_address = models.GenericIPAddressField('IP', null=True, blank=True)
    user_agent = models.CharField('Przeglądarka', max_length=300, blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Wpis dziennika (panel inwestycji)'
        verbose_name_plural = 'Dziennik dostępu (panel inwestycji)'

    def __str__(self):
        return f'{self.created_at:%Y-%m-%d %H:%M} {self.username} {self.get_action_display()}'
