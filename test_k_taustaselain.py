import asyncio
import os
import sys
import unittest
from k_taustaselain import launch_command

class BackgroundBrowserTests(unittest.TestCase):
    def test_launch_is_hidden_without_stealing_focus(self):
        cmd=launch_command('/cache/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing', '/tmp/collector')
        self.assertEqual(cmd[:8], ['/usr/bin/open','-g','-j','-n','-W','-a','/cache/Google Chrome for Testing.app','--args'])
        self.assertIn('--no-startup-window', cmd)
        self.assertIn('--user-data-dir=/tmp/collector', cmd)
        self.assertIn('--remote-debugging-address=127.0.0.1', cmd)
        self.assertIn('--remote-debugging-port=0', cmd)
        self.assertFalse(any('headless' in a for a in cmd))

    def test_non_app_executable_is_rejected(self):
        with self.assertRaises(RuntimeError):
            launch_command('/usr/bin/chromium', '/tmp/collector')

@unittest.skipUnless(sys.platform == 'darwin' and os.getenv('JUOMAAN_TEST_TAUSTASELAIN') == '1',
                     'Real Mac browser smoke test is enabled on the self-hosted runner')
class BrowserSmokeTest(unittest.IsolatedAsyncioTestCase):
    async def test_real_hidden_browser_opens_blank_page(self):
        from k_taustaselain import collector_browser
        async def smoke():
            async with collector_browser() as crawler:
                browser = crawler.crawler_strategy.browser_manager.browser
                page = await browser.new_page()
                await page.goto('about:blank')
                self.assertEqual(await page.title(), '')
                await page.close()
        await asyncio.wait_for(smoke(), timeout=90)

if __name__ == '__main__':
    unittest.main()
