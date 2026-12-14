"""Offline Chrome checks for all measured windows, including the old failure."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

base=Path(__file__).resolve().parent
metrics=json.loads((base/'metrics.json').read_text())
with sync_playwright() as runner:
    browser=runner.chromium.launch(channel='chrome',headless=True,chromium_sandbox=True)
    page=browser.new_page(offline=True, viewport={'width':1080,'height':850})
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    page.goto((base/'compare.html').as_uri())
    page.evaluate('document.fonts.ready')
    assert page.input_value('#choice')=='phase30' and '+5 ms' in page.inner_text('#plot')
    page.screenshot(path=base/'cancel.png',full_page=True)
    page.click('#baseline')
    assert '1건' in page.inner_text('#summary') and '+42 ms' in page.inner_text('#summary') and '+71 ms' in page.inner_text('#summary')
    page.click('#phase22')
    assert '+13 ms' in page.inner_text('#plot') and '+1 ms' in page.inner_text('#plot')
    for name,m in metrics.items():
        if name=='arrival': continue
        page.select_option('#choice',name)
        text=page.inner_text('#summary')
        assert '0건' in text and '+0 ms' in text and f"+{m['cancel_to_still_sample_ms']:.0f} ms" in text
        assert len(page.query_selector_all('circle'))>10
    for width in [390,760,1080]:
        page.set_viewport_size({'width':width,'height':850})
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert not errors,errors
    browser.close()
print('PASS: offline Chrome, baseline + six trials, three viewport widths')
