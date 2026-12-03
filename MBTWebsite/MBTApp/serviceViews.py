import logging

logger = logging.getLogger(__name__)
from django.shortcuts import render, redirect
from django.utils.translation import gettext_lazy as _
from MBTApp import mbt_orm
from MBTApp import survey_wizerunek as survey


def service(request):
    lang = request.LANGUAGE_CODE
    projects = mbt_orm.get_projects(lang)
    completed = [p for p in projects if p.get('type') == 'realizacja-zrealizow'][:6]
    data = {
        'title': _('Oferta'),
        'subTitle': _('Oferta'),
        'completed': completed,
        'sectors': [s for s in mbt_orm.get_sectors(lang) if s.get('slug')],
        'site': mbt_orm.get_site(lang),
        'breadcrumb': True,
    }
    return render(request, "service/service.html", data)


def generalContracting(request):
    """Landing: Generalne Wykonawstwo (Google Ads) — pełna sprzedażowa podstrona."""
    lang = request.LANGUAGE_CODE
    projects = mbt_orm.get_projects(lang)
    completed = [p for p in projects if p.get('type') == 'realizacja-zrealizow'][:6]
    articles = mbt_orm.get_articles(lang)[:3]
    data = {
        'title': _('Generalne Wykonawstwo'),
        'subTitle': _('Oferta'),
        'completed': completed,
        'articles': articles,
        'sectors': mbt_orm.get_sectors(lang),
        'sales_reps': mbt_orm.get_sales_reps(lang),
        'site': mbt_orm.get_site(lang),
        'breadcrumb': True,
    }
    return render(request, "service/generalContracting.html", data)


def halePrzemyslowe(request):
    lang = request.LANGUAGE_CODE
    projects = mbt_orm.get_projects(lang)
    completed = [p for p in projects if p.get('type') == 'realizacja-zrealizow'][:3]
    data = {
        'title': _('Hale Przemysłowe'),
        'meta_title': _('Generalny Wykonawca Hal Przemysłowych i Produkcyjnych - Projektowanie i Budowa - MBT'),
        'meta_description': _('MBT to Generalny Wykonawca hal przemysłowych i produkcyjnych. Oferujemy projektowanie i budowę obiektów pod klucz. Poznaj naszą ofertę i realizacje!'),
        'subTitle': _('Oferta'),
        'completed': completed,
        'site': mbt_orm.get_site(lang),
        'breadcrumb': True,
    }
    return render(request, "service/hale_przemyslowe.html", data)


def haleMagazynowe(request):
    lang = request.LANGUAGE_CODE
    projects = mbt_orm.get_projects(lang)
    completed = [p for p in projects if p.get('type') == 'realizacja-zrealizow'][:3]
    data = {
        'title': _('Hale Magazynowe'),
        'meta_title': _('Budowa Hal Magazynowych i Centrów Logistycznych - Projekt Magazynu - MBT'),
        'meta_description': _('Budowa hal magazynowych i centrów logistycznych z MBT. Tworzymy funkcjonalny projekt magazynu dopasowany do Twojego biznesu. Skontaktuj się z nami!'),
        'subTitle': _('Oferta'),
        'completed': completed,
        'site': mbt_orm.get_site(lang),
        'breadcrumb': True,
    }
    return render(request, "service/hale_magazynowe.html", data)


def obiektyKomercyjne(request):
    lang = request.LANGUAGE_CODE
    projects = mbt_orm.get_projects(lang)
    completed = [p for p in projects if p.get('type') == 'realizacja-zrealizow'][:3]
    data = {
        'title': _('Obiekty Komercyjne'),
        'meta_title': _('Budowa Obiektów Handlowych - Projektowanie Hal Komercyjnych - MBT'),
        'meta_description': _('Projekt i budowa obiektów handlowych z MBT. Tworzymy nowoczesne hale komercyjne dopasowane do Twojego biznesu. Skontaktuj się i sprawdź szczegóły!'),
        'subTitle': _('Oferta'),
        'completed': completed,
        'site': mbt_orm.get_site(lang),
        'breadcrumb': True,
    }
    return render(request, "service/obiekty_komercyjne.html", data)


