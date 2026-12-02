"""Validate the two supported catalogues without depending on retired retailers."""
import json
from pathlib import Path
import unittest
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent

class CatalogueTests(unittest.TestCase):
    def test_only_active_retailers_are_published(self):
        metadata=json.loads((ROOT/'valikoima_tiedot.json').read_text())
        self.assertFalse(any(key.startswith('k_') for key in metadata))
        for source, prefix, domain in [('alko','alko','alko.fi'),('sryhma','s_ryhma','s-kaupat.fi')]:
            products=json.loads((ROOT/f'{prefix}_tuotteet.json').read_text())
            self.assertGreater(len(products),1000)
            self.assertEqual(len(products),len({p['id'] for p in products}))
            for product in products:
                self.assertIn(urlsplit(product['linkki']).hostname, [domain,'www.'+domain])
                self.assertGreater(product['hinta_eur'],0)
                self.assertGreater(product['tilavuus_litraa'],0)
                self.assertEqual(product['lahde'],source)

    def test_frontend_has_no_retired_source_or_fetch(self):
        for name in ['index.html','omat-aanet/index.html']:
            source=(ROOT/name).read_text()
            self.assertNotIn('kryhma',source)
            self.assertNotIn('k_ryhma',source)
            self.assertNotIn('K-ryhm',source)
        self.assertIn("['alko', 'sryhma']",(ROOT/'index.html').read_text())

    def test_all_public_html_excludes_removed_chain(self):
        import re
        for path in ROOT.rglob('*.html'):
            self.assertIsNone(re.search(r'k.?ruoka|k.?ryhm|k.market|k.supermarket|k.citymarket|kesko',path.read_text(),re.I),str(path))

    def test_comparisons_are_generated_from_active_catalogues(self):
        from paivita_viinavertailu import markettihinnat
        alko=json.loads((ROOT/'alko_tuotteet.json').read_text())
        stores=json.loads((ROOT/'s_ryhma_tuotteet.json').read_text())
        metadata=json.loads((ROOT/'valikoima_tiedot.json').read_text())
        groups=markettihinnat(alko,stores,metadata)
        self.assertTrue(groups['oluen-hinnat'])
        self.assertTrue(groups['s-ryhman-halvin-alkoholi'])
        self.assertNotIn('k-ryhman-halvin-alkoholi',groups)
        self.assertTrue(all(p['lahde'] in {'alko','sryhma'} for rows in groups.values() for p in rows))

if __name__=='__main__':
    unittest.main()
