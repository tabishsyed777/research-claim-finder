import unittest
import finder

class ComparisonForms(unittest.TestCase):
    def test_negated_operator(self):
        for text,target in [('not above','at most'),('not below','at least'),('not exactly','not equal to'),('not at least','below'),('not at most','above'),('failed to reach','below')]:
            with self.subTest(text=text):self.assertEqual(finder.canonical(text+' 42%').strip(),target+' 42%')
