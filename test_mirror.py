#!/usr/bin/env python3
"""Checks mirror.py against a Training-Log checkout:  python3 test_mirror.py <checkout>

1. The build applies every test label once: APP_NAME, <title>, the iOS title, the
   manifest name and short name, the TEST banner after <body>, the icons, and the origin
   guard first in <head> (on any github.io host the page stops before the app runs, so it
   never touches the real app's storage at jdabeast5.github.io).
2. Sabotage: a source whose APP_NAME, <body> line or manifest name changed stops the
   build with a LabelError, so nothing half-labelled can publish.
"""
import json, shutil, sys, tempfile, unittest
from pathlib import Path
import mirror

SRC = Path(sys.argv.pop(1)) if len(sys.argv) > 1 else None


class Mirror(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def copy_src(self):
        dst = self.tmp / 'src'
        shutil.copytree(SRC, dst, ignore=shutil.ignore_patterns('.git', 'node_modules', 'android', 'tools', 'planning'))
        return dst

    def test_labels_apply_once(self):
        out = self.tmp / 'site'
        version = mirror.build(SRC, out)
        self.assertTrue(version)
        html = (out / 'index.html').read_text(encoding='utf-8')
        self.assertEqual(html.count("const APP_NAME = 'Platestep Test';"), 1)
        self.assertEqual(html.count('<title>Platestep Test</title>'), 1)
        self.assertEqual(html.count('content="Platestep Test"'), 1)
        self.assertEqual(html.count('id="testSiteBanner"'), 1)
        head = html.index('<head>\n') + len('<head>\n')
        self.assertTrue(html[head:].startswith(mirror.ORIGIN_GUARD), 'the origin guard runs first')
        self.assertEqual(html.count('github\\.io$/i.test(location.hostname)'), 1)
        m = json.loads((out / 'manifest.json').read_text(encoding='utf-8'))
        self.assertEqual((m['name'], m['short_name']), ('Platestep Test', 'Platestep Test'))
        self.assertIn('>TEST</text>', (out / 'icon.svg').read_text(encoding='utf-8'))
        self.assertTrue((out / 'sw.js').exists() and (out / 'content-exercises.js').exists())
        self.assertFalse((out / 'planning').exists(), 'only shipped files')

    def sabotaged(self, path, old, new):
        src = self.copy_src()
        p = src / path
        text = p.read_text(encoding='utf-8')
        self.assertIn(old, text, 'anchor: the sabotage target exists')
        p.write_text(text.replace(old, new, 1), encoding='utf-8')
        with self.assertRaises(mirror.LabelError):
            mirror.build(src, self.tmp / 'site')

    def test_sabotage_app_name(self):
        self.sabotaged('index.html', "const APP_NAME = 'Platestep';", "const APP_NAME = 'Liftnext';")

    def test_sabotage_body_twice(self):
        self.sabotaged('index.html', '\n<body>\n', '\n<body>\n<body>\n')

    def test_sabotage_head_twice(self):
        self.sabotaged('index.html', '\n<head>\n', '\n<head>\n<head>\n')

    def test_sabotage_manifest(self):
        self.sabotaged('manifest.json', '"short_name": "Platestep"', '"short_name": "Plates"')


if __name__ == '__main__':
    if SRC is None:
        sys.exit(__doc__)
    unittest.main(verbosity=2)
