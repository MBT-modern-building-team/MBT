"""Testy panelu inwestycji (/panel-inwestycji/): logowanie, izolacja inwestorów, pliki."""
from django.contrib.auth.models import User
from django.test import TestCase, override_settings

from MBTApp.inwestycjeViews import MAX_FAILED
from MBTApp.models import Investment, InvestmentDocument, InvestorLoginAttempt

PW = 'Haslo-testowe-123'


@override_settings(SECURE_SSL_REDIRECT=False)
class PanelInwestycjiTests(TestCase):
    def setUp(self):
        self.inv_a = Investment.objects.create(
            name='Inwestycja A', slug='inwestycja-a',
            model_usdz='inwestycje/pro-bikes/PRO_BIKES_AR_1-200.usdz',
            model_web='inwestycje/pro-bikes/PRO_BIKES_web_1-200.bin')
        self.inv_b = Investment.objects.create(name='Inwestycja B', slug='inwestycja-b')
        self.doc_a = InvestmentDocument.objects.create(
            investment=self.inv_a, title='PZT', file='inwestycje/pro-bikes/dokumenty/PZT_2026.09.18.pdf')
        self.doc_b = InvestmentDocument.objects.create(
            investment=self.inv_b, title='Umowa B', file='inwestycje/pro-bikes/dokumenty/PZT_2026.09.18.pdf')
        self.inwestor_a = User.objects.create_user('inwestor-a', password=PW)
        self.inwestor_b = User.objects.create_user('inwestor-b', password=PW)
        self.inv_a.users.add(self.inwestor_a)
        self.inv_b.users.add(self.inwestor_b)
        self.admin = User.objects.create_user('admin-mbt', password=PW, is_staff=True)

    def login(self, user, client=None, app=False):
        """Logowanie prawdziwym formularzem — tworzy wpis sesji panelu (InvestorSession)."""
        c = client or self.client
        r = c.post('/panel-inwestycji/', {'username': user.username, 'password': PW, 'app': '1' if app else ''})
        assert r.status_code == 302, r.status_code
        return c

    # ---------- logowanie ----------
    def test_anonim_przekierowany_do_logowania(self):
        r = self.client.get('/panel-inwestycji/inwestycja-a/')
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r['Location'].startswith('/panel-inwestycji/?next='))
        r = self.client.get('/panel-inwestycji/inwestycja-a/model.usdz')
        self.assertEqual(r.status_code, 302)

    def test_strona_logowania(self):
        r = self.client.get('/panel-inwestycji/')
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'Panel inwestycji')
        self.assertIn('no-store', r['Cache-Control'])

    def test_logowanie_inwestora_prowadzi_do_jego_inwestycji(self):
        r = self.client.post('/panel-inwestycji/', {'username': 'inwestor-a', 'password': PW})
        self.assertEqual(r.status_code, 302)
        r = self.client.get('/panel-inwestycji/')
        self.assertRedirects(r, '/panel-inwestycji/inwestycja-a/', fetch_redirect_response=False)

    def test_bledne_haslo_i_blokada(self):
        for _ in range(MAX_FAILED):
            r = self.client.post('/panel-inwestycji/', {'username': 'inwestor-a', 'password': 'zle'})
            self.assertEqual(r.status_code, 401)
        r = self.client.post('/panel-inwestycji/', {'username': 'inwestor-a', 'password': PW})
        self.assertEqual(r.status_code, 429)        # nawet poprawne hasło jest blokowane
        self.assertFalse('_auth_user_id' in self.client.session)

    def test_udane_logowanie_czysci_licznik(self):
        self.client.post('/panel-inwestycji/', {'username': 'inwestor-a', 'password': 'zle'})
        self.client.post('/panel-inwestycji/', {'username': 'inwestor-a', 'password': PW})
        self.assertFalse(InvestorLoginAttempt.objects.filter(username='inwestor-a').exists())

    def test_next_tylko_w_panelu(self):
        r = self.client.post('/panel-inwestycji/', {'username': 'inwestor-a', 'password': PW,
                                                     'next': 'https://zly-serwis.example/'})
        self.assertEqual(r['Location'], '/panel-inwestycji/')

    def test_wylogowanie(self):
        self.login(self.inwestor_a)
        r = self.client.post('/panel-inwestycji/wyloguj/')
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.client.get('/panel-inwestycji/inwestycja-a/').status_code, 302)

    # ---------- izolacja inwestorów ----------
    def test_inwestor_widzi_tylko_swoja(self):
        self.login(self.inwestor_a)
        r = self.client.get('/panel-inwestycji/inwestycja-a/')
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'Inwestycja A')
        self.assertIn('private', r['Cache-Control'])
        self.assertEqual(self.client.get('/panel-inwestycji/inwestycja-b/').status_code, 404)
        self.assertEqual(self.client.get(f'/panel-inwestycji/inwestycja-b/dokument/{self.doc_b.pk}/').status_code, 404)
        # dokument B "podpięty" pod adres inwestycji A też nie przejdzie
        self.assertEqual(self.client.get(f'/panel-inwestycji/inwestycja-a/dokument/{self.doc_b.pk}/').status_code, 404)

    def test_ukryta_inwestycja_niewidoczna_dla_inwestora(self):
        self.inv_a.is_active = False
        self.inv_a.save()
        self.login(self.inwestor_a)
        self.assertEqual(self.client.get('/panel-inwestycji/inwestycja-a/').status_code, 404)

    def test_admin_widzi_wszystkie(self):
        self.login(self.admin)
        r = self.client.get('/panel-inwestycji/')
        self.assertContains(r, 'Inwestycja A')
        self.assertContains(r, 'Inwestycja B')
        self.assertEqual(self.client.get('/panel-inwestycji/inwestycja-b/').status_code, 200)
        r = self.client.get('/panel-inwestycji/inwestycja-a/')
        self.assertContains(r, 'Edytuj w CMS')

    def test_inwestor_nie_widzi_linkow_cms(self):
        self.login(self.inwestor_a)
        r = self.client.get('/panel-inwestycji/inwestycja-a/')
        self.assertNotContains(r, 'Edytuj w CMS')

    # ---------- pliki ----------
    def test_pobranie_dokumentu(self):
        self.login(self.inwestor_a)
        r = self.client.get(f'/panel-inwestycji/inwestycja-a/dokument/{self.doc_a.pk}/')
        self.assertEqual(r.status_code, 200)
        self.assertIn('attachment', r['Content-Disposition'])
        data = b''.join(r.streaming_content) if r.streaming else r.content
        self.assertTrue(data.startswith(b'%PDF'))
        r = self.client.get(f'/panel-inwestycji/inwestycja-a/dokument/{self.doc_a.pk}/?podglad=1')
        self.assertIn('inline', r['Content-Disposition'])

    def test_model_ar_i_www(self):
        self.login(self.inwestor_a)
        r = self.client.get('/panel-inwestycji/inwestycja-a/model.usdz')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r['Content-Type'], 'model/vnd.usdz+zip')
        r = self.client.get('/panel-inwestycji/inwestycja-a/model.bin')
        self.assertEqual(r.status_code, 200)
        self.assertTrue(b''.join(r.streaming_content).startswith(b'MBT3'))

    def test_brak_modelu_404(self):
        self.login(self.inwestor_b)
        self.assertEqual(self.client.get('/panel-inwestycji/inwestycja-b/model.usdz').status_code, 404)

    def test_path_traversal(self):
        self.doc_a.file = '../MBT/settings.py'
        self.doc_a.save()
        self.login(self.inwestor_a)
        self.assertEqual(self.client.get(f'/panel-inwestycji/inwestycja-a/dokument/{self.doc_a.pk}/').status_code, 404)
        self.doc_a.file = '/etc/passwd'
        self.doc_a.save()
        self.assertEqual(self.client.get(f'/panel-inwestycji/inwestycja-a/dokument/{self.doc_a.pk}/').status_code, 404)

    def test_plik_z_publicznego_r2_nie_jest_wydawany(self):
        # media.mbt.pl jest publiczny — dokument stamtąd byłby dostępny dla każdego
        for url in ('https://media.mbt.pl/inwestycje/abc/umowa.pdf',
                    'https://pub-055b6d77c1e84acda77dbc29041f73ff.r2.dev/inwestycje/abc/umowa.pdf'):
            self.doc_a.file = url
            self.doc_a.save()
            self.login(self.inwestor_a)
            r = self.client.get(f'/panel-inwestycji/inwestycja-a/dokument/{self.doc_a.pk}/')
            self.assertEqual(r.status_code, 404)

    def test_walidacja_odrzuca_publiczny_magazyn(self):
        from django.core.exceptions import ValidationError
        self.doc_a.file = 'https://media.mbt.pl/inwestycje/abc/umowa.pdf'
        with self.assertRaises(ValidationError):
            self.doc_a.full_clean()
        self.inv_a.model_usdz = 'https://media.mbt.pl/inwestycje/abc/model.usdz'
        with self.assertRaises(ValidationError):
            self.inv_a.full_clean()

    def test_plik_z_innego_url_przekierowanie(self):
        self.doc_a.file = 'https://example.com/umowa.pdf'
        self.doc_a.save()
        self.login(self.inwestor_a)
        r = self.client.get(f'/panel-inwestycji/inwestycja-a/dokument/{self.doc_a.pk}/')
        self.assertEqual(r.status_code, 302)

    # ---------- postęp ----------
    def test_postep_wazony(self):
        self.inv_a.stages.create(name='A', status='zakonczony', weight=1)
        self.inv_a.stages.create(name='B', status='w_toku', progress=50, weight=2)
        self.inv_a.stages.create(name='C', status='planowany', weight=1)
        self.assertEqual(self.inv_a.progress, 50)   # (100*1 + 50*2 + 0*1) / 4

    def test_robots_blokuje_panel(self):
        self.assertIn('Disallow: /panel-inwestycji/', self.client.get('/robots.txt').content.decode())

    # ---------- aplikacja na ekranie głównym (PWA) ----------
    def test_manifest_pwa(self):
        r = self.client.get('/panel-inwestycji/manifest.webmanifest')
        self.assertEqual(r.status_code, 200)
        self.assertIn('application/manifest+json', r['Content-Type'])
        data = r.json()
        self.assertEqual(data['scope'], '/panel-inwestycji/')
        self.assertEqual(data['display'], 'standalone')
        self.assertTrue(any(i['sizes'] == '512x512' for i in data['icons']))

    def test_service_worker_nie_cacheuje_danych(self):
        r = self.client.get('/panel-inwestycji/sw.js')
        self.assertEqual(r.status_code, 200)
        self.assertIn('javascript', r['Content-Type'])
        self.assertEqual(r['Service-Worker-Allowed'], '/panel-inwestycji/')
        body = r.content.decode()
        self.assertIn("req.mode === 'navigate'", body)
        self.assertNotIn('model.bin', body.split('PRECACHE')[1].split(']')[0])

    def test_strony_maja_meta_pwa(self):
        r = self.client.get('/panel-inwestycji/')
        self.assertContains(r, 'rel="manifest"')
        self.assertContains(r, 'apple-touch-icon')
        self.login(self.inwestor_a)
        r = self.client.get('/panel-inwestycji/inwestycja-a/')
        self.assertContains(r, 'pi-install-slot')
        self.assertContains(r, 'pi-gauge')


