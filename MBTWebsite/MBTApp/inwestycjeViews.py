"""Panel inwestycji (/panel-inwestycji/) — strefa inwestora MBT.

* Inwestor (konto bez is_staff) widzi wyłącznie swoje inwestycje (Investment.users).
* Administrator (is_staff) widzi wszystkie i ma skróty do edycji w CMS.
* Pliki (dokumenty, model 3D/AR) wydaje widok po sprawdzeniu dostępu:
  ścieżka w MBTWebsite/private/ -> FileResponse, pełny URL -> przekierowanie.
* Odpowiedzi są prywatne (Cache-Control: private, no-store) — CDN ich nie trzyma.
"""
import mimetypes
import os
from datetime import timedelta
from functools import wraps
from itertools import groupby

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.http import FileResponse, Http404, HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_POST

from MBTApp.models import Investment, InvestmentDocument, InvestorLoginAttempt

PRIVATE_DIR = os.path.join(settings.BASE_DIR, 'private')
LOGIN_URL = '/panel-inwestycji/'
MAX_FAILED = 8                   # nieudanych prób ...
FAILED_WINDOW = timedelta(minutes=15)   # ... w tym oknie -> blokada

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


def investor_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return _private(redirect(f'{LOGIN_URL}?next={request.path}'))
        return view(request, *args, **kwargs)
    return wrapper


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
    if request.user.is_authenticated:
        return _private(redirect(nxt or 'inwestycje_home'))

    ctx = {'next': nxt}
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
        return _private(redirect(nxt or 'inwestycje_home'))
    return _private(render(request, 'inwestycje/login.html', ctx))


@require_POST
def logout_view(request):
    logout(request)
    return _private(redirect(LOGIN_URL))


# --------------------------------------------------------------------------- #
# Strony panelu
# --------------------------------------------------------------------------- #
@never_cache
def home(request):
    """/panel-inwestycji/: logowanie, a po zalogowaniu lista lub od razu jedyna inwestycja."""
    if not request.user.is_authenticated:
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
    }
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
PWA_VERSION = '9'  # podbij razem z ?v= w szablonach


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
def _serve(ref, filename=None, content_type=None, inline=False):
    if not ref:
        raise Http404()
    if ref.startswith(('http://', 'https://')):
        return HttpResponseRedirect(ref)
    root = os.path.realpath(PRIVATE_DIR)
    path = os.path.realpath(os.path.join(root, ref.lstrip('/')))
    if os.path.commonpath([root, path]) != root or not os.path.isfile(path):
        raise Http404()
    ctype = content_type or mimetypes.guess_type(path)[0] or 'application/octet-stream'
    resp = FileResponse(open(path, 'rb'), content_type=ctype, as_attachment=not inline,
                        filename=filename or os.path.basename(path))
    return resp


@investor_required
def document(request, slug, doc_id):
    inv = _get_investment(request, slug)
    doc = get_object_or_404(InvestmentDocument, pk=doc_id, investment=inv)
    ext = os.path.splitext(doc.file.split('?')[0])[1]
    inline = request.GET.get('podglad') == '1'
    return _private(_serve(doc.file, filename=f'{doc.title}{ext}', inline=inline))


@investor_required
def model_usdz(request, slug):
    inv = _get_investment(request, slug)
    return _private(_serve(inv.model_usdz, filename=f'{inv.slug}.usdz',
                           content_type='model/vnd.usdz+zip', inline=True))


@investor_required
def model_web(request, slug):
    inv = _get_investment(request, slug)
    return _private(_serve(inv.model_web, content_type='application/octet-stream', inline=True))
