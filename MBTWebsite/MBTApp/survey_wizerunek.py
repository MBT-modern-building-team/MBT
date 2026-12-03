"""Ankieta Wizerunkowa MBT — definicja pytań (/ankieta-wizerunek/).

Jedno źródło prawdy: z tej listy powstaje formularz, numeracja pytań,
treść maila i zapis w bazie (SurveyResponse). Nowe pytanie = nowy wpis tutaj.
`id` pytania nie zmieniaj po starcie ankiety — po nim CMS rozpoznaje odpowiedzi
(np. NPS, zgody na referencję).
"""

NIE_WIEM = 'Nie wiem / nie dotyczy'
NIE_DOTYCZY = 'Nie dotyczy'
INNE = 'Inne'
TAK_NIE = ['Zdecydowanie tak', 'Raczej tak', 'Trudno powiedzieć', 'Raczej nie', 'Zdecydowanie nie']

# Zgody (sekcja końcowa — widoczna tylko, gdy podano imię i nazwisko oraz firmę)
ZGODA_REF_Z_NAZWA = 'Zgadzam się na wykorzystanie mojej opinii jako referencji MBT z podaniem nazwy firmy'
ZGODA_REF_BEZ_NAZWY = 'Zgadzam się na wykorzystanie mojej opinii jako referencji MBT bez podawania nazwy firmy'
ZGODA_KONTAKT = 'Proszę o kontakt w sprawie wyników ankiety'


def scale(id, text):
    return {'id': id, 'type': 'scale', 'text': text, 'options': ['1', '2', '3', '4', '5', NIE_WIEM]}


def single(id, text, options, other=False, followup=None):
    return {'id': id, 'type': 'single', 'text': text, 'options': list(options), 'other': other,
            'followup': followup}


def multi(id, text, options, other=False, max_choices=None):
    return {'id': id, 'type': 'multi', 'text': text, 'options': list(options), 'other': other,
            'max_choices': max_choices}


def text(id, text):
    return {'id': id, 'type': 'text', 'text': text}


def matrix(id, text, rows):
    return {'id': id, 'type': 'matrix', 'text': text, 'rows': rows,
            'options': ['1', '2', '3', '4', '5', NIE_DOTYCZY]}


def nps(id, text, followup=None):
    return {'id': id, 'type': 'nps', 'text': text, 'options': [str(i) for i in range(11)],
            'followup': followup}


def section(title, questions, conditional=False):
    return {'title': title, 'questions': questions, 'conditional': conditional}


