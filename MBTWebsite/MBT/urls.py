"""URL configuration for MBT project.

Strona jest wielojęzyczna (pl/en/cs/sk/de/hu). URL-e stron dostają prefiks
językowy przez i18n_patterns: / = pl (domyślny), /en/ = English, /cs/ = Čeština
itd. Admin oraz media pozostają poza prefiksem językowym.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf.urls.i18n import i18n_patterns
from django.conf import settings
from django.conf.urls import handler404, handler500
from django.http import HttpResponse
from django.shortcuts import redirect
from django.views.generic import RedirectView
import os
from MBTApp import homeViews, kioskViews, admin_views, inwestycjeViews

def robots_txt_view(request):
    content = "User-agent: *\nAllow: /\nSitemap: https://mbt.pl/sitemap.xml\nDisallow: /admin/\nDisallow: /admin-budowa/\nDisallow: /panel-inwestycji/\n"
    return HttpResponse(content, content_type="text/plain; charset=utf-8")

from django.contrib.sitemaps.views import sitemap
from MBTApp.sitemaps import StaticViewSitemap, ArticleSitemap, ProjectSitemap, JobSitemap, SectorSitemap

sitemaps = {
    'static': StaticViewSitemap,
    'sectors': SectorSitemap,
    'articles': ArticleSitemap,
    'projects': ProjectSitemap,
    'jobs': JobSitemap,
}

def media_redirect_view(request, path_str):
    # Ochrona przed path traversal (np. /media/..%2FMBT%2Fsettings.py):
    # plik lokalny serwujemy tylko, jeśli po rozwiązaniu ścieżki leży w MEDIA_ROOT.
    media_root = os.path.realpath(settings.MEDIA_ROOT)
    local_path = os.path.realpath(os.path.join(media_root, path_str))
    if '..' in path_str.replace('\\', '/').split('/') or os.path.commonpath([media_root, local_path]) != media_root:
        from django.http import Http404
        raise Http404()
    if os.path.isfile(local_path):
        from django.http import FileResponse
        return FileResponse(open(local_path, 'rb'))

    # Remove 'uploads/' if it's already at the beginning of path_str
    if path_str.startswith('uploads/'):
        path_str = path_str[len('uploads/'):]
        
    base, ext = os.path.splitext(path_str)
    if ext.lower() in ['.jpg', '.jpeg', '.png']:
        ext = '.webp'
    new_filename = base + ext
    r2_public = os.getenv('R2_PUBLIC_URL', 'https://media.mbt.pl')
    
    # Check if it was an awards file, which might not be in 'uploads' directory on R2
    if 'awards/' in new_filename:
        # e.g., 'awards/award-1.png'
        return redirect(f"{r2_public.rstrip('/')}/media/{new_filename}", permanent=True)
        
    # Default to uploads folder on R2
    return redirect(f"{r2_public.rstrip('/')}/uploads/{os.path.basename(new_filename)}", permanent=True)

urlpatterns = [
    path('robots.txt', robots_txt_view),
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps}, name='django.contrib.sitemaps.views.sitemap'),
    path('media/<path:path_str>', media_redirect_view),
    path('admin/api/upload-r2/', admin_views.ajax_admin_upload_r2, name='admin_ajax_upload_r2'),
    path('admin/mbtapp/', RedirectView.as_view(url='/admin/MBTApp/', permanent=False)),
    path('admin/mbtapp/<path:rest>', RedirectView.as_view(url='/admin/MBTApp/%(rest)s', permanent=False)),
    path('admin/', admin.site.urls),
    # Aliasy logowania / WordPress legacy -> panel administracyjny
    path('wp-admin/', RedirectView.as_view(url='/admin/', permanent=False)),
    path('wp-admin', RedirectView.as_view(url='/admin/', permanent=False)),
    path('wp-login.php', RedirectView.as_view(url='/admin/', permanent=False)),
    path('login/', RedirectView.as_view(url='/admin/', permanent=False)),
    path('login', RedirectView.as_view(url='/admin/', permanent=False)),
    path('panel/', RedirectView.as_view(url='/admin/', permanent=False)),
    path('panel', RedirectView.as_view(url='/admin/', permanent=False)),
    # Przekierowanie z /pl/ na / (ponieważ polski jest domyślnym językiem bez prefiksu)
    path('pl/', RedirectView.as_view(url='/', permanent=True)),
    path('pl/<path:rest>', RedirectView.as_view(url='/%(rest)s', permanent=True)),
    # Przełącznik języka (name='set_language' dopasowuje {% url 'set_language' %})
    # umieszczony poza i18n_patterns, żeby przełącznik działał w każdym języku
    # i zachowywał bieżący URL (parametr next).
    # Używamy własnego widoku z MBTApp.i18n_views, bo wbudowany set_language
    # Django nie tłumaczy URL-i prawidłowo gdy next ma inny prefiks niż aktywny
    # język (np. /de/ → pl) — PREFIX_DEFAULT_LANGUAGE=False powoduje, że cache
    # translacji nie ma wpisu dla prefiksu 'pl', więc translate_url() zwraca
    # oryginalny URL i redirect zostaje na /de/.
    # Kiosk Dotykowy MBT (ekran 4K webOS / prezentacja)
    path('kiosk/', kioskViews.kiosk_view, name='kiosk_direct'),
    path('kiosk', RedirectView.as_view(url='/kiosk/', permanent=False)),
    path('api/znajdz-opiekuna/', homeViews.lookup_sales_rep, name='lookup_sales_rep_direct'),
    path('i18n/setlang/', include('MBTApp.i18n_urls')),
    # Panel inwestycji — strefa inwestora (tylko PL, poza prefiksem językowym)
    path('panel-inwestycji/', inwestycjeViews.home, name='inwestycje_home'),
    path('panel-inwestycji/manifest.webmanifest', inwestycjeViews.manifest, name='inwestycje_manifest'),
    path('panel-inwestycji/sw.js', inwestycjeViews.service_worker, name='inwestycje_sw'),
    path('panel-inwestycji/wyloguj/', inwestycjeViews.logout_view, name='inwestycje_logout'),
    path('panel-inwestycji/wyloguj-wszedzie/', inwestycjeViews.logout_all_view, name='inwestycje_logout_all'),
    path('panel-inwestycji/cms/wgraj/', inwestycjeViews.cms_upload_url, name='inwestycje_cms_upload'),
    path('panel-inwestycji/<slug:slug>/', inwestycjeViews.detail, name='inwestycje_detail'),
    path('panel-inwestycji/<slug:slug>/dokument/<int:doc_id>/', inwestycjeViews.document, name='inwestycje_document'),
    path('panel-inwestycji/<slug:slug>/model.usdz', inwestycjeViews.model_usdz, name='inwestycje_model_usdz'),
    path('panel-inwestycji/<slug:slug>/model.bin', inwestycjeViews.model_web, name='inwestycje_model_web'),
    path('panel-inwestycji', RedirectView.as_view(url='/panel-inwestycji/', permanent=False)),
]

# Strony publiczne — z prefiksem językowym (/en/, /cs/, /sk/, /de/, /hu/; / = pl)
urlpatterns += i18n_patterns(
    path('', include('MBTApp.urls')),
    prefix_default_language=settings.PREFIX_DEFAULT_LANGUAGE,
)

# Serwowanie uploadowanych plików (MEDIA) — tylko lokalnie (DEBUG).
# Na Vercel upload trafia do Vercel Blob (pełny URL), więc to zbędne.
if settings.DEBUG:
    from django.conf.urls.static import static
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Custom error handlers
handler404 = 'MBTApp.error_handlers.handler404'
handler500 = 'MBTApp.error_handlers.handler500'