def sectorDetail(request, slug):
    lang = request.LANGUAGE_CODE
    projects = mbt_orm.get_projects(lang)
    completed = [p for p in projects if p.get('type') == 'realizacja-zrealizow'][:3]
    
    # Próba załadowania szablonu dedykowanego dla danego sektora
    template_name = f"service/sectors/{slug}.html"
    
    # Generujemy czytelny tytuł ze sluga np. 'konstrukcje-stalowe' -> 'Konstrukcje stalowe'
    readable_title = slug.replace('-', ' ').capitalize()
    
    sector_obj = None
    try:
        from MBTApp.models import Sector
        sector_obj = Sector.objects.filter(slug=slug).first()
    except Exception:
        logger.warning('Fallback po błędzie', exc_info=True)
        
    if sector_obj and sector_obj.title:
        readable_title = sector_obj.title
        
    meta_desc = None
    if sector_obj and sector_obj.opis:
        meta_desc = sector_obj.opis.strip()
    if not meta_desc:
        meta_desc = _("Projektowanie i budowa: %(sector)s. Kompleksowe generalne wykonawstwo inwestycji przemysłowych i komercyjnych w MBT Modern Building Team.") % {'sector': readable_title}
    
    data = {
        'title': readable_title,
        'meta_description': meta_desc,
        'subTitle': _('Oferta'),
        'completed': completed,
        'site': mbt_orm.get_site(lang),
        'breadcrumb': True,
    }
    
    from django.template.exceptions import TemplateDoesNotExist
    try:
        return render(request, template_name, data)
    except TemplateDoesNotExist:
        from django.http import Http404
        raise Http404(f"Template {template_name} not found")

from django.core.mail import send_mail
from django.contrib import messages
from django.conf import settings

def uroczystosc(request):
    lang = request.LANGUAGE_CODE
    
    if request.method == 'POST':
        company = request.POST.get('company', '')
        contact_person = request.POST.get('contact_person', '')
        contact_info = request.POST.get('contact_info', '')
        location = request.POST.get('location', '')
        
        event_types = request.POST.getlist('event_type[]')
        event_type_other = request.POST.get('event_type_other', '')
        if 'Inne' in event_types and event_type_other:
            event_types.remove('Inne')
            event_types.append(f'Inne: {event_type_other}')
        
        event_date = request.POST.get('event_date', '')
        guests_count = request.POST.get('guests_count', '')
        seating = request.POST.get('seating', '')
        weather = request.POST.getlist('weather[]')
        
        investor_zone = request.POST.get('investor_zone', '')
        investor_tables = request.POST.get('investor_tables', '')
        if investor_zone == 'Tak' and investor_tables:
            investor_zone = f"Tak, {investor_tables} stołów"
            
        branding = request.POST.getlist('branding[]')
        media = request.POST.get('media', '')
        catering = request.POST.getlist('catering[]')
        audio = request.POST.getlist('audio[]')
        comments = request.POST.get('comments', '')
        
        subject = f"Nowe zapytanie o organizację uroczystości budowlanej: {company}"
        message_body = f"""
Formularz Organizacji Uroczystości Budowlanej – MBT

CZĘŚĆ 1: INFORMACJE PODSTAWOWE
Firma (Inwestor): {company}
Osoba kontaktowa: {contact_person}
Dane kontaktowe: {contact_info}
Lokalizacja: {location}

CZĘŚĆ 2: CHARAKTERYSTYKA WYDARZENIA
Rodzaj uroczystości: {', '.join(event_types)}
Data i godzina: {event_date}
Liczba uczestników: {guests_count}

CZĘŚĆ 3: LOGISTYKA, INFRASTRUKTURA I KOMFORT
Układ widowni: {seating}
Zabezpieczenie przed pogodą: {', '.join(weather)}
Strefa Inwestora: {investor_zone}

CZĘŚĆ 4: OPRAWA WIZUALNA, PR I MULTIMEDIA
Branding wydarzenia: {', '.join(branding)}
Obsługa medialna: {media}

CZĘŚĆ 5: USŁUGI DODATKOWE
Catering: {', '.join(catering)}
Oprawa dźwiękowa: {', '.join(audio)}

Uwagi dodatkowe:
{comments}
"""
        try:
            recipient = 'm.dziubek@mbt.pl'
            send_mail(
                subject,
                message_body,
                settings.DEFAULT_FROM_EMAIL if hasattr(settings, 'DEFAULT_FROM_EMAIL') else 'no-reply@mbt.pl',
                [recipient],
                fail_silently=False,
            )
            messages.success(request, _("Dziękujemy! Twój formularz został pomyślnie wysłany. Skontaktujemy się z Tobą wkrótce."))
        except Exception as e:
            messages.error(request, _(f"Wystąpił błąd podczas wysyłania formularza. Spróbuj ponownie lub skontaktuj się z nami bezpośrednio. (Szczegóły: {e})"))

    data = {
        'title': _('Uroczystość Rozpoczęcia Inwestycji'),
        'subTitle': _('Oferta'),
        'site': mbt_orm.get_site(lang),
        'breadcrumb': True,
    }
    return render(request, "service/uroczystosc.html", data)