SECTIONS = [
    section('Państwa współpraca z MBT', [
        single('rola', 'Jaką rolę pełnią Państwo przy inwestycjach?', [
            'Zarząd / właściciel',
            'Dyrektor techniczny / ds. inwestycji',
            'Project manager po stronie Inwestora',
            'Inwestor zastępczy / nadzór',
            'Zakupy',
        ], other=True),
        single('zrodlo', 'Skąd dowiedzieli się Państwo o MBT?', [
            'Rekomendacja',
            'Wcześniejsza współpraca',
            'Zapytanie ofertowe / przetarg',
            'Strona mbt.pl',
            'LinkedIn',
            'Wydarzenia branżowe',
            'Banery na budowach',
        ], other=True),
        multi('wybor', 'Co zdecydowało o wyborze MBT?', [
            'Cena',
            'Doświadczenie w podobnych obiektach',
            'Rekomendacja',
            'Terminy realizacji',
            'Formuła Zaprojektuj i Wybuduj',
            'Kontakt z zarządem / opiekunem handlowym',
            'Referencje',
        ], other=True, max_choices=3),
    ]),
    section('Ogólne postrzeganie marki MBT', [
        scale('q1', 'Jak ogólnie oceniają Państwo markę MBT?'),
        text('q2', 'Jakie 3 słowa lub skojarzenia przychodzą Państwu na myśl, gdy słyszą Państwo „MBT”?'),
        scale('q3', 'Na ile MBT jest, Państwa zdaniem, marką łatwą do zapamiętania?'),
        scale('q4', 'Jak oceniają Państwo profesjonalizm marki MBT w porównaniu z innymi firmami z branży budowlanej?'),
        single('q5', 'Czy marka MBT wzbudza zaufanie jako partner biznesowy przy realizacji dużych inwestycji?', TAK_NIE),
        single('q6', 'Czy Państwa zdaniem obecny wizerunek MBT odpowiada skali i charakterowi realizowanych przez nas inwestycji?', ['Zdecydowanie tak', 'Raczej tak', 'Częściowo', 'Raczej nie', 'Zdecydowanie nie']),
    ]),
    section('Logo i identyfikacja wizualna', [
        scale('q7', 'Jak oceniają Państwo obecne logo MBT?'),
        scale('q8', 'Jak oceniają Państwo spójność wizualną materiałów MBT – logo, kolory, typografia, grafiki, banery, dokumenty itp.?'),
        single('q9', 'Czy obecna identyfikacja wizualna MBT kojarzy się Państwu z firmą nowoczesną i profesjonalną?', TAK_NIE),
        single('q10', 'Czy uważają Państwo, że logo MBT jest łatwe do zapamiętania?', TAK_NIE),
        text('q11', 'Czy zmieniliby Państwo coś w obecnym logo lub identyfikacji wizualnej MBT? Jeśli tak, co?'),
    ]),
    section('Banery, oznakowanie i materiały offline', [
        scale('q12', 'Jak oceniają Państwo wygląd banerów MBT umieszczanych na inwestycjach?'),
        scale('q13', 'Czy banery i oznakowanie MBT są, Państwa zdaniem, dobrze widoczne i czytelne z perspektywy osoby znajdującej się poza terenem inwestycji?'),
        single('q14', 'Czy sposób prezentowania MBT na terenie inwestycji buduje wizerunek dużej i profesjonalnej firmy?', TAK_NIE),
        scale('q15', 'Jak oceniają Państwo materiały drukowane MBT – foldery, katalogi, ulotki, wizytówki itp.?'),
        text('q16', 'Jakie elementy oznakowania inwestycji lub materiałów promocyjnych MBT warto Państwa zdaniem poprawić?'),
    ]),
    section('Strona internetowa', [
        scale('q17', 'Jak oceniają Państwo obecną stronę internetową MBT pod względem wyglądu?'),
        scale('q18', 'Jak oceniają Państwo stronę internetową pod względem czytelności i łatwości znalezienia najważniejszych informacji?'),
        single('q19', 'Czy po wejściu na stronę internetową MBT otrzymują Państwo wystarczająco szybko informację o tym, czym zajmuje się firma i jakie inwestycje realizuje?', TAK_NIE),
        text('q20', 'Jakich informacji lub elementów najbardziej brakuje Państwu na stronie MBT?'),
        single('q21', 'Czy sposób prezentacji realizowanych inwestycji na stronie MBT wpływa na Państwa ocenę firmy jako potencjalnego wykonawcy?', ['Zdecydowanie tak', 'Raczej tak', 'W niewielkim stopniu', 'Nie', 'Trudno powiedzieć']),
    ]),
    section('Komunikacja i adres e-mail', [
        scale('q22', 'Jak oceniają Państwo obecny adres e-mail MBT: hi@mbt.pl?'),
        single('q23', 'Czy adres hi@mbt.pl jest dla Państwa łatwy do zapamiętania?', TAK_NIE),
        single('q24', 'Która forma adresu kontaktowego wydaje się Państwu bardziej odpowiednia dla firmy budowlanej działającej w segmencie B2B?', ['hi@mbt.pl', 'biuro@mbt.pl', 'Obie są odpowiednie'], other=True),
        single('q25', 'Czy określenie „hi@” odbierają Państwo jako nowoczesne i przyjazne, czy raczej jako mniej formalne?', ['Zdecydowanie nowoczesne i przyjazne', 'Raczej nowoczesne i przyjazne', 'Neutralne', 'Raczej zbyt nieformalne', 'Zdecydowanie zbyt nieformalne']),
        scale('q26', 'Czy sposób komunikacji MBT – e-mail, telefon, dokumenty, oferty i kontakt z przedstawicielami firmy – sprawia wrażenie spójnego i profesjonalnego?'),
    ]),
    section('Realizacja inwestycji i współpraca', [
        matrix('realizacja', 'Jak oceniają Państwo realizację przez MBT w poszczególnych obszarach?', [
            ('harmonogram', 'Dotrzymanie harmonogramu'),
            ('budzet', 'Kontrola budżetu i rozliczenia robót dodatkowych'),
            ('jakosc', 'Jakość wykonania'),
            ('kierownik', 'Kierownik budowy i zespół na budowie'),
            ('bhp', 'BHP i porządek na budowie'),
            ('odbiory', 'Odbiory i dokumentacja powykonawcza'),
            ('ve', 'Optymalizacja kosztów na etapie projektu (Value Engineering)'),
            ('gwarancja', 'Obsługa gwarancyjna'),
        ]),
        single('bez_komplikacji', 'Czy współpraca z MBT była, Państwa zdaniem, „bez komplikacji”?', [
            'Zdecydowanie tak', 'Raczej tak', 'Częściowo', 'Raczej nie', 'Zdecydowanie nie',
        ], followup=('bez_komplikacji_gdzie', 'Gdzie pojawiły się komplikacje? (opcjonalnie)')),
        scale('q27', 'Jak oceniają Państwo komunikację MBT podczas realizacji inwestycji?'),
        scale('q28', 'Jak oceniają Państwo sposób prezentowania kompetencji i doświadczenia MBT potencjalnym inwestorom?'),
        single('na_tle', 'Na tle innych wykonawców, z którymi Państwo współpracowali, MBT wypada:', [
            'Wyraźnie lepiej', 'Lepiej', 'Porównywalnie', 'Słabiej', 'Wyraźnie słabiej', 'Nie mam porównania',
        ]),
        nps('nps', 'Na ile prawdopodobne jest, że polecą Państwo MBT innej firmie planującej inwestycję?',
            followup=('nps_powod', 'Co zdecydowało o tej ocenie?')),
    ]),
    section('Kierunek przyszłej identyfikacji wizualnej MBT', [
        text('q31', 'Czy jest coś, czego Państwa zdaniem MBT zdecydowanie nie powinno zmieniać w swoim obecnym wizerunku lub sposobie działania?'),
        text('q32', 'Czy chcieliby Państwo przekazać nam dodatkowe uwagi dotyczące marki MBT, naszej komunikacji lub współpracy?'),
        multi('q33', 'Gdyby mieli Państwo opisać idealny wizerunek MBT, jakie 3–5 cech powinien on komunikować?', ['Profesjonalizm', 'Stabilność', 'Doświadczenie', 'Nowoczesność', 'Innowacyjność', 'Solidność', 'Wiarygodność', 'Prestiż', 'Skala działania', 'Dynamika', 'Technologia', 'Bezpieczeństwo', 'Terminowość', 'Elastyczność'], other=True),
        single('q34', 'Który kierunek wizualny najbardziej pasowałby, Państwa zdaniem, do marki MBT?', ['Klasyczny i korporacyjny', 'Nowoczesny i minimalistyczny', 'Technologiczny i innowacyjny', 'Mocny, przemysłowy i wyrazisty', 'Premium i prestiżowy', 'Dynamiczny i nowoczesny', 'Połączenie kilku powyższych', 'Trudno powiedzieć']),
        single('q35', 'Jakiego charakteru kolorystyka powinna mieć marka MBT?', ['Ciemna i stonowana', 'Jasna i minimalistyczna', 'Mocno kontrastowa', 'Industrialna', 'Elegancka/premium', 'Technologiczna', 'Obecna kolorystyka jest odpowiednia', 'Trudno powiedzieć']),
        text('q36', 'Jak powinna wyglądać komunikacja wizualna MBT, aby wyróżniać firmę na tle konkurencji?'),
        single('q37', 'Czy Państwa zdaniem MBT powinno mocniej eksponować skalę realizowanych inwestycji – np. powierzchnie obiektów, wartość inwestycji, marki inwestorów, lokalizacje i zakres realizacji?', ['Zdecydowanie tak', 'Raczej tak', 'Nie ma to większego znaczenia', 'Raczej nie', 'Zdecydowanie nie']),
        text('q38', 'Jakie elementy powinny być najbardziej charakterystyczne dla marki MBT, aby można było rozpoznać ją bez czytania nazwy firmy?'),
        single('q39', 'Czy MBT powinno posiadać jeden wyraźny, konsekwentnie stosowany styl wizualny we wszystkich punktach kontaktu z klientem – od inwestycji i banerów po stronę internetową, social media, oferty i dokumenty?', TAK_NIE),
        text('q40', 'Gdyby mieli Państwo wskazać jeden element obecnej identyfikacji MBT, który warto zachować bez zmian, co by to było?'),
        text('q41', 'Gdyby mieli Państwo wskazać jeden element identyfikacji MBT, który zdecydowanie wymaga zmiany, co by to było?'),
    ]),
    section('Social media MBT', [
        single('q42', 'Czy mieli Państwo kontakt z profilem MBT w mediach społecznościowych?', ['Tak, regularnie', 'Tak, kilka razy', 'Tak, ale bardzo sporadycznie', 'Nie przypominam sobie']),
        scale('q43', 'Jak oceniają Państwo obecność MBT w mediach społecznościowych?'),
        scale('q44', 'Jak profesjonalnie, Państwa zdaniem, MBT prezentuje się w social mediach w porównaniu z innymi firmami budowlanymi?'),
        multi('q45', 'Jakie treści publikowane przez MBT są dla Państwa najbardziej wartościowe?', ['Zdjęcia i filmy z realizacji', 'Prezentacja gotowych obiektów', 'Postęp prac na budowie', 'Informacje o nowych inwestycjach', 'Informacje o firmie i zespole', 'Materiały techniczne', 'Kulisy realizacji', 'Filmy/reels', 'Opinie i rekomendacje inwestorów', 'Informacje branżowe'], other=True),
        text('q46', 'Jakiego rodzaju treści powinno być, Państwa zdaniem, więcej na profilach MBT?'),
        single('q47', 'Czy materiały publikowane przez MBT w social mediach zwiększają Państwa zaufanie do firmy jako wykonawcy?', ['Zdecydowanie tak', 'Raczej tak', 'W niewielkim stopniu', 'Nie', 'Trudno powiedzieć']),
        single('q48', 'Czy sposób prezentowania inwestycji MBT w social mediach pokazuje wystarczająco dobrze skalę i jakość realizowanych projektów?', ['Zdecydowanie tak', 'Raczej tak', 'Częściowo', 'Raczej nie', 'Zdecydowanie nie']),
        single('q49', 'Jakiego charakteru powinny być social media MBT?', ['Bardziej formalne i biznesowe', 'Bardziej nowoczesne i dynamiczne', 'Bardziej techniczne i eksperckie', 'Bardziej „ludzkie” – z zespołem i pracownikami', 'Bardziej nastawione na prezentację inwestycji', 'Połączenie wszystkich powyższych', 'Obecny kierunek jest odpowiedni']),
        text('q50', 'Jakie pierwsze wrażenie powinien wywoływać profil MBT u osoby, która pierwszy raz na niego trafia?'),
        single('q51', 'Czy uważają Państwo, że obecność MBT w social mediach jest dziś ważnym elementem budowania wiarygodności firmy wobec inwestorów i partnerów biznesowych?', TAK_NIE),
        text('q52', 'Gdyby mieli Państwo jednym zdaniem opisać, jak obecnie postrzegają Państwo MBT na podstawie jego obecności w internecie i social mediach, jak brzmiałoby to zdanie?'),
    ]),
    section('Pytanie końcowe', [
        text('q53', 'Wyobraźmy sobie, że za 2–3 lata MBT ma być jedną z najbardziej rozpoznawalnych firm wykonawczych w swoim segmencie. Co Państwa zdaniem powinno zmienić się w naszym wizerunku, komunikacji i sposobie prezentowania firmy, aby osiągnąć ten cel?'),
    ]),
    section('Na koniec (opcjonalnie)', [
        multi('zgody', 'Czy możemy wykorzystać Państwa opinię?', [
            ZGODA_REF_Z_NAZWA,
            ZGODA_REF_BEZ_NAZWY,
            ZGODA_KONTAKT,
        ]),
        single('plany', 'Czy w ciągu 12–24 miesięcy planują Państwo kolejną inwestycję budowlaną?', [
            'Tak', 'Możliwe', 'Nie', 'Wolę nie odpowiadać',
        ]),
    ], conditional=True),
]

