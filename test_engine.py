import unittest
from engine import Assistant, np

class SmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bot = Assistant()

    def test_alignment(self):
        self.assertEqual(len(self.bot.chunks),1016)
        self.assertTrue(np.allclose(np.linalg.norm(self.bot.vectors,axis=1),1,atol=1e-5))
        for (page,span),offset in zip(self.bot.chunks,self.bot.offsets):
            self.assertEqual(span.split(),self.bot.pages[page][offset:offset+len(span.split())])

    def test_citation(self):
        r=self.bot.ask('How frequently must each branch arrange an industrial visit?')
        self.assertEqual(r['page'],19)
        self.assertIn(r['answer'],' '.join(self.bot.pages[19]))
        self.assertIn('one industrial visit every semester',r['answer'])

    def test_unknown(self):
        self.assertIsNone(self.bot.ask('How much is the hostel security deposit in rupees?')['page'])

if __name__=='__main__':
    unittest.main()
