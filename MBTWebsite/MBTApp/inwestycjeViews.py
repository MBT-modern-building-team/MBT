"""Panel inwestycji (/panel-inwestycji/) — strefa inwestora MBT.

* Inwestor (konto bez is_staff) widzi wyłącznie swoje inwestycje (Investment.users).
* Administrator (is_staff) widzi wszystkie i ma skróty do edycji w CMS.
* Pliki (dokumenty, model 3D/AR) wydaje widok po sprawdzeniu dostępu:
  ścieżka w MBTWebsite/private/ -> FileResponse, pełny URL -> przekierowanie.
  Adresy publicznego magazynu (media.mbt.pl / R2) są odrzucane — pliki stamtąd
  może pobrać każdy, więc dokumenty inwestora nie mogą tam leżeć.
* Pliki z prywatnego magazynu R2 („r2:<klucz>”) wydajemy linkiem ważnym 5 minut.
  PDF-y dostają przy pobraniu znak wodny (login + data).
* Każde logowanie to wpis InvestorSession sprawdzany przy każdym wejściu — wylogowanie
  i „wyloguj ze wszystkich urządzeń” działa od razu, choć sesja Django jest w ciasteczku.
  Aplikacja z ekranu głównego: sesja 30 dni, zwykła przeglądarka: 1 dzień.
* Dziennik dostępu (InvestorAccessLog): logowania, pobrania, podglądy, AR;
  logowanie z nowego urządzenia -> e-mail do inwestora i opiekuna.
* Odpowiedzi są prywatne (Cache-Control: private, no-store) — CDN ich nie trzyma.
"""
import logging
import mimetypes
import os
import secrets
from datetime import timedelta
from functools import wraps
from itertools import groupby

from django.conf import settings
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import authenticate, login, logout
from django.core.mail import send_mail
from django.http import FileResponse, Http404, HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_POST

from MBTApp import inwestycje_private as private_store
from MBTApp.models import (Investment, InvestmentDocument, InvestorAccessLog, InvestorLoginAttempt,
                           InvestorSession)
from MBTApp.storage import is_public_media_url

logger = logging.getLogger(__name__)

PRIVATE_DIR = os.path.join(settings.BASE_DIR, 'private')
LOGIN_URL = '/panel-inwestycji/'
MAX_FAILED = 8                   # nieudanych prób ...
FAILED_WINDOW = timedelta(minutes=15)   # ... w tym oknie -> blokada

SESSION_KEY = 'pi_sid'                  # klucz wpisu InvestorSession w sesji Django
APP_SESSION_AGE = timedelta(days=30)    # aplikacja z ekranu głównego
WEB_SESSION_AGE = timedelta(days=1)     # zwykła przeglądarka
DEVICE_COOKIE = 'mbt_pi_dev'            # rozpoznawanie znanych urządzeń (mail o nowym urządzeniu)
TOUCH_EVERY = timedelta(minutes=5)      # jak często zapisywać „ostatnio aktywna”
DOWNLOAD_LIMIT = 60                     # pobrań/podglądów ...
DOWNLOAD_WINDOW = timedelta(minutes=10)  # ... w tym oknie na jedno konto

DOC_ICONS = {
    'PDF': 'ri-file-pdf-2-line', 'DWG': 'ri-draft-line', 'DXF': 'ri-draft-line',
    'PNG': 'ri-image-line', 'JPG': 'ri-image-line', 'JPEG': 'ri-image-line', 'WEBP': 'ri-image-line',
    'XLS': 'ri-file-excel-2-line', 'XLSX': 'ri-file-excel-2-line',
    'DOC': 'ri-file-word-2-line', 'DOCX': 'ri-file-word-2-line',
    'ZIP': 'ri-folder-zip-line', 'RAR': 'ri-folder-zip-line', 'USDZ': 'ri-box-3-line',
}


def _private(response):
    response['Cache-Control'] = 'private, no-store, max-age=0'
    response['X-Robots-Tag'] = 'noindex, nofollow'
    return response


