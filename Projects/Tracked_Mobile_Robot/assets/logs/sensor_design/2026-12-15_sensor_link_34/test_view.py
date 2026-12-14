"""Rendered verification in an offline headless context. No live control window."""
from pathlib import Path
import json
from playwright.sync_api import sync_playwright

folder=Path(__file__).resolve().parent
cases=json.loads((folder/'results.json').read_text())
def signed(n):
    return f'{n:+d}'.replace('-','−')

with sync_playwright() as engine:
    browser=engine.chromium.launch(channel='chrome',headless=True,chromium_sandbox=True)
    page=browser.new_page(offline=True,viewport={'width':1040,'height':794})
    errors=[]
    page.on('pageerror',lambda err:errors.append(str(err)))
    page.on('websocket',lambda ws:errors.append('socket'))
    page.on('request',lambda r:errors.append(r.url) if not r.url.startswith('file:') else None)
    page.goto((folder/'preview.html').as_uri())
    page.evaluate('document.fonts.ready')
    page.screenshot(path=folder/'preview.png',full_page=True)
    for w in [1040,720,390,340]:
        page.set_viewport_size({'width':w,'height':860})
        for c in cases:
            for k in ('mode','sign','level'):
                page.locator(f"#{k} button[value='{c[k]}']").evaluate('e=>e.click()')
            assert page.inner_text('#req')==signed(c['request'])
            for side,pwm in zip(('left','right'),c['pwm']):
                assert page.inner_text('#'+side)==signed(pwm)+'‰'
            assert '저속 구간' in page.inner_text('#sample')
            assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth')
            bar=page.locator('#cursor')
            bar.fill('0')
            assert '정지 확인' in page.inner_text('#sample')
            if c['mode']=='reduce':
                bar.fill('600')
                assert '회전 확인' in page.inner_text('#sample')
            bar.fill(bar.get_attribute('max'))
            assert '0 명령' in page.inner_text('#sample')
    assert not errors,errors
    browser.close()
    print('24 cases at 4 widths, start/high/low/zero labels and signed PWM matched. No external requests.')
