"""Smoke test standalone replay, including mobile width and negative control."""
from pathlib import Path
from playwright.sync_api import sync_playwright
here=Path(__file__).resolve().parent
with sync_playwright() as pw:
    b=pw.chromium.launch(channel="chrome",chromium_sandbox=True,headless=True)
    page=b.new_page(offline=True, viewport={'width':1160,'height':850})
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((here/'compare.html').as_uri())
    page.evaluate('document.fonts.ready')
    assert not errors,errors
    assert '18.63 cm' in page.inner_text('#summary') and '1.94 cm' in page.inner_text('#summary')
    def tips_visible():
        assert page.evaluate("""() => {
            for (let j=0;j<n;j++) {
                go(j);
                for (const c of document.querySelectorAll('#zoom circle')) {
                    const x=+c.getAttribute('cx'), y=+c.getAttribute('cy');
                    if (!(x>=6 && x<=494 && y>=6 && y<=159)) return false;
                }
            }
            return true;
        }""")
    page.screenshot(path=here/'slip.png',full_page=True)
    for k in ['half','full','sustained']:
        page.select_option('#choice',k)
        tips_visible()
        for button in ('from','prev','next','peak','last'):
            page.click('#'+button)
        assert '겹쳤다' in page.inner_text('#detail')
    page.click('#nav')
    page.screenshot(path=here/'navigation.png',full_page=True)
    for k in ['room_arrive1','room_arrive2','room_arrive3','room_cancel']:
        page.select_option('#choice',k)
        tips_visible()
        page.click('#from')
        assert page.input_value('#bar')=='0'
        page.click('#peak')
        page.click('#last')
        assert page.input_value('#bar')==page.get_attribute('#bar','max')
    assert '71 ms' in page.inner_text('#detail')
    for w in (390,720,800,1160,1550):
        page.set_viewport_size({'width':w,'height':890})
        for button in ['slip','nav']:
            page.click('#'+button)
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert not errors,errors
    b.close()
print('OK. Three corrections, four Gazebo runs, controls, initial data, five viewport widths.')