def _current_session(request):
    """Aktywny wpis InvestorSession tej sesji albo None (wylogowany / unieważniony / wygasły)."""
    if not request.user.is_authenticated:
        return None
    key = request.session.get(SESSION_KEY)
    if not key:
        return None
    rec = InvestorSession.objects.filter(key=key, user=request.user).first()
    if rec is None or not rec.is_active:
        return None
    now = timezone.now()
    if now - rec.last_seen > TOUCH_EVERY:
        InvestorSession.objects.filter(pk=rec.pk).update(last_seen=now)
        rec.last_seen = now
    return rec


def _end_invalid_session(request):
    """Sesja panelu unieważniona albo wygasła -> wyloguj (także z CMS: to ta sama sesja).

    Zalogowany tylko w CMS (bez wpisu panelu) NIE jest wylogowywany — po prostu
    loguje się dodatkowo do panelu.
    """
    if request.user.is_authenticated and request.session.get(SESSION_KEY) and _current_session(request) is None:
        _log(request, 'revoked', detail='Sesja unieważniona lub wygasła')
        logout(request)
        return True
    return False


def investor_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        rec = _current_session(request)
        if rec is None:
            _end_invalid_session(request)
            return _private(redirect(f'{LOGIN_URL}?next={request.path}'))
        request.investor_session = rec
        return view(request, *args, **kwargs)
    return wrapper


def _log(request, action, inv=None, doc=None, detail='', user=None):
    user = user or (request.user if request.user.is_authenticated else None)
    try:
        InvestorAccessLog.objects.create(
            user=user, username=(user.get_username() if user else '')[:150], action=action,
            investment=inv, document=doc, detail=detail[:300],
            ip_address=_client_ip(request), user_agent=request.META.get('HTTP_USER_AGENT', '')[:300])
    except Exception:
        logger.exception('Dziennik panelu inwestycji: nie zapisano wpisu %s', action)


def _visible_investments(user):
    qs = Investment.objects.all() if user.is_staff else Investment.objects.filter(users=user, is_active=True)
    return qs.order_by('order', 'name')


def _get_investment(request, slug):
    inv = get_object_or_404(Investment, slug=slug)
    if not inv.can_view(request.user):
        raise Http404()          # 404 zamiast 403: nie zdradzamy, że inwestycja istnieje
    return inv


def _client_ip(request):
    fwd = request.META.get('HTTP_X_FORWARDED_FOR', '')
    ip = (fwd.split(',')[0].strip() if fwd else request.META.get('REMOTE_ADDR')) or None
    return ip


def _is_locked(username, ip):
    since = timezone.now() - FAILED_WINDOW
    recent = InvestorLoginAttempt.objects.filter(created_at__gte=since)
    by_user = recent.filter(username__iexact=username).count() if username else 0
    by_ip = recent.filter(ip_address=ip).count() if ip else 0
    return by_user >= MAX_FAILED or by_ip >= MAX_FAILED * 3


# --------------------------------------------------------------------------- #
# Logowanie
# --------------------------------------------------------------------------- #
@never_cache
@csrf_protect
def login_view(request):
    nxt = request.POST.get('next') or request.GET.get('next') or ''
    if not url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}) or not nxt.startswith(LOGIN_URL):
        nxt = ''
    if _current_session(request) is not None:
        return _private(redirect(nxt or 'inwestycje_home'))

    ctx = {'next': nxt, 'refreshed': request.GET.get('odswiezono') == '1'}
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()[:150]
        password = request.POST.get('password', '')
        ip = _client_ip(request)
        ctx['username'] = username
        if _is_locked(username, ip):
            ctx['error'] = 'Zbyt wiele nieudanych prób logowania. Spróbuj ponownie za kilkanaście minut.'
            return _private(render(request, 'inwestycje/login.html', ctx, status=429))
        user = authenticate(request, username=username, password=password)
        if user is None or not user.is_active:
            InvestorLoginAttempt.objects.create(username=username, ip_address=ip)
            ctx['error'] = 'Nieprawidłowy login lub hasło.'
            return _private(render(request, 'inwestycje/login.html', ctx, status=401))
        InvestorLoginAttempt.objects.filter(username__iexact=username).delete()
        login(request, user)
        resp = _private(redirect(nxt or 'inwestycje_home'))
        _start_session(request, resp, user, is_app=request.POST.get('app') == '1')
        return resp
    ctx['app'] = request.GET.get('app') == '1'
    return _private(render(request, 'inwestycje/login.html', ctx))


