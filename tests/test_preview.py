"""Check that preview mode cannot pick up an existing learner or live provider."""
import json
import os
from pathlib import Path
import signal
import subprocess
from tempfile import TemporaryDirectory
import unittest
from urllib.request import build_opener, ProxyHandler


class PreviewTest(unittest.TestCase):
    def test_empty_temporary_profile_and_no_live_provider(self):
        with TemporaryDirectory(prefix='mastery-preview-test-') as temp:
            root=Path(temp)
            profile=root/'untouched'
            env=dict(os.environ,MASTERY_HOME=str(profile),MASTERY_INTERVIEW_PROVIDER='openai',
                     OPENAI_API_KEY='synthetic',MASTERY_INTERVIEW_MODEL='synthetic',TMPDIR=temp)
            app=Path(__file__).resolve().parents[1]/'mastery'
            client=build_opener(ProxyHandler({}))
            with subprocess.Popen([str(app),'preview','--port','0'],env=env,text=True,
                                  stdout=subprocess.PIPE) as p:
                try:
                    self.assertIn('Preview only',p.stdout.readline())
                    url=p.stdout.readline().split()[-1]
                    self.assertTrue(url.startswith('http://127.0.0.1:'))
                    with client.open(url,timeout=5) as response:
                        self.assertIn('Temporary preview',response.read().decode())
                    with client.open(url+'api/interviews',timeout=5) as response:
                        self.assertFalse(json.load(response)['config']['live'])
                    with client.open(url+'api/state',timeout=5) as response:
                        state=json.load(response)
                    self.assertEqual(state['attempts'],0)
                    home=Path(state['home'])
                    self.assertTrue(home.is_relative_to(root))
                    self.assertNotEqual(profile,home)
                finally:
                    p.send_signal(signal.SIGINT)
                    p.wait(timeout=8)
            self.assertFalse(profile.exists())
            self.assertFalse(home.exists())

