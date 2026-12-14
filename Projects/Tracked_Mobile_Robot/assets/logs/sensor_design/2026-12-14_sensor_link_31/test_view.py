"""Compare every displayed integer pair with the PC predictor checked against C."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from bridge import mapped

folder=Path(__file__).resolve().parent
with sync_playwright() as driver:
    browser=driver.chromium.launch(channel='chrome',headless=True,chromium_sandbox=True)
    page=browser.new_page(offline=True,viewport={'width':1060,'height':830})
    errors=[]
    page.on('pageerror',lambda err: errors.append(str(err)))
    page.goto((folder/'compare.html').as_uri())
    page.evaluate('document.fonts.ready')
    assert '차단' in page.inner_text('#decision') and '-19' in page.inner_text('#chart')
    page.screenshot(path=folder/'directions.png',full_page=True)
    for start in range(-100,101,10):
        end=min(start+10,101)
        computed=page.evaluate('''([a,b])=>{let out=[];for(let v=a;v<b;v++)
            for(let w=-390;w<=390;w++){const [x,y]=calculate(v,w)[1];out.push((x+200)*401+y+200)}return out}''',[start,end])
        assert computed==[(l+200)*401+r+200 for v in range(start,end) for w in range(-390,391) for l,r in [mapped(v,w)]]
    for width in (390,740,800,1060):
        page.set_viewport_size({'width':width,'height':870})
        for b in page.locator('button').all():
            b.click()
            assert b.get_attribute('aria-pressed')=='true'
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert not errors,errors
    browser.close()
print('PASS: Chrome offline, 156981 signed pairs, six presets, four widths')