def _start_session(request, response, user, is_app):
    age = APP_SESSION_AGE if is_app else WEB_SESSION_AGE
    device = request.COOKIES.get(DEVICE_COOKIE, '')
    known = bool(device) and InvestorSession.objects.filter(user=user, device_id=device).exists()
    if not device:
        device = secrets.token_urlsafe(24)
    rec = InvestorSession.objects.create(
        user=user, key=secrets.token_urlsafe(32), device_id=device, is_app=is_app,
        ip_address=_client_ip(request), user_agent=request.META.get('HTTP_USER_AGENT', '')[:300],
        expires_at=timezone.now() + age)
    request.session[SESSION_KEY] = rec.key
    request.session.set_expiry(int(age.total_seconds()))
    response.set_cookie(DEVICE_COOKIE, device, max_age=60 * 60 * 24 * 400, httponly=True,
                        secure=request.is_secure(), samesite='Lax', path=LOGIN_URL)
    _log(request, 'login' if known else 'login_new_device', detail=rec.device_label, user=user)
    if not known:
        _notify_new_device(request, user, rec)
    return rec


def _notify_new_device(request, user, rec):
    """E-mail do inwestora (jeśli ma adres) i opiekunów jego inwestycji."""
    mail_ready = settings.EMAIL_HOST_USER or not settings.EMAIL_BACKEND.endswith('smtp.EmailBackend')
    if not mail_ready:
        return
    recipients = []
    if user.email:
        recipients.append(user.email)
    for inv in Investment.objects.filter(users=user):
        if inv.contact_email:
            recipients.append(inv.contact_email)
    if not recipients and getattr(settings, 'SITE_EMAIL', ''):
        recipients.append(settings.SITE_EMAIL)
    recipients = list(dict.fromkeys(r.strip() for r in recipients if r and r.strip()))
    if not recipients:
        return
    when = timezone.localtime(rec.created_at).strftime('%d.%m.%Y %H:%M')
    body = (
        f'Konto „{user.get_username()}” zalogowało się do Panelu inwestycji MBT z nowego urządzenia.\n\n'
        f'Urządzenie: {rec.device_label}\n'
        f'Adres IP: {rec.ip_address or "nieznany"}\n'
        f'Czas: {when}\n\n'
        'Jeśli to nie Ty, zadzwoń do MBT: +48 881 444 333 albo napisz na hi@mbt.pl. '
        'Opiekun inwestycji może od razu wylogować to urządzenie w CMS.\n\n'
        'MBT Modern Building Team · Budujemy bez komplikacji\nwww.mbt.pl'
    )
    try:
        send_mail('Panel inwestycji MBT: logowanie z nowego urządzenia', body,
                  settings.DEFAULT_FROM_EMAIL or None, recipients, fail_silently=False)
    except Exception:
        logger.exception('Panel inwestycji: nie wysłano maila o nowym urządzeniu')


@require_POST
def logout_view(request):
    key = request.session.get(SESSION_KEY)
    if key and request.user.is_authenticated:
        InvestorSession.objects.filter(key=key, revoked_at__isnull=True).update(revoked_at=timezone.now())
        _log(request, 'logout')
    logout(request)
    return _private(redirect(LOGIN_URL))


@require_POST
@investor_required
def logout_all_view(request):
    n = InvestorSession.objects.filter(user=request.user, revoked_at__isnull=True).update(revoked_at=timezone.now())
    _log(request, 'logout_all', detail=f'Unieważnione sesje: {n}')
    logout(request)
    return _private(redirect(LOGIN_URL))


