"""Panel inwestycji — prywatny magazyn plików (Cloudflare R2) i znak wodny na PDF.

Prywatny bucket (R2_PRIVATE_BUCKET) NIE ma publicznego adresu. Pliki z niego dostaje
wyłącznie zalogowany inwestor, przez link podpisany kluczem, ważny kilka minut.

Konfiguracja (zmienne środowiskowe — Vercel → Settings → Environment Variables):
  R2_PRIVATE_BUCKET              np. mbt-inwestycje (bucket BEZ publicznego dostępu)
  R2_PRIVATE_ACCESS_KEY_ID       klucz API z dostępem tylko do tego bucketu (zalecane);
  R2_PRIVATE_SECRET_ACCESS_KEY   bez nich używane są ogólne R2_ACCESS_KEY_ID / R2_SECRET_ACCESS_KEY
  R2_ACCOUNT_ID                  wspólne z magazynem strony

W polu „Plik” dokumentu (i modelu 3D/AR) plik z prywatnego magazynu zapisujemy jako
„r2:<klucz>”, np. r2:inwestycje/12/3f9a1c2b7d4e-umowa.pdf.
"""
import io
import os
import re
import unicodedata
import uuid

PREFIX = 'r2:'
LINK_TTL = 300                    # link do pliku ważny 5 minut
UPLOAD_TTL = 3600                 # link do wgrania pliku z CMS ważny godzinę
WATERMARK_PREFIX = '_znak-wodny/'  # kopie z znakiem wodnym (reguła cyklu życia: usuwaj po 1 dniu)
DIRECT_LIMIT = 4 * 1024 * 1024    # odpowiedź Vercel max 4,5 MB — większe pliki idą linkiem


def is_private_ref(ref):
    return bool(ref) and ref.startswith(PREFIX)


def key_of(ref):
    return ref[len(PREFIX):].lstrip('/')


def _env(name):
    v = (os.getenv(name) or '').strip()
    return v or None


def config():
    """(account_id, access_key, secret_key, bucket) albo None, gdy magazyn nie jest ustawiony."""
    account = _env('R2_ACCOUNT_ID')
    if account:
        account = account.replace('https://', '').replace('http://', '').split('.')[0].strip()
    access = _env('R2_PRIVATE_ACCESS_KEY_ID') or _env('R2_ACCESS_KEY_ID')
    secret = _env('R2_PRIVATE_SECRET_ACCESS_KEY') or _env('R2_SECRET_ACCESS_KEY')
    bucket = _env('R2_PRIVATE_BUCKET')
    if not (account and access and secret and bucket):
        return None
    return account, access, secret, bucket


def configured():
    return config() is not None


def _client():
    import boto3
    from botocore.config import Config
    cfg = config()
    if not cfg:
        raise RuntimeError('Prywatny magazyn nie jest skonfigurowany: ustaw R2_PRIVATE_BUCKET '
                           '(oraz R2_ACCOUNT_ID i klucze API) w zmiennych środowiskowych.')
    account, access, secret, bucket = cfg
    client = boto3.client('s3', endpoint_url=f'https://{account}.r2.cloudflarestorage.com',
                          aws_access_key_id=access, aws_secret_access_key=secret,
                          config=Config(signature_version='s3v4'), region_name='auto')
    return client, bucket


def safe_filename(name):
    base, ext = os.path.splitext(os.path.basename(name or 'plik'))
    base = unicodedata.normalize('NFKD', base).encode('ascii', 'ignore').decode()
    base = re.sub(r'[^A-Za-z0-9._-]+', '-', base).strip('-.')[:80] or 'plik'
    ext = re.sub(r'[^A-Za-z0-9.]', '', ext.lower())[:10]
    return base + ext


def upload_url(folder, filename, content_type=None):
    """Podpisany link PUT do wgrania pliku z przeglądarki prosto do prywatnego bucketu."""
    client, bucket = _client()
    key = f'{folder.strip("/")}/{uuid.uuid4().hex[:12]}-{safe_filename(filename)}'
    params = {'Bucket': bucket, 'Key': key}
    if content_type:
        params['ContentType'] = content_type
    url = client.generate_presigned_url('put_object', Params=params, ExpiresIn=UPLOAD_TTL)
    return url, PREFIX + key


