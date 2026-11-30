import unittest
from k_taustaselain import launch_command

class BackgroundBrowserTests(unittest.TestCase):
    def test_launch_is_hidden_without_stealing_focus(self):
        cmd=launch_command('/cache/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing', '/tmp/collector')
        self.assertEqual(cmd[:7], ['/usr/bin/open','-g','-j','-n','-a','/cache/Google Chrome for Testing.app','--args'])
        self.assertIn('--no-startup-window', cmd)
        self.assertIn('--user-data-dir=/tmp/collector', cmd)
        self.assertIn('--remote-debugging-address=127.0.0.1', cmd)
        self.assertIn('--remote-debugging-port=0', cmd)
        self.assertFalse(any('headless' in a for a in cmd))

    def test_non_app_executable_is_rejected(self):
        with self.assertRaises(RuntimeError):
            launch_command('/usr/bin/chromium', '/tmp/collector')

if __name__ == '__main__':
    unittest.main()
