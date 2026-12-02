"""Remove retired retailer files as part of the next published refresh."""
from pathlib import Path
import subprocess
import re
import json
import sys

ROOT = Path(__file__).resolve().parent
POISTETTAVAT = (
    'aineiston_keräys_K.py', 'k_taustaselain.py', 'test_k_404.py',
    'test_k_taustaselain.py', 'k_ryhma_tuotteet.json', 'k_ryhma_myymalat.json',
    'k_ryhma_keruu.json', 'k_ryhma_vertailu.json', 'k_hakuvirheet.json',
    'k-ryhman-halvin-alkoholi/hinnat.json', 'logos/k-ryhma.svg',
)

TEKSTIT = (
    ('Alkon, S- ja K-ryhmän', 'Alkon ja S-ryhmän'),
    ('Alkon, S-ryhmän ja K-ryhmän', 'Alkon ja S-ryhmän'),
    ('Alkolta, S-ryhmältä ja K-ryhmältä', 'Alkolta ja S-ryhmältä'),
    ('Alkoon sekä S- ja K-ryhmän kauppoihin', 'Alkoon ja S-ryhmän kauppoihin'),
    ('Alko, S- ja K-ryhmä', 'Alko ja S-ryhmä'),
    ('S- ja K-ryhmän', 'S-ryhmän'),
)


def hallitut(root):
    return list(POISTETTAVAT) + [str(p.relative_to(root)) for p in root.rglob('*.html')] + ['sitemap.xml', 'valikoima_tiedot.json']


def tracked(root, name):
    return subprocess.run(['git', 'ls-files', '--error-unmatch', '--', name], cwd=root,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0


def poista(root=ROOT, stage=False, restore=False):
    names = hallitut(root)
    if restore:
        for name in names:
            if tracked(root, name):
                subprocess.run(['git','restore','--staged','--worktree','--',name],cwd=root,check=True)
        return
    for name in POISTETTAVAT:
        (root/name).unlink(missing_ok=True)
    for path in root.rglob('*.html'):
        text=path.read_text()
        for before, after in TEKSTIT:
            text=text.replace(before,after)
        text=re.sub(r'<a\b[^>]*href=["\'][^"\']*k-ryhman-halvin-alkoholi[^"\']*["\'][^>]*>.*?</a>', '', text, flags=re.S)
        text=re.sub(r'\s*<option value="kryhma">.*?</option>', '', text)
        text=re.sub(r'<noscript><p>Hintahaku käyttää JavaScriptiä\..*?</p></noscript>', '<noscript><p>Hintahaku käyttää JavaScriptiä. Voit avata valikoimat suoraan <a href="https://www.alko.fi/fi/tuotteet">Alkossa</a> ja <a href="https://www.s-kaupat.fi/">S-kaupoissa</a>.</p></noscript>', text)
        if path == root/'omat-aanet/index.html':
            text=text.replace(",kryhma:'k-ryhma'",'').replace(",kryhma:'K-ryhmä'",'').replace(",'../k_ryhma_tuotteet.json'",'')
        path.write_text(text)
    (root/'k-ryhman-halvin-alkoholi/index.html').write_text('<!doctype html><html lang="fi"><head><meta charset="utf-8"><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0;url=/"><title>Siirrytään hintavertailuun</title></head><body><a href="/">Avaa hintavertailu</a></body></html>\n')
    metadata=root/'valikoima_tiedot.json'
    data=json.loads(metadata.read_text())
    data={key:value for key,value in data.items() if not key.startswith('k_')}
    data['kaupungit']=sorted({s['city'] for key in ['s_myymalat','alko_myymalat'] for s in data[key] if s.get('city')})
    metadata.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n')
    sitemap=root/'sitemap.xml'
    sitemap.write_text(re.sub(r'\s*<url>\s*<loc>https://juomaan.fi/k-ryhman-halvin-alkoholi/</loc>.*?</url>','',sitemap.read_text(),flags=re.S))
    if stage:
        for name in names:
            if tracked(root,name):
                subprocess.run(['git','add','-u','--',name],cwd=root,check=True)


if __name__ == '__main__':
    poista(stage='--stage' in sys.argv, restore='--restore' in sys.argv)
