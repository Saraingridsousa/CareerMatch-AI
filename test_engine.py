import unittest
from engine import analyze


class EngineTests(unittest.TestCase):
    def test_weights(self):
        self.assertEqual(analyze('Python','Python\nSQL\nDiferencial: Excel')['score'],40)

    def test_no_skills(self):
        self.assertIsNone(analyze('Python','Vaga sem detalhes')['score'])

    def test_boundaries(self):
        self.assertFalse(analyze('JavaScript','Java')['rows'][0]['found'])

    def test_accents(self):
        self.assertEqual(analyze('Automação','Automacao')['score'],100)

    def test_section_headings(self):
        result = analyze('Python', 'Requisitos:\nPython\nSQL\nDiferenciais:\nExcel\nPower BI')
        self.assertEqual(result['score'], 33)
        self.assertEqual(result['coverage']['optional'], 2)

    def test_negative(self):
        row = analyze('Não tenho experiência com Python', 'Python')['rows'][0]
        self.assertFalse(row['found'])
        self.assertEqual(row['status'], 'negative')
        self.assertTrue(row['caution'])

    def test_learning(self):
        row = analyze('Atualmente estudando SQL', 'SQL')['rows'][0]
        self.assertEqual(row['status'], 'learning')
        self.assertFalse(row['found'])

    def test_contradictory(self):
        row = analyze('Projeto Python.\nSem experiência com Python', 'Python')['rows'][0]
        self.assertEqual(row['status'], 'review')
        self.assertFalse(row['found'])

    def test_contrast(self):
        result = analyze('Sem experiência com SQL, mas desenvolvi projetos Python', 'Python\nSQL')
        self.assertEqual(result['score'], 50)

    def test_required_overrides_optional(self):
        row = analyze('Python', 'Diferenciais: Python\nRequisitos: Python')['rows'][0]
        self.assertEqual(row['weight'], 2)

    def test_new_technology(self):
        self.assertEqual(analyze('Fluxos Power Automate e scripts VBA', 'Power Automate\nVBA')['score'], 100)

    def test_punctuation_in_technology(self):
        self.assertEqual(analyze('Projetos com Node.js e C++', 'Node.js\nC++')['score'], 100)

    def test_inline_sections(self):
        result=analyze('SQL','Requisitos: SQL. Diferenciais: Excel')
        self.assertEqual(result['score'],67)
        self.assertEqual(result['coverage']['optional'],1)

    def test_tool_aliases_and_related_evidence(self):
        rows=analyze('Automatização de rotinas com pytest e SQLite','Automação\nTestes\nSQL')['rows']
        self.assertEqual(len(rows),3)
        self.assertTrue(all(r['found'] for r in rows))
        self.assertFalse(analyze('Criação de dashboards','Power BI')['rows'][0]['found'])

    def test_expanded_catalog(self):
        self.assertEqual(analyze('DAX e Power Apps','DAX\nPower Apps')['score'],100)


if __name__ == '__main__':
    unittest.main()