def _disposition(filename, inline):
    from urllib.parse import quote
    ascii_name = unicodedata.normalize('NFKD', filename).encode('ascii', 'ignore').decode().replace('"', '') or 'plik'
    kind = 'inline' if inline else 'attachment'
    return f'{kind}; filename="{ascii_name}"; filename*=UTF-8\'\'{quote(filename)}'


def download_url(key, filename, content_type=None, inline=False):
    """Podpisany link GET ważny LINK_TTL sekund."""
    client, bucket = _client()
    params = {'Bucket': bucket, 'Key': key,
              'ResponseContentDisposition': _disposition(filename, inline),
              'ResponseCacheControl': 'private, no-store'}
    if content_type:
        params['ResponseContentType'] = content_type
    return client.generate_presigned_url('get_object', Params=params, ExpiresIn=LINK_TTL)


def read(key):
    client, bucket = _client()
    return client.get_object(Bucket=bucket, Key=key)['Body'].read()


def write_temp(data, filename, content_type):
    """Zapisuje kopię (np. ze znakiem wodnym) pod _znak-wodny/ i zwraca jej klucz."""
    client, bucket = _client()
    key = f'{WATERMARK_PREFIX}{uuid.uuid4().hex}/{safe_filename(filename)}'
    client.put_object(Bucket=bucket, Key=key, Body=data, ContentType=content_type)
    return key


def size_of(key):
    client, bucket = _client()
    return client.head_object(Bucket=bucket, Key=key).get('ContentLength')


# --------------------------------------------------------------------------- #
# Znak wodny
# --------------------------------------------------------------------------- #
def _ascii(text):
    return unicodedata.normalize('NFKD', text or '').encode('ascii', 'ignore').decode()


def _pdf_str(text):
    """Tekst -> literał PDF (WinAnsi) z ucieczką nawiasów i backslasha."""
    raw = text.encode('cp1252', 'replace')
    return b'(' + raw.replace(b'\\', b'\\\\').replace(b'(', b'\\(').replace(b')', b'\\)') + b')'


def _rotation_cm(rot, w, h):
    """Macierz przenosząca współrzędne „tak jak widać na ekranie” na współrzędne strony (/Rotate)."""
    return {0: (1, 0, 0, 1, 0, 0), 90: (0, 1, -1, 0, w, 0),
            180: (-1, 0, 0, -1, w, h), 270: (0, -1, 1, 0, 0, h)}[rot % 360]


def _overlay_ops(vw, vh, big, foot):
    """Operatory PDF znaku wodnego w układzie widocznej strony vw x vh (punkty)."""
    import math
    from reportlab.pdfbase.pdfmetrics import stringWidth
    short = min(vw, vh)
    size = max(18.0, short / 16)
    tw = stringWidth(big, 'Helvetica-Bold', size)
    ang = math.radians(30)
    ca, sa = math.cos(ang), math.sin(ang)
    # start linii bazowej tak, by środek napisu wypadł w środku strony
    bx, by = -tw / 2, -size * 0.35
    tx = vw / 2 + bx * ca - by * sa
    ty = vh / 2 + bx * sa + by * ca
    fs = max(6.0, min(10.0, short / 80))
    f = lambda v: f'{v:.3f}'.rstrip('0').rstrip('.').encode()  # noqa: E731
    return b''.join([
        b'q /MBTwGS1 gs 0.008 0.243 0.486 rg BT /MBTwF1 ', f(size), b' Tf ',
        f(ca), b' ', f(sa), b' ', f(-sa), b' ', f(ca), b' ', f(tx), b' ', f(ty), b' Tm ',
        _pdf_str(big), b' Tj ET Q\n',
        b'q /MBTwGS2 gs 0.047 0.086 0.2 rg BT /MBTwF2 ', f(fs), b' Tf 1 0 0 1 ',
        f(fs * 1.5), b' ', f(fs * 1.2), b' Tm ', _pdf_str(foot), b' Tj ET Q\n',
    ])


