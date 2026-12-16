from django.test import SimpleTestCase

from MBTApp.article_format import article_blocks


def _words(value):
    return value.split()


class ArticleBlocksTests(SimpleTestCase):
    def test_lines_become_paragraphs_headings_and_bullets(self):
        text = ('Wstęp do artykułu.\n\nJeden partner\nOdpowiedzialność spoczywa na jednej firmie.\n'
                '🔹 Hala produkcyjna')
        self.assertEqual([b['type'] for b in article_blocks(text)], ['p', 'h', 'p', 'li'])

    def test_first_line_repeating_title_is_skipped(self):
        blocks = article_blocks('🚀 Biznes to ludzie!\nTreść posta.', title='BIZNES TO LUDZIE!')
        self.assertEqual(blocks, [{'type': 'p', 'text': 'Treść posta.'}])

    def test_long_blob_is_split_only_between_sentences(self):
        text = ' '.join(f'To jest zdanie numer {i} o budowie hali.' for i in range(60))
        blocks = article_blocks(text)
        self.assertGreater(len(blocks), 1)
        self.assertTrue(all(b['text'].endswith('.') for b in blocks))
        self.assertEqual(_words(' '.join(b['text'] for b in blocks)), _words(text))

    def test_nbsp_marks_headings_and_entities_are_decoded(self):
        intro = 'Roboty ziemne to ważny etap inwestycji. ' * 3
        text = f'Wprowadzenie &nbsp;{intro}Bilans mas ziemnych &nbsp;Koszt Design &amp; Build.'
        blocks = article_blocks(text)
        self.assertEqual([b['text'] for b in blocks if b['type'] == 'h'],
                         ['Wprowadzenie', 'Bilans mas ziemnych'])
        self.assertEqual(blocks[-1]['text'], 'Koszt Design & Build.')

    def test_keywords_no_longer_cut_sentences(self):
        text = 'Jak działa MBT? Budowa w standardzie BREEAM wymaga Planowania i Zarządzania.'
        self.assertEqual(article_blocks(text), [{'type': 'p', 'text': text}])

    def test_emoji_are_removed_and_marked_lines_become_a_list(self):
        text = ('🚀 Start prac!\nParametry inwestycji:\n🔹 Hala ~2 100 m² – etap 1 → 2.\n'
                '🔹 Biurowiec 🏗️\n🤝 Zapraszamy do kontaktu.')
        blocks = article_blocks(text + '\n\nKoniec.')
        self.assertEqual([(b['type'], b['text']) for b in blocks[:4]], [
            ('p', 'Start prac!'), ('p', 'Parametry inwestycji:'),
            ('li', 'Hala ~2 100 m² – etap 1 → 2.'), ('li', 'Biurowiec'),
        ])