# --------------------------------------------------------------------------- #
# Bezpieczeństwo: sesje, dziennik, prywatny magazyn, znak wodny, limity
# --------------------------------------------------------------------------- #
from datetime import timedelta  # noqa: E402
from unittest import mock  # noqa: E402

from django.core import mail  # noqa: E402
from django.test import Client  # noqa: E402
from django.utils import timezone  # noqa: E402

from MBTApp import inwestycje_private  # noqa: E402
from MBTApp.inwestycjeViews import DOWNLOAD_LIMIT, SESSION_KEY  # noqa: E402
from MBTApp.models import InvestorAccessLog, InvestorSession  # noqa: E402

PDF_PATH = 'inwestycje/pro-bikes/dokumenty/PZT_2026.09.18.pdf'


@override_settings(SECURE_SSL_REDIRECT=False)
class BezpieczenstwoPaneluTests(TestCase):
    setUp = PanelInwestycjiTests.setUp
    login = PanelInwestycjiTests.login

    def _detail(self, c=None):
        return (c or self.client).get('/panel-inwestycji/inwestycja-a/')

    # ---- sesje ----
    def test_wylogowanie_uniewaznia_skopiowane_ciasteczko(self):
        self.login(self.inwestor_a)
        stolen = self.client.cookies['mbt_sessionid'].value
        self.client.post('/panel-inwestycji/wyloguj/')
        thief = Client()
        thief.cookies['mbt_sessionid'] = stolen
        r = self._detail(thief)
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r['Location'].startswith('/panel-inwestycji/'))

    def test_wyloguj_wszedzie(self):
        phone, laptop = Client(), Client()
        self.login(self.inwestor_a, phone)
        self.login(self.inwestor_a, laptop)
        self.assertEqual(self._detail(laptop).status_code, 200)
        phone.post('/panel-inwestycji/wyloguj-wszedzie/')
        self.assertEqual(self._detail(laptop).status_code, 302)
        self.assertFalse(InvestorSession.objects.filter(user=self.inwestor_a, revoked_at__isnull=True).exists())
        self.assertTrue(InvestorAccessLog.objects.filter(action='logout_all').exists())

    def test_uniewaznienie_w_cms(self):
        self.login(self.inwestor_a)
        InvestorSession.objects.filter(user=self.inwestor_a).update(revoked_at=timezone.now())
        self.assertEqual(self._detail().status_code, 302)

    def test_sesja_wygasa(self):
        self.login(self.inwestor_a)
        InvestorSession.objects.filter(user=self.inwestor_a).update(expires_at=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self._detail().status_code, 302)

    def test_sesja_bez_wpisu_panelu_nie_wpuszcza(self):
        self.client.force_login(self.inwestor_a)          # np. stare ciasteczko sprzed zmian
        self.assertEqual(self._detail().status_code, 302)

    def test_czas_sesji_aplikacja_30_dni_przegladarka_1_dzien(self):
        self.login(self.inwestor_a, app=True)
        rec = InvestorSession.objects.get(user=self.inwestor_a)
        self.assertTrue(rec.is_app)
        self.assertGreater(rec.expires_at - timezone.now(), timedelta(days=29))
        self.assertGreater(self.client.cookies['mbt_sessionid']['max-age'], 29 * 86400)
        c = self.login(self.inwestor_b, Client())
        rec = InvestorSession.objects.get(user=self.inwestor_b)
        self.assertFalse(rec.is_app)
        self.assertLess(rec.expires_at - timezone.now(), timedelta(days=1, minutes=1))
        self.assertLessEqual(c.cookies['mbt_sessionid']['max-age'], 86400)

    def test_lista_urzadzen_w_panelu(self):
        self.login(self.inwestor_a)
        r = self._detail()
        self.assertContains(r, 'Twoje urządzenia')
        self.assertContains(r, 'to urządzenie')

    # ---- dziennik i nowe urządzenie ----
    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_nowe_urzadzenie_mail_i_dziennik(self):
        self.inv_a.contact_email = 'opiekun@mbt.pl'
        self.inv_a.save()
        self.inwestor_a.email = 'inwestor@example.com'
        self.inwestor_a.save()
        self.login(self.inwestor_a)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(set(mail.outbox[0].to), {'opiekun@mbt.pl', 'inwestor@example.com'})
        self.assertIn('nowego urządzenia', mail.outbox[0].subject)
        self.assertTrue(InvestorAccessLog.objects.filter(action='login_new_device', username='inwestor-a').exists())
        # to samo urządzenie (ciasteczko) -> bez maila
        self.client.post('/panel-inwestycji/wyloguj/')
        self.login(self.inwestor_a)
        self.assertEqual(len(mail.outbox), 1)
        self.assertTrue(InvestorAccessLog.objects.filter(action='login', username='inwestor-a').exists())

    def test_dziennik_pobran(self):
        self.login(self.inwestor_a)
        self.client.get(f'/panel-inwestycji/inwestycja-a/dokument/{self.doc_a.pk}/')
        self.client.get(f'/panel-inwestycji/inwestycja-a/dokument/{self.doc_a.pk}/?podglad=1')
        self.assertTrue(InvestorAccessLog.objects.filter(action='download', document=self.doc_a).exists())
        self.assertTrue(InvestorAccessLog.objects.filter(action='preview', document=self.doc_a).exists())

    def test_limit_pobran(self):
        self.login(self.inwestor_a)
        InvestorAccessLog.objects.bulk_create([
            InvestorAccessLog(user=self.inwestor_a, username='inwestor-a', action='download')
            for _ in range(DOWNLOAD_LIMIT)])
        r = self.client.get(f'/panel-inwestycji/inwestycja-a/dokument/{self.doc_a.pk}/')
        self.assertEqual(r.status_code, 429)
        self.assertTrue(InvestorAccessLog.objects.filter(action='rate_limited').exists())

    # ---- znak wodny ----
    def test_pdf_ma_znak_wodny(self):
        import io
        from pypdf import PdfReader
        self.login(self.inwestor_a)
        r = self.client.get(f'/panel-inwestycji/inwestycja-a/dokument/{self.doc_a.pk}/')
        self.assertEqual(r.status_code, 200)
        data = b''.join(r.streaming_content) if r.streaming else r.content
        text = PdfReader(io.BytesIO(data)).pages[0].extract_text()
        self.assertIn('inwestor-a', text)
        self.assertIn('POUFNE', text)

    # ---- prywatny magazyn ----
    def test_r2_bez_konfiguracji_404(self):
        self.doc_a.file = 'r2:inwestycje/1/abc-umowa.pdf'
        self.doc_a.save()
        self.login(self.inwestor_a)
        with mock.patch.object(inwestycje_private, 'configured', return_value=False):
            r = self.client.get(f'/panel-inwestycji/inwestycja-a/dokument/{self.doc_a.pk}/')
        self.assertEqual(r.status_code, 404)

    def test_r2_link_podpisany(self):
        self.doc_a.file = 'r2:inwestycje/1/abc-plan.dwg'
        self.doc_a.save()
        self.login(self.inwestor_a)
        with mock.patch.object(inwestycje_private, 'configured', return_value=True), \
                mock.patch.object(inwestycje_private, 'download_url', return_value='https://x.r2.cloudflarestorage.com/s') as dl:
            r = self.client.get(f'/panel-inwestycji/inwestycja-a/dokument/{self.doc_a.pk}/')
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r['Location'], 'https://x.r2.cloudflarestorage.com/s')
        self.assertEqual(dl.call_args[0][0], 'inwestycje/1/abc-plan.dwg')

    def test_r2_pdf_ze_znakiem_wodnym(self):
        import os
        from django.conf import settings
        with open(os.path.join(settings.BASE_DIR, 'private', PDF_PATH), 'rb') as fh:
            raw = fh.read()
        self.doc_a.file = 'r2:inwestycje/1/abc-pzt.pdf'
        self.doc_a.save()
        self.login(self.inwestor_a)
        with mock.patch.object(inwestycje_private, 'configured', return_value=True), \
                mock.patch.object(inwestycje_private, 'read', return_value=raw):
            r = self.client.get(f'/panel-inwestycji/inwestycja-a/dokument/{self.doc_a.pk}/')
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.content.startswith(b'%PDF'))
        self.assertNotEqual(r.content, raw)

    def test_cms_wgrywanie_tylko_dla_pracownika(self):
        self.login(self.inwestor_a)
        r = self.client.post('/panel-inwestycji/cms/wgraj/', {'filename': 'a.pdf'})
        self.assertEqual(r.status_code, 302)                      # przekierowanie do logowania admina
        self.client.force_login(self.admin)
        with mock.patch.object(inwestycje_private, 'configured', return_value=False):
            r = self.client.post('/panel-inwestycji/cms/wgraj/', {'filename': 'a.pdf'})
        self.assertEqual(r.status_code, 503)
        with mock.patch.object(inwestycje_private, 'configured', return_value=True), \
                mock.patch.object(inwestycje_private, 'upload_url',
                                  return_value=('https://put', 'r2:inwestycje/7/x-a.pdf')) as up:
            r = self.client.post('/panel-inwestycji/cms/wgraj/', {'filename': 'Umowa ż.pdf', 'folder': '7'})
        self.assertEqual(r.json()['ref'], 'r2:inwestycje/7/x-a.pdf')
        self.assertEqual(up.call_args[0][0], 'inwestycje/7')

    def test_bezpieczna_nazwa_pliku(self):
        self.assertEqual(inwestycje_private.safe_filename('../Umowa źródło.PDF'), 'Umowa-zrodo.pdf')

    def test_cms_strony_bezpieczenstwa(self):
        su = User.objects.create_superuser('szef', password=PW)
        self.login(self.inwestor_a)                      # tworzy sesję i wpis w dzienniku
        c = Client()
        c.force_login(su)
        r = c.get(f'/admin/MBTApp/investment/{self.inv_a.pk}/change/')
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'Wgraj do prywatnego magazynu')
        self.assertContains(r, 'admin_upload.js')
        self.assertEqual(c.get('/admin/MBTApp/investorsession/').status_code, 200)
        r = c.get('/admin/MBTApp/investoraccesslog/')
        self.assertContains(r, 'inwestor-a')
        sess = InvestorSession.objects.get(user=self.inwestor_a)
        r = c.post('/admin/MBTApp/investorsession/', {'action': 'revoke', '_selected_action': [sess.pk]})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.client.get('/panel-inwestycji/inwestycja-a/').status_code, 302)

    def test_stary_formularz_bez_bledu_403(self):
        c = Client(enforce_csrf_checks=True)
        r = c.post('/panel-inwestycji/', {'username': 'inwestor-a', 'password': PW,
                                          'next': '/panel-inwestycji/inwestycja-a/'})
        self.assertEqual(r.status_code, 302)
        self.assertIn('odswiezono=1', r['Location'])
        r = c.get(r['Location'])
        self.assertContains(r, 'otwarta zbyt długo')

    def test_pracownik_z_cms_nie_jest_wylogowany(self):
        su = User.objects.create_superuser('szef2', password=PW)
        c = Client()
        c.force_login(su)                                   # zalogowany tylko w CMS
        r = c.get('/panel-inwestycji/inwestycja-a/')
        self.assertEqual(r.status_code, 302)                # panel prosi o logowanie...
        self.assertEqual(c.get('/panel-inwestycji/').status_code, 200)
        self.assertEqual(c.get('/admin/').status_code, 200)  # ...ale CMS dalej działa
        self.login(su, c)
        self.assertEqual(c.get('/panel-inwestycji/inwestycja-a/').status_code, 200)
