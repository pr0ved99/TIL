"""Check navigation and capture the initial position comparison with Chrome offline."""
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE=Path(__file__).resolve().parent
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chrome',headless=True)
    page=browser.new_page(offline=True,viewport={'width':1220,'height':730})
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((HERE/'compare.html').as_uri())
    page.evaluate("document.fonts.ready")
    assert not errors,errors
    assert page.locator('#range').input_value()=='321'
    assert '18.63 cm' in page.locator('#info').inner_text()
    page.evaluate("document.body.classList.add('snap')")
    page.screenshot(path=HERE/'amcl.png',full_page=True)
    page.evaluate("document.body.classList.remove('snap')")
    for key in ['raw','offset','alpha4','review']:
        page.select_option('#choice',key)
        for name in ['mirror','turn','peak','back','prev','next']:
            page.click('#'+name)
        page.click('#turn')
        for j in [343,344,349,350,351,352,353]:
            page.click('#contact')
            assert int(page.locator('#range').input_value())==j
    for w in [390,790,820,1140,1600]:
        page.set_viewport_size({'width':w,'height':900})
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert not errors, errors
    browser.close()
print("Four conditions, seven overlap points, navigation controls and five window sizes checked.")