def watermark_pdf(data, who, when):
    """Dodaje na każdej stronie ukośny, półprzezroczysty napis i stopkę z loginem i datą.

    Znak wodny to osobna warstwa dopisana do strony — oryginalna treść rysunku zostaje
    nietknięta (i skompresowana), więc plik prawie nie rośnie. Uwzględnia /Rotate.
    Zwraca nowe bajty PDF albo None, gdy pliku nie da się oznaczyć (np. zaszyfrowany).
    """
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import (ArrayObject, DecodedStreamObject, DictionaryObject, FloatObject,
                               NameObject)

    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            return None
        writer = PdfWriter(clone_from=reader)
        who_a, when_a = _ascii(who), _ascii(when)
        big = f'POUFNE  \u00b7  {who_a}'
        foot = (f'Pobrano: {who_a}  \u00b7  {when_a}  \u00b7  MBT Modern Building Team  '
                '\u00b7  dokument poufny, nie udostepniac')

        def font(base):
            return writer._add_object(DictionaryObject({
                NameObject('/Type'): NameObject('/Font'), NameObject('/Subtype'): NameObject('/Type1'),
                NameObject('/BaseFont'): NameObject(base), NameObject('/Encoding'): NameObject('/WinAnsiEncoding')}))

        def gstate(alpha):
            return writer._add_object(DictionaryObject({
                NameObject('/Type'): NameObject('/ExtGState'),
                NameObject('/ca'): FloatObject(alpha), NameObject('/CA'): FloatObject(alpha)}))

        extra = {'/Font': {'/MBTwF1': font('/Helvetica-Bold'), '/MBTwF2': font('/Helvetica')},
                 '/ExtGState': {'/MBTwGS1': gstate(0.10), '/MBTwGS2': gstate(0.55)}}

        def stream(raw):
            st = DecodedStreamObject()
            st.set_data(raw)
            return writer._add_object(st.flate_encode())

        q_open = stream(b'q\n')
        for page in writer.pages:
            # zasoby strony (mogą być dziedziczone z /Pages — wtedy kopiujemy do strony)
            res = page.get('/Resources')
            node = page
            while res is None and node.get('/Parent') is not None:
                node = node['/Parent'].get_object()
                res = node.get('/Resources')
            res = DictionaryObject(res.get_object()) if res is not None else DictionaryObject()
            for cat, items in extra.items():
                sub = res.get(cat)
                sub = DictionaryObject(sub.get_object()) if sub is not None else DictionaryObject()
                for k, ref in items.items():
                    sub[NameObject(k)] = ref
                res[NameObject(cat)] = sub
            page[NameObject('/Resources')] = res

            box = page.cropbox            # widoczny obszar (bywa mniejszy niż MediaBox)
            w, h = float(box.width), float(box.height)
            x0, y0 = float(box.left), float(box.bottom)
            rot = page.rotation % 360
            vw, vh = (h, w) if rot in (90, 270) else (w, h)
            a, b, c, d, e, f_ = _rotation_cm(rot, w, h)
            cm = f'1 0 0 1 {x0:.3f} {y0:.3f} cm {a} {b} {c} {d} {e:.3f} {f_:.3f} cm\n'.encode()
            overlay = stream(b'Q\nq\n' + cm + _overlay_ops(vw, vh, big, foot) + b'Q\n')

            contents = page.get('/Contents')
            if contents is None:
                parts = []
            else:
                obj = contents.get_object()
                parts = list(obj) if isinstance(obj, ArrayObject) else [contents]
            page[NameObject('/Contents')] = ArrayObject([q_open, *parts, overlay])

        writer.add_metadata({'/Subject': f'Pobrano: {who_a} {when_a}'})
        out = io.BytesIO()
        writer.write(out)
        return out.getvalue()
    except Exception:
        import logging
        logging.getLogger(__name__).exception('Znak wodny: nie udało się oznaczyć PDF')
        return None
