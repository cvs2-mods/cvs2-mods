"""The frame data JSON: viewer_data.py keeps the decomp's export under its schema version; the site links it."""
import json, pathlib, sys, tempfile, textwrap, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_site, viewer_data  # noqa: E402

FAKE_EXPORT = textwrap.dedent('''\
    import json, sys
    a = sys.argv[1:]
    out = a[a.index('--json') + 1]
    meta = {'schema': {'name': 'cvs2-framedata', 'version': '1.2.3'}, 'build': {'git': 'abc'}}
    if '--harness' in a:
        meta['harness'] = {'file': a[a.index('--harness') + 1]}
    json.dump({'meta': meta, 'characters': []}, open(out, 'w'))
''')


class ExportFramedata(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.decomp = pathlib.Path(self.tmp.name) / 'decomp'
        (self.decomp / 'tools').mkdir(parents=True)
        (self.decomp / 'tools/framedata.py').write_text(FAKE_EXPORT)
        self.out = pathlib.Path(self.tmp.name) / 'out'

    def tearDown(self):
        self.tmp.cleanup()

    def test_named_by_schema_version_with_harness(self):
        (self.decomp / 'try').mkdir()
        (self.decomp / viewer_data.HARNESS).write_text('{}')
        path, doc = viewer_data.export_framedata(self.decomp, pathlib.Path(viewer_data.HARNESS), self.out)
        self.assertEqual(path.name, 'cvs2-framedata-1.2.3.json')
        self.assertEqual(json.loads(path.read_text())['meta']['harness']['file'], viewer_data.HARNESS)
        self.assertEqual([p.name for p in self.out.iterdir()], [path.name])

    def test_missing_harness_stops(self):
        with self.assertRaises(SystemExit):
            viewer_data.export_framedata(self.decomp, pathlib.Path(viewer_data.HARNESS), self.out)

    def test_no_harness(self):
        _, doc = viewer_data.export_framedata(self.decomp, None, self.out)
        self.assertNotIn('harness', doc['meta'])


class SiteLink(unittest.TestCase):
    def test_link(self):
        f = {'asset': 'cvs2-framedata-1.0.0.json', 'size': 6726734, 'sha256': '0' * 64,
             'url': 'https://example.invalid/cvs2-framedata-1.0.0.json', 'schema': '1.0.0'}
        line = build_site.framedata(f, 'o/r')
        self.assertIn('href="https://example.invalid/cvs2-framedata-1.0.0.json"', line)
        self.assertIn('schema v1.0.0', line)
        self.assertIn('https://github.com/o/r/blob/main/FRAMEDATA.md', line)

    def test_no_entry(self):
        self.assertEqual(build_site.framedata(None, 'o/r'), '')


if __name__ == '__main__':
    unittest.main()
