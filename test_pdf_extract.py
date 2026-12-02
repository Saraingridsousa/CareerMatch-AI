import unittest
from pdf_extract import clean_page

class PDFTextTests(unittest.TestCase):
    def test_wrapped_prose_and_sections(self):
        self.assertEqual(clean_page('PERFIL PROFISSIONAL\nGraduação em andamento\ncom experiência em dados.\nEXPERIÊNCIA\n• Python\n• SQL'),
            'PERFIL PROFISSIONAL\nGraduação em andamento com experiência em dados.\nEXPERIÊNCIA\n• Python\n• SQL')

    def test_does_not_merge_negative_or_headings(self):
        self.assertEqual(clean_page('Projeto com Python\nsem experiência com SQL\nFORMAÇÃO\nCiências Exatas'),
            'Projeto com Python\nsem experiência com SQL\nFORMAÇÃO\nCiências Exatas')
