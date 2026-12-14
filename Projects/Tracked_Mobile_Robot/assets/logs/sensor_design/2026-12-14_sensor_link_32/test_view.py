from pathlib import Path
from playwright.sync_api import sync_playwright
import json

root=Path(__file__).resolve().parent
r=json.loads((root/'metrics.json').read_text())
with sync_playwright() as driver:
    browser=driver.chromium.launch(channel='chrome',headless=True,chromium_sandbox=True)
    page=browser.new_page(offline=True,viewport={'width':1060,'height':800})
    errors=[]
    page.on('pageerror',lambda err:errors.append(str(err)))
    page.goto((root/'compare.html').as_uri())
    page.evaluate('document.fonts.ready')
    assert '80.9' in page.inner_text('#linear')
    page.screenshot(path=root/'speed.png',full_page=True)
    for width in (1060,760,390,340):
        page.set_viewport_size({'width':width,'height':890})
        buttons=page.locator('nav button').all()
        assert len(buttons)==7
        for b in buttons:
            b.click()
            k=b.get_attribute('data-mode')
            assert b.get_attribute('aria-pressed')=='true'
            if k in ('WA','WD'):
                assert page.locator('#curve svg').is_visible()
                if k=='WD' and width==1060:
                    page.screenshot(path=root/'curve.png',full_page=True)
            if k=='slide':
                for i,p in enumerate(r['incident']['parts']):
                    page.locator('#step').fill(str(i))
                    assert f"{p['lidar_v']:.1f}" in page.inner_text('#instant')
                if width==1060:
                    page.screenshot(path=root/'slide.png',full_page=True)
            else:
                assert page.locator('#seek').is_hidden()
                assert f"{r['modes'][k]['lidar_v'][1]:.1f}".replace('-','−') in page.inner_text('#linear')
            assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth')
    assert not errors,errors
    browser.close()
    print('Offline Chrome. Seven views and seven intervals at four widths passed.')