# --------------------------------------------------------------------------- #
# Strony panelu
# --------------------------------------------------------------------------- #
@never_cache
def home(request):
    """/panel-inwestycji/: logowanie, a po zalogowaniu lista lub od razu jedyna inwestycja."""
    if _current_session(request) is None:
        _end_invalid_session(request)
        return login_view(request)
    investments = list(_visible_investments(request.user).prefetch_related('stages'))
    if len(investments) == 1 and not request.user.is_staff:
        return _private(redirect('inwestycje_detail', slug=investments[0].slug))
    return _private(render(request, 'inwestycje/lista.html', {'investments': investments}))


@never_cache
@investor_required
def detail(request, slug):
    inv = _get_investment(request, slug)
    facts = list(inv.facts.all())
    stages = list(inv.stages.all())
    docs = list(inv.documents.all())
    for d in docs:
        d.icon = DOC_ICONS.get(d.extension, 'ri-file-text-line')
    doc_groups = []
    labels = dict(InvestmentDocument.CATEGORY_CHOICES)
    for cat, items in groupby(docs, key=lambda d: d.category):
        doc_groups.append({'key': cat, 'label': labels.get(cat, cat), 'items': list(items)})
    fact_groups = []
    for grp, items in groupby(facts, key=lambda f: f.group):
        fact_groups.append({'label': grp, 'items': list(items)})

    current = next((s for s in stages if s.status == 'w_toku'), None) \
        or next((s for s in stages if s.status == 'planowany'), None)
    done = sum(1 for s in stages if s.status == 'zakonczony')
    ctx = {
        'inv': inv,
        'highlights': [f for f in facts if f.highlight],
        'fact_groups': fact_groups,
        'stages': stages,
        'stages_done': done,
        'current_stage': current,
        'updates': list(inv.updates.all()),
        'doc_groups': doc_groups,
        'doc_count': len(docs),
        'visuals': list(inv.visuals.all()),
        'progress': inv.progress,
        'others': list(_visible_investments(request.user).exclude(pk=inv.pk)) if request.user.is_staff else [],
        'is_admin': request.user.is_staff,
        'gauge': _gauge(inv.progress),
        'devices': list(InvestorSession.objects.filter(
            user=request.user, revoked_at__isnull=True, expires_at__gt=timezone.now())[:10]),
        'current_session': request.investor_session,
    }
    seen_key = f'pi_seen_{inv.pk}'
    now_ts = int(timezone.now().timestamp())
    if now_ts - int(request.session.get(seen_key, 0)) > 30 * 60:
        request.session[seen_key] = now_ts
        _log(request, 'view', inv=inv)
    for f in ctx['highlights']:
        f.icon = _kpi_icon(f.label)
    return _private(render(request, 'inwestycje/panel.html', ctx))


GAUGE_TICKS = 48
KPI_ICONS = (
    ('działk', 'ri-map-2-line'), ('zabudow', 'ri-building-2-line'), ('użytkow', 'ri-layout-grid-line'),
    ('wysoko', 'ri-arrow-up-down-line'), ('dok', 'ri-truck-line'), ('postoj', 'ri-parking-box-line'),
    ('kubatur', 'ri-box-3-line'), ('termin', 'ri-calendar-check-line'), ('koszt', 'ri-coins-line'),
)


def _kpi_icon(label):
    low = (label or '').lower()
    return next((icon for key, icon in KPI_ICONS if key in low), 'ri-ruler-2-line')


def _gauge(progress):
    """Segmentowy wskaźnik postępu: GAUGE_TICKS kresek na łuku 270°."""
    lit = round(GAUGE_TICKS * max(0, min(100, progress)) / 100)
    if progress > 0:
        lit = max(lit, 1)
    step = 270 / (GAUGE_TICKS - 1)
    # kąt jako tekst z kropką — szablon z lokalizacją PL wypisałby przecinek i zepsuł SVG
    return [{'a': f'{-135 + i * step:.2f}', 'on': i < lit} for i in range(GAUGE_TICKS)]


# --------------------------------------------------------------------------- #
# Aplikacja na ekranie głównym (PWA)
# --------------------------------------------------------------------------- #
PWA_VERSION = '11'  # podbij razem z ?v= w szablonach