ROMAN = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV']


def numbered_sections():
    """Sekcje z numerami rzymskimi i kolejnymi numerami pytań (do szablonu i maila)."""
    out, n = [], 0
    for i, sec in enumerate(SECTIONS):
        qs = []
        for q in sec['questions']:
            n += 1
            qs.append({**q, 'number': n})
        out.append({**sec, 'roman': ROMAN[i], 'questions': qs})
    return out


BRAK = 'Brak odpowiedzi'
MAX_TEXT = 10000
MAX_OTHER = 500


def collect_answers(post, identified):
    """Odpowiedzi z formularza (request.POST) jako lista
    [{'id', 'question', 'answer'}] w kolejności pytań.

    Przyjmuje tylko wartości zdefiniowane w ankiecie. Sekcja warunkowa (zgody,
    plany inwestycyjne, kontakt) liczy się tylko, gdy podano imię i firmę.
    """
    out = []

    def add(id, question, answer):
        out.append({'id': id, 'question': question, 'answer': answer or BRAK})

    for sec in numbered_sections():
        active = identified or not sec['conditional']
        for q in sec['questions']:
            title = f"{q['number']}. {q['text']}"
            qid, qtype = q['id'], q['type']

            if qtype == 'matrix':
                for row_id, row_label in q['rows']:
                    val = post.get(f'{qid}__{row_id}', '') if active else ''
                    add(f'{qid}__{row_id}', f"{title} – {row_label}", val if val in q['options'] else '')
            elif qtype == 'text':
                add(qid, title, post.get(qid, '').strip()[:MAX_TEXT] if active else '')
            else:
                allowed = set(q['options']) | ({INNE} if q.get('other') else set())
                values = [v for v in post.getlist(qid) if v in allowed] if active else []
                values = list(dict.fromkeys(values))  # bez duplikatów, kolejność zachowana
                if qtype != 'multi':
                    values = values[:1]
                elif q.get('max_choices'):
                    values = values[:q['max_choices']]
                if INNE in values:
                    other = post.get(f'{qid}_other', '').strip()[:MAX_OTHER]
                    values[values.index(INNE)] = f'Inne: {other}' if other else INNE
                add(qid, title, ', '.join(values))

            if q.get('followup'):
                fid, flabel = q['followup']
                add(fid, f"{title} – {flabel}", post.get(fid, '').strip()[:MAX_TEXT] if active else '')

            if qid == 'zgody':
                contact = post.get('contact_info', '').strip()[:200] if active else ''
                if ZGODA_KONTAKT not in post.getlist('zgody'):
                    contact = ''
                add('kontakt', f"{q['number']}. Dane do kontaktu", contact)
    return out


def answer_by_id(answers, id):
    """Odpowiedź o danym id z zapisanej listy (None, gdy brak lub „Brak odpowiedzi”)."""
    for a in answers or []:
        if a.get('id') == id:
            return None if a.get('answer') == BRAK else a.get('answer')
    return None
