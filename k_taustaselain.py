"""Launch the collector's own Chrome instance hidden on macOS."""
import asyncio
from contextlib import asynccontextmanager
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from crawl4ai import AsyncWebCrawler, BrowserConfig
from playwright.async_api import async_playwright, Error as BrowserError


def launch_command(executable, profile):
    executable = Path(executable)
    app = next((p for p in executable.parents if p.suffix == '.app'), None)
    if app is None:
        raise RuntimeError('Playwrightin Chrome-sovellusta ei löytynyt.')
    # -g keeps focus in the user's app, -j launches hidden, -n isolates this
    # collector from the user's browser. CDP listens only on loopback.
    return ['/usr/bin/open', '-g', '-j', '-n', '-W', '-a', str(app), '--args',
            f'--user-data-dir={profile}', '--remote-debugging-address=127.0.0.1',
            '--remote-debugging-port=0', '--no-first-run', '--no-default-browser-check',
            '--no-startup-window']


@asynccontextmanager
async def collector_browser():
    visible = os.getenv('K_NAKYVA_SELAIN') == '1'
    if sys.platform != 'darwin' or visible:
        async with AsyncWebCrawler(config=BrowserConfig(headless=not visible)) as crawler:
            yield crawler
        return

    async with async_playwright() as playwright:
        with TemporaryDirectory(prefix='juomaan-chrome-', ignore_cleanup_errors=True) as profile:
            browser = None
            process = await asyncio.create_subprocess_exec(
                *launch_command(playwright.chromium.executable_path, profile),
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
            try:
                active_port = Path(profile)/'DevToolsActivePort'
                for _ in range(120):
                    if process.returncode is not None:
                        _, error = await process.communicate()
                        raise RuntimeError('Piilotetun Chromen käynnistys epäonnistui: '
                                           + error.decode(errors='replace'))
                    if active_port.exists():
                        lines = active_port.read_text().splitlines()
                        if lines and lines[0].isdigit():
                            port = int(lines[0])
                            if 0 < port < 65536:
                                break
                    await asyncio.sleep(.5)
                else:
                    raise RuntimeError('Piilotettu Chrome ei valmistunut minuutissa.')
                endpoint = f'http://127.0.0.1:{port}'
                browser = await playwright.chromium.connect_over_cdp(endpoint)
                async with AsyncWebCrawler(config=BrowserConfig(
                        cdp_url=endpoint, headless=False)) as crawler:
                    print('K-selain käynnistetty piilotettuna taustalle.', flush=True)
                    yield crawler
            finally:
                if browser is not None and browser.is_connected():
                    # Close only our temporary browser, including on cancellation.
                    try:
                        session = await browser.new_browser_cdp_session()
                        await session.send('Browser.close')
                    except BrowserError:
                        # Closing Chrome may disconnect CDP before its reply arrives.
                        pass
                # open -W exits only after this Chrome instance has quit.
                # Wait before removing its profile so shutdown writes cannot race cleanup.
                await asyncio.wait_for(process.communicate(), timeout=20)