def manifest(request):
    data = {
        'id': LOGIN_URL,
        'name': 'MBT Panel inwestycji',
        'short_name': 'MBT Inwestycje',
        'description': 'Postęp budowy, model 3D, AR i dokumenty Twojej inwestycji z MBT.',
        'lang': 'pl',
        'start_url': LOGIN_URL + '?app=1',
        'scope': LOGIN_URL,
        'display': 'standalone',
        'orientation': 'any',
        'background_color': '#FFFFFF',
        'theme_color': '#0C1633',
        'categories': ['business', 'productivity'],
        'icons': [
            {'src': '/static/inwestycje/icons/icon-192.png?v=' + PWA_VERSION, 'sizes': '192x192', 'type': 'image/png', 'purpose': 'any'},
            {'src': '/static/inwestycje/icons/icon-512.png?v=' + PWA_VERSION, 'sizes': '512x512', 'type': 'image/png', 'purpose': 'any'},
            {'src': '/static/inwestycje/icons/icon-maskable-512.png?v=' + PWA_VERSION, 'sizes': '512x512', 'type': 'image/png', 'purpose': 'maskable'},
        ],
    }
    resp = JsonResponse(data, json_dumps_params={'ensure_ascii': False})
    resp['Content-Type'] = 'application/manifest+json; charset=utf-8'
    resp['Cache-Control'] = 'public, max-age=3600'
    return resp


def service_worker(request):
    """Service worker w zakresie /panel-inwestycji/. Trzyma tylko statyczne pliki wyglądu —
    nigdy stron z danymi inwestora, dokumentów ani modeli (te zawsze idą z sieci)."""
    body = render(request, 'inwestycje/sw.js', {'version': PWA_VERSION}).content
    resp = HttpResponse(body, content_type='application/javascript; charset=utf-8')
    resp['Cache-Control'] = 'no-cache'
    resp['Service-Worker-Allowed'] = LOGIN_URL
    return resp


# --------------------------------------------------------------------------- #
# Pliki (po sprawdzeniu dostępu)
# --------------------------------------------------------------------------- #
WATERMARK_EXT = {'.pdf'}


def _serve(request, ref, filename=None, content_type=None, inline=False, watermark=False):
    if not ref:
        raise Http404()
    if is_public_media_url(ref):
        logger.error('Panel inwestycji: plik w publicznym magazynie, nie wydaję: %s', ref)
        raise Http404()
    ext = os.path.splitext(ref.split('?')[0])[1].lower()
    filename = filename or os.path.basename(ref.split('?')[0])
    ctype = content_type or mimetypes.guess_type(filename)[0] or mimetypes.guess_type(ref)[0] \
        or 'application/octet-stream'
    stamp = watermark and ext in WATERMARK_EXT

    # --- prywatny magazyn R2 ---
    if private_store.is_private_ref(ref):
        if not private_store.configured():
            logger.error('Panel inwestycji: brak konfiguracji prywatnego magazynu R2 dla %s', ref)
            raise Http404()
        key = private_store.key_of(ref)
        try:
            if stamp:
                data = _stamp(request, private_store.read(key))
                if data is not None:
                    if len(data) <= private_store.DIRECT_LIMIT:
                        return _bytes_response(data, filename, ctype, inline)
                    key = private_store.write_temp(data, filename, ctype)
            return HttpResponseRedirect(private_store.download_url(key, filename, ctype, inline))
        except Exception:
            logger.exception('Panel inwestycji: błąd prywatnego magazynu dla %s', ref)
            raise Http404()

    if ref.startswith(('http://', 'https://')):
        return HttpResponseRedirect(ref)

    # --- plik w MBTWebsite/private/ ---
    root = os.path.realpath(PRIVATE_DIR)
    path = os.path.realpath(os.path.join(root, ref.lstrip('/')))
    if os.path.commonpath([root, path]) != root or not os.path.isfile(path):
        raise Http404()
    if stamp:
        with open(path, 'rb') as fh:
            data = _stamp(request, fh.read())
        if data is not None:
            return _bytes_response(data, filename, ctype, inline)
    return FileResponse(open(path, 'rb'), content_type=ctype, as_attachment=not inline, filename=filename)


