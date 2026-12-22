"""The optional visual library uses a fixed set of local, read-only files."""
from http.client import HTTPConnection
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

import server


class VisualLibrary(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.player = self.root / 'web/osv'
        self.player.mkdir(parents=True)
        self.assets = self.root / 'local-content/os-visualized'
        self.assets.mkdir(parents=True)
        self.manifest = self.assets / 'lessons.json'
        self.lesson = dict(id='paging', title='Paging', chapter='Memory', steps=['Read', 'Write'])
        for name in ('player.html', 'player.css', 'player.js'):
            (self.player / name).write_text(name)
        for name in ('index.html', 'osv-links.js', 'osv.css', 'osv.js'):
            (self.root / 'web' / name).write_text(name)
        httpd = server.make_server(port=0, home=self.root / 'profile')
        self.addCleanup(httpd.server_close)
        self.address = httpd.server_address
        root = patch.object(server, 'ROOT', self.root)
        root.start()
        self.addCleanup(root.stop)
        worker = threading.Thread(target=httpd.serve_forever, kwargs={'poll_interval': 0.01}, daemon=True)
        worker.start()
        self.addCleanup(worker.join, 2)
        self.addCleanup(httpd.shutdown)

    def get(self, path, expected=200):
        conn = HTTPConnection(*self.address, timeout=5)
        try:
            conn.request('GET', path)
            response = conn.getresponse()
            data = response.read()
            self.assertEqual(response.status, expected, path)
            return data, response.headers
        finally:
            conn.close()

    def library(self):
        return json.loads(self.get('/api/osv')[0])

    def install(self):
        for name in ('stage.css', 'stage.js'):
            (self.assets / name).write_text(name)
        self.manifest.write_text(json.dumps([self.lesson]))

    def test_late_install_and_removal(self):
        self.assertEqual(self.library(), {'available': False})
        self.get('/osv/assets/stage.js', 404)
        self.install()
        self.assertEqual(self.library(), {'available': True, 'lessons': [self.lesson]})
        (self.assets / 'stage.css').write_bytes(b'')
        self.assertEqual(self.library(), {'available': False})
        self.get('/osv/assets/stage.css', 404)

    def test_malformed_or_missing_index_does_not_break_dashboard(self):
        self.install()
        self.manifest.unlink()
        self.assertEqual(self.library(), {'available': False})
        for data in (b'{', b'\xff', b'[]', b'[null]', b'[{}]'):
            self.manifest.write_bytes(data)
            self.assertEqual(self.library(), {'available': False})
        for item in (dict(self.lesson, id='../x'), dict(self.lesson, steps=[1]), self.lesson):
            self.manifest.write_text(json.dumps([self.lesson, item]))
            self.assertEqual(self.library(), {'available': False})
        self.get('/')

    def test_optional_sample_labs_use_the_player_sandbox(self):
        self.install()
        for name in ('lab.html', 'lab.js', 'lab.css'):
            (self.player / name).write_text(name)
        for name in ('labs.js', 'labs.css'):
            (self.assets / name).write_text(name)
            self.assertEqual(self.get('/osv/assets/' + name)[0].decode(), name)
        self.assertTrue(self.library()['labs'])
        policy = self.get('/osv/lab.html')[1]['Content-Security-Policy']
        self.assertEqual(policy, self.get('/osv/player.html')[1]['Content-Security-Policy'])
        (self.assets / 'labs.js').unlink()
        self.assertEqual(self.library(), {'available': True, 'lessons': [self.lesson]})
        self.get('/osv/assets/labs.js', 404)

    def test_only_player_runs_under_additional_sandbox(self):
        self.install()
        for path in ('/osv.js', '/osv.css', '/osv-links.js', '/osv/player.js', '/osv/player.css',
                     '/osv/assets/stage.css', '/osv/assets/stage.js'):
            body, headers = self.get(path)
            self.assertEqual(body.decode(), Path(path).name)
            self.assertEqual(headers.get_content_type(), 'text/css' if path.endswith('css') else 'text/javascript')
        _, headers = self.get('/osv/player.html?theme=dark')
        self.assertEqual(headers.get_content_type(), 'text/html')
        policy = headers['Content-Security-Policy']
        for directive in ('sandbox allow-scripts', "frame-ancestors 'self'", "connect-src 'none'"):
            self.assertIn(directive, policy)
        self.assertNotIn('allow-same-origin', policy)
        self.assertNotIn('sandbox', self.get('/')[1]['Content-Security-Policy'])

    def test_no_other_downloads_or_link_targets_served(self):
        self.install()
        (self.assets / 'unlisted.js').write_text('not part of the player')
        for path in ('/osv/assets/unlisted.js', '/osv/assets/lessons.json', '/osv/../app.js',
                     '/local-content/os-visualized/stage.js'):
            self.get(path, 404)
        stage = self.assets / 'stage.js'
        stage.unlink()
        stage.symlink_to(self.assets / 'unlisted.js')
        self.assertEqual(self.library(), {'available': False})
        self.get('/osv/assets/stage.js', 404)
        target = self.assets.rename(self.root / 'other')
        self.assets.symlink_to(target, target_is_directory=True)
        self.get('/osv/assets/stage.css', 404)