def ankieta_wizerunek(request):
    lang = request.LANGUAGE_CODE

    if request.method == 'POST':
        # Honeypot: pole niewidoczne dla ludzi; boty je wypełniają.
        if request.POST.get('website', '').strip():
            logger.info("Ankieta wizerunkowa: odrzucono zgłoszenie z wypełnionym honeypotem")
            messages.success(request, _("Dziękujemy! Ankieta została wysłana i pomoże nam w dalszym rozwoju."))
            return redirect('ankieta_wizerunek')

        company_raw = request.POST.get('company_name', '').strip()[:300]
        person_raw = request.POST.get('person_name', '').strip()[:300]
        company_name = company_raw or 'Nie podano'
        person_name = person_raw or 'Nie podano'
        answers_data = survey.collect_answers(request.POST, identified=bool(company_raw and person_raw))

        message_body = "Wypełniono nową Ankietę Wizerunkową MBT:\n\n"
        message_body += f"Firma: {company_name}\n"
        message_body += f"Osoba: {person_name}\n"
        answered = sum(1 for a in answers_data if a['answer'] != survey.BRAK)
        message_body += f"Wypełnione pola: {answered} z {len(answers_data)}\n"
        nps_val = survey.answer_by_id(answers_data, 'nps')
        consents = survey.answer_by_id(answers_data, 'zgody') or ''
        flags = []
        if nps_val is not None:
            flags.append(f"NPS {nps_val}")
            message_body += f"NPS (0–10): {nps_val}\n"
        if survey.ZGODA_REF_Z_NAZWA in consents or survey.ZGODA_REF_BEZ_NAZWY in consents:
            flags.append("zgoda na referencję")
        if survey.ZGODA_KONTAKT in consents:
            flags.append("PROŚBA O KONTAKT")
            message_body += f"Kontakt: {survey.answer_by_id(answers_data, 'kontakt') or 'nie podano'}\n"
        message_body += "\n"
        message_body += "=" * 40 + "\n\n"
        for a in answers_data:
            message_body += f"{a['question']}\nOdp: {a['answer']}\n\n"

        # Najpierw zapis w bazie — odpowiedzi nie przepadną, nawet gdy mail nie wyjdzie.
        response_obj = None
        try:
            from MBTApp.models import SurveyResponse
            forwarded = request.META.get('HTTP_X_FORWARDED_FOR', '')
            ip = (forwarded.split(',')[0].strip() if forwarded else request.META.get('REMOTE_ADDR')) or None
            response_obj = SurveyResponse.objects.create(
                company_name=company_raw,
                person_name=person_raw,
                answers=answers_data,
                ip_address=ip,
                user_agent=request.META.get('HTTP_USER_AGENT', '')[:500],
            )
        except Exception:
            logger.exception("Ankieta wizerunkowa: błąd zapisu w bazie")

        subject = f"Nowa Ankieta Wizerunkowa MBT - {company_name}" + (f" ({', '.join(flags)})" if flags else "")
        recipient = 'm.dziubek@mbt.pl'

        try:
            send_mail(
                subject,
                message_body,
                getattr(settings, 'DEFAULT_FROM_EMAIL', 'no-reply@mbt.pl'),
                [recipient],
                fail_silently=False,
            )
            if response_obj is not None:
                response_obj.email_sent = True
                response_obj.save(update_fields=['email_sent'])
            messages.success(request, _("Dziękujemy! Ankieta została wysłana i pomoże nam w dalszym rozwoju."))
        except Exception:
            logger.exception("Ankieta wizerunkowa: błąd wysyłki maila")
            if response_obj is not None:
                # Odpowiedzi są w bazie (CMS) — dla wypełniającego to sukces.
                messages.success(request, _("Dziękujemy! Ankieta została wysłana i pomoże nam w dalszym rozwoju."))
            else:
                messages.error(request, _("Wystąpił błąd podczas wysyłania ankiety. Prosimy spróbować ponownie za chwilę lub skontaktować się z nami bezpośrednio."))

        # Post/Redirect/Get – odświeżenie strony nie wyśle ankiety ponownie.
        return redirect('ankieta_wizerunek')

    data = {
        'sections': survey.numbered_sections(),
        'title': _('Ankieta Wizerunkowa'),
        'subTitle': _('Ankieta'),
        'site': mbt_orm.get_site(lang),
        'breadcrumb': True,
    }
    return render(request, "service/ankieta-wizerunek.html", data)