def _stamp(request, data):
    user = request.user
    who = user.get_full_name() or user.get_username()
    if user.get_full_name():
        who = f'{who} ({user.get_username()})'
    when = timezone.localtime().strftime('%d.%m.%Y %H:%M')
    out = private_store.watermark_pdf(data, who, when)
    if out is None:
        logger.warning('Panel inwestycji: PDF bez znaku wodnego (nie dało się oznaczyć)')
    return out


def _bytes_response(data, filename, ctype, inline):
    resp = HttpResponse(data, content_type=ctype)
    resp['Content-Disposition'] = private_store._disposition(filename, inline)
    resp['Content-Length'] = str(len(data))
    return resp


def _over_download_limit(request):
    since = timezone.now() - DOWNLOAD_WINDOW
    n = InvestorAccessLog.objects.filter(user=request.user, action__in=('download', 'preview'),
                                         created_at__gte=since).count()
    return n >= DOWNLOAD_LIMIT


@investor_required
def document(request, slug, doc_id):
    inv = _get_investment(request, slug)
    doc = get_object_or_404(InvestmentDocument, pk=doc_id, investment=inv)
    inline = request.GET.get('podglad') == '1'
    if _over_download_limit(request):
        _log(request, 'rate_limited', inv=inv, doc=doc)
        resp = HttpResponse('Za dużo pobrań w krótkim czasie. Spróbuj ponownie za kilka minut '
                            'albo skontaktuj się z MBT: hi@mbt.pl, +48 881 444 333.',
                            status=429, content_type='text/plain; charset=utf-8')
        resp['Retry-After'] = str(int(DOWNLOAD_WINDOW.total_seconds()))
        return _private(resp)
    _log(request, 'preview' if inline else 'download', inv=inv, doc=doc)
    ext = os.path.splitext(doc.file.split('?')[0])[1]
    return _private(_serve(request, doc.file, filename=f'{doc.title}{ext}', inline=inline, watermark=True))


@investor_required
def model_usdz(request, slug):
    inv = _get_investment(request, slug)
    _log(request, 'model_ar', inv=inv)
    return _private(_serve(request, inv.model_usdz, filename=f'{inv.slug}.usdz',
                           content_type='model/vnd.usdz+zip', inline=True))


@investor_required
def model_web(request, slug):
    inv = _get_investment(request, slug)
    return _private(_serve(request, inv.model_web, filename=f'{inv.slug}.bin',
                           content_type='application/octet-stream', inline=True))


# --------------------------------------------------------------------------- #
# CMS: wgrywanie plików prosto do prywatnego magazynu
# --------------------------------------------------------------------------- #
@staff_member_required
@require_POST
def cms_upload_url(request):
    """Zwraca podpisany link PUT (ważny godzinę) — przeglądarka pracownika wysyła plik
    bezpośrednio do prywatnego bucketu, bez limitu 4,5 MB Vercela."""
    if not private_store.configured():
        return JsonResponse({'ok': False, 'error': 'Prywatny magazyn nie jest skonfigurowany '
                             '(brak R2_PRIVATE_BUCKET w zmiennych środowiskowych Vercela).'}, status=503)
    folder = ''.join(ch for ch in request.POST.get('folder', '') if ch.isalnum() or ch in '-_') or 'nowa'
    filename = request.POST.get('filename', 'plik')[:200]
    ctype = (request.POST.get('content_type') or mimetypes.guess_type(filename)[0]
             or 'application/octet-stream')[:100]
    try:
        url, ref = private_store.upload_url(f'inwestycje/{folder}', filename, ctype)
    except Exception:
        logger.exception('Panel inwestycji: nie udało się przygotować wgrywania')
        return JsonResponse({'ok': False, 'error': 'Nie udało się połączyć z prywatnym magazynem.'}, status=500)
    return JsonResponse({'ok': True, 'upload_url': url, 'ref': ref, 'content_type': ctype})
