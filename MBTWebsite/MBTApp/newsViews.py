from django.shortcuts import render
from django.http import Http404
from django.utils.text import Truncator
from django.utils.translation import gettext_lazy as _
from MBTApp import mbt_orm
from MBTApp.article_format import article_blocks, plain_body

SIDEBAR_LIMIT = 6


def _plain_text(value):
    return mbt_orm._plain_text(value or '').strip()


def _with_teaser(article):
    """Kopia artykułu z zajawką: skrót z CMS, a gdy go brak — początek treści."""
    teaser = _plain_text(article.get('excerpt')) or plain_body(
        article_blocks(article.get('text', ''), article.get('title', '')))
    return {**article, 'teaser': teaser}


def blog(request):
    lang = request.LANGUAGE_CODE
    data = {
        'title': _('Blog'),
        'subTitle': _('Blog'),
        'articles': [_with_teaser(a) for a in mbt_orm.get_articles(lang)],
    }
    return render(request, "news/blog.html", data)


def articleDetail(request, slug):
    lang = request.LANGUAGE_CODE
    article = mbt_orm.get_article_by_slug(slug, lang)
    if article is None:
        raise Http404(_("Artykuł nie istnieje"))
    article = dict(article)
    blocks = article_blocks(article.get('text', ''), article.get('title', ''))
    article['blocks'] = blocks

    meta_desc = (_plain_text(article.get('excerpt')) or plain_body(blocks)).strip()
    if meta_desc:
        meta_desc = Truncator(' '.join(meta_desc.split())).chars(160)
    else:
        meta_desc = article.get('title')

    others = [a for a in mbt_orm.get_articles(lang) if a['slug'] != slug]
    data = {
        'title': article['title'],
        'meta_description': meta_desc,
        'subTitle': _('Blog'),
        'article': article,
        'articles': others[:SIDEBAR_LIMIT],
    }
    return render(request, "news/blogDetails.html", data)