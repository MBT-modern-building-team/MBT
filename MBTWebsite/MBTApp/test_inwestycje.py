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

    def login(self, user):
        self.client.force_login(user)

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
        self.assertTrue(b''.join(r.streaming_content).startswith(b'%PDF'))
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

    def test_plik_z_r2_przekierowanie(self):
        self.doc_a.file = 'https://media.mbt.pl/inwestycje/abc/umowa.pdf'
        self.doc_a.save()
        self.login(self.inwestor_a)
        r = self.client.get(f'/panel-inwestycji/inwestycja-a/dokument/{self.doc_a.pk}/')
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r['Location'], 'https://media.mbt.pl/inwestycje/abc/umowa.pdf')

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
