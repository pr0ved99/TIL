"""Check a generated report without networking. Chrome + Playwright are optional."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import sys

here=Path(__file__).resolve().parent
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,
        args=['--disable-background-networking','--disable-extensions','--disable-default-apps'])
    page=browser.new_page(viewport=dict(width=1080,height=790),offline=True)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((here/'replay.html').as_uri())
    assert page.locator('#err').inner_text()=='6.51 cm',errors
    if '--capture' in sys.argv:
        page.screenshot(path=str(here/'replay.png'),full_page=True)
    for width in [1080,375]:
        page.set_viewport_size(dict(width=width,height=810))
        for item in page.locator('#choose option').all():
            k=item.get_attribute('value')
            page.select_option('#choose',k)
            page.locator('#cursor').press('Home')
            assert page.locator('#t').inner_text()=='0.000 s'
            page.click('#zero')
            assert float(page.locator('#t').inner_text().split()[0])>0
            if k=='smooth_cancel':
                assert page.locator('#err').inner_text()=='31 ms' and page.locator('#est').inner_text()=='68 ms'
            page.locator('#cursor').press('End')
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        for button in page.locator('[data-id]').all():
            button.click()
            assert page.locator('#choose').input_value()==button.get_attribute('data-id')
        print('Viewer passed for eight trials at width',width)
    assert not errors,errors
    browser.close()
