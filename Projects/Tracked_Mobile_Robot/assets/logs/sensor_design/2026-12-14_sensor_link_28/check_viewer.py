"""Exercise the local viewer on wide and narrow screens."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,
        args=['--disable-background-networking','--disable-extensions','--disable-default-apps'])
    page=browser.new_page(viewport=dict(width=1100,height=760),offline=True)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((here/'compare.html').as_uri())
    assert '2.36cm' in page.locator('#means').inner_text(),errors
    if '--capture' in sys.argv:
        page.screenshot(path=str(here/'comparison.png'),full_page=True)
    for width in [1100,375]:
        page.set_viewport_size(dict(width=width,height=810))
        for k,result in [('1','1.87cm'),('2','3.07cm'),('3','2.14cm'),('cancel','25ms')]:
            page.click('[data-k="'+k+'"]')
            assert page.locator('button[aria-pressed=true]').count()==1
            assert result in page.locator('#values').inner_text()
            page.locator('#clock').press('Home')
            assert '0.000초' in page.locator('#time').inner_text()
            page.click('#peak')
            assert float(page.locator('#clock').input_value())>0
            page.locator('#show').check()
            page.locator('#clock').press('End')
            page.locator('#show').uncheck()
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        print('Offline comparison checked at',width)
    assert not errors,errors
    browser.close()
