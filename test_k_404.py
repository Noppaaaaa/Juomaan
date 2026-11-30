"""Regression coverage for a removed K-store and a global search failure."""
import asyncio
import importlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import AsyncMock, patch

k = importlib.import_module('aineiston_keräys_K')

class MissingStoreTests(unittest.IsolatedAsyncioTestCase):
    async def test_removed_store_requires_another_category_and_healthy_control(self):
        request = AsyncMock(side_effect=[{'status': 404}, {'status': 200, 'data':
            {'storeId': 'working', 'result': [], 'totalHits': 0}}])
        self.assertTrue(await k.confirm_missing_store(request, 'K886', 'oluet', 0, 'working'))
        self.assertEqual(request.await_args_list[0].args, ('K886', 'siiderit', 0))
        self.assertEqual(request.await_args_list[1].args, ('working', 'oluet', 0))

    async def test_global_404_does_not_remove_store(self):
        request = AsyncMock(return_value={'status': 404})
        self.assertFalse(await k.confirm_missing_store(request, 'K886', 'oluet', 0, 'working'))

    async def test_one_category_404_does_not_remove_store(self):
        request = AsyncMock(return_value={'status': 200, 'data':
            {'storeId': 'working', 'result': [], 'totalHits': 0}})
        self.assertFalse(await k.confirm_missing_store(request, 'K886', 'oluet', 0, 'working'))

    async def test_pagination_and_missing_control_cannot_remove_store(self):
        request = AsyncMock()
        self.assertFalse(await k.confirm_missing_store(request, 'K886', 'oluet', 100, 'working'))
        self.assertFalse(await k.confirm_missing_store(request, 'K886', 'oluet', 0, None))
        request.assert_not_awaited()

    async def test_invalid_control_cannot_confirm_removal(self):
        for data in [None, {}, {'storeId': 'wrong', 'result': [], 'totalHits': 0}]:
            request = AsyncMock(side_effect=[{'status': 404}, {'status': 200, 'data': data}])
            self.assertFalse(await k.confirm_missing_store(request, 'K886', 'oluet', 0, 'working'))

class ReportTests(unittest.TestCase):
    def test_missing_store_is_explicit_and_contributes_no_products(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root/'cache'; folder.mkdir()
            products = [dict(id=str(i), nimi=str(i), tyyppi='Oluet', alkoholi_prosentti=5,
                tilavuus_litraa=.33, hinta_eur=2, pantti_eur=.15) for i in range(100)]
            (folder/'working.json').write_text(json.dumps(dict(id='working', products=products,
                totals={g: 100 for g in k.GROUPS})))
            (folder/'K886.json').write_text(json.dumps(dict(id='K886', products=[],
                totals={g: 0 for g in k.GROUPS}, unavailable=True, status=404)))
            with patch.object(k, 'ROOT', root), patch('kokoa_valikoimat.paivita_k_tiedot'):
                self.assertEqual(k.kirjoita_valikoima([{'id':'working'}, {'id':'K886'}], folder), (100, 2))
            report = json.loads((root/'k_ryhma_keruu.json').read_text())
            self.assertEqual(report['ei_valikoimaa_myymalat'], ['K886'])
            output = json.loads((root/'k_ryhma_tuotteet.json').read_text())
            self.assertTrue(all(p['myymalat'] == [['working', 2, .15]] for p in output))

    def test_many_missing_stores_stop_publication(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            for sid in ['a', 'b']:
                (folder/(sid+'.json')).write_text(json.dumps(dict(id=sid, products=[],
                    totals={g:0 for g in k.GROUPS}, unavailable=True, status=404)))
            with self.assertRaisesRegex(RuntimeError, 'Liian moni'):
                k.kirjoita_valikoima([{'id':'a'}, {'id':'b'}], folder)

if __name__ == '__main__':
    unittest.main()
