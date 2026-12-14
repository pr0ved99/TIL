from playwright.sync_api import sync_playwright
from pathlib import Path
target=Path(__file__).resolve().parent
with sync_playwright() as pw:
 b=pw.chromium.launch(channel="chrome",headless=True)
 p=b.new_page(offline=True,viewport={'width':1220,'height':720})
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto((target/'map.html').as_uri())
 p.evaluate("document.fonts.ready")
 p.evaluate("document.body.classList.add('snap')")
 p.screenshot(path=target/'room.png',full_page=True)
 p.evaluate("document.body.classList.remove('snap')")
 for sel in ['near','test','after','record','both','clear']:
  p.locator('#'+sel).click()
  assert p.locator('#'+sel).get_attribute('aria-pressed')=='true'
  if sel=='test':assert p.locator('article g').count()==4
  if sel=='after':assert p.locator('section').count()==1
  if sel=='record':assert p.locator('article circle').count()==7
 for vp in [390,800,1000,1600]:
  p.set_viewport_size({'width':vp,'height':900})
  assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
 assert not errors,errors
 print('Viewer OK')
 b.close()
