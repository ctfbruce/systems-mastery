"""The container launcher and the listening address it relies on."""
from http.client import HTTPConnection
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import unittest
from unittest.mock import patch

import server

ROOT = Path(__file__).resolve().parent.parent


class Container(unittest.TestCase):
    def serve(self, bind=None):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        env = {k: v for k, v in os.environ.items() if k != 'MASTERY_BIND'}
        if bind:
            env['MASTERY_BIND'] = bind
        with patch.dict(os.environ, env, clear=True):
            httpd = server.make_server(port=0, home=Path(temp.name) / 'profile')
        self.addCleanup(httpd.server_close)
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(httpd.shutdown)
        return httpd

    def status(self, httpd, host):
        client = HTTPConnection('127.0.0.1', httpd.server_port, timeout=5)
        self.addCleanup(client.close)
        client.request('GET', '/', headers={'Host': host})
        response = client.getresponse()
        response.read()
        return response.status

    def test_listens_on_loopback_unless_a_container_asks(self):
        self.assertEqual(self.serve().server_address[0], '127.0.0.1')
        self.assertEqual(self.serve('0.0.0.0').server_address[0], '0.0.0.0')

    def test_published_port_still_refuses_other_host_names(self):
        httpd = self.serve('0.0.0.0')
        port = httpd.server_port
        self.assertEqual(self.status(httpd, f'127.0.0.1:{port}'), 200)
        self.assertEqual(self.status(httpd, f'localhost:{port}'), 200)
        self.assertEqual(self.status(httpd, f'192.168.1.20:{port}'), 403)
        self.assertEqual(self.status(httpd, 'mastery.example'), 403)

    def test_launcher_is_portable_shell_and_names_its_commands(self):
        script = ROOT / 'container'
        self.assertTrue(os.access(script, os.X_OK))
        subprocess.run(['sh', '-n', str(script)], check=True)
        usage = subprocess.run([str(script)], capture_output=True, text=True, check=True).stdout
        for command in ('setup', 'start', 'stop'):
            self.assertIn('./container ' + command, usage)
        self.assertEqual(subprocess.run([str(script), 'unknown'], capture_output=True).returncode, 2)

    def test_image_installs_every_tool_the_graders_call(self):
        recipe = (ROOT / 'Dockerfile').read_text()
        for package in ('python3', 'gcc', 'libc6-dev', 'bubblewrap', 'util-linux', 'iverilog',
                        'verilator', 'g++', 'make', 'perl', 'binutils-riscv64-unknown-elf', 'poppler-utils'):
            self.assertIn(' ' + package + ' ', recipe.replace('\n', ' '))
        self.assertTrue(os.access(ROOT / 'tools/check-sandbox', os.X_OK))


if __name__ == '__main__':
    unittest.main()
