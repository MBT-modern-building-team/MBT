from django.shortcuts import render

def handler404(request, exception, template_name='404.html'):
    context = {
        'title': 'Page Not Found',
        'error_code': 404,
        'error_message': 'The page you are looking for might have been removed or is temporarily unavailable.'
    }
    return render(request, template_name, context, status=404)

def handler500(request, template_name='500.html'):
    context = {
        'title': 'Server Error',
        'error_code': 500,
        'error_message': 'An error occurred while processing your request. Please try again later.'
    }
    return render(request, template_name, context, status=500)


LOGIN_PATHS = ('/admin/login/', '/admin-budowa/login/')


def csrf_failure(request, reason=''):
    """Błąd CSRF przy logowaniu nie kończy się stroną 403.

    Typowy przypadek: formularz logowania wysłany dwa razy (autouzupełnianie
    hasła, Enter + klik, stara karta). Pierwszy POST loguje i zmienia token
    CSRF, drugi trafia ze starym tokenem. Zalogowany użytkownik idzie więc do
    `next`, a niezalogowany dostaje świeży formularz logowania. Pozostałe
    przypadki obsługuje standardowy widok Django (403).
    """
    from django.http import HttpResponseRedirect
    from django.utils.http import url_has_allowed_host_and_scheme
    from django.views.csrf import csrf_failure as default_csrf_failure

    if request.path.startswith('/panel-inwestycji/'):
        # Panel inwestycji: stara karta / token wymieniony przez logowanie w CMS.
        # Zamiast strony 403 — świeży formularz logowania z krótką informacją.
        from urllib.parse import urlencode
        params = {'odswiezono': '1'}
        nxt = request.POST.get('next') or ''
        if nxt.startswith('/panel-inwestycji/'):
            params['next'] = nxt
        return HttpResponseRedirect('/panel-inwestycji/?' + urlencode(params))
    if request.path in LOGIN_PATHS:
        user = getattr(request, 'user', None)
        if user is not None and user.is_authenticated:
            target = request.POST.get('next') or request.GET.get('next') or ''
            if not url_has_allowed_host_and_scheme(
                target, allowed_hosts={request.get_host()}, require_https=request.is_secure()
            ):
                target = '/admin/' if request.path.startswith('/admin/') else '/admin-budowa/panel/'
            return HttpResponseRedirect(target)
        return HttpResponseRedirect(request.get_full_path())
    return default_csrf_failure(request, reason=reason)
