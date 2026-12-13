from pathlib import Path
import re,json,hashlib
import test_wasd_sensor_link as source
w=Path(__file__).resolve().parent
origin=source.stm_fixture
def extend():
    return source.once(origin(),'step < 4500U','step < 900000U')
source.stm_fixture=extend
source.build(w,0)
raw=(source.ESP/'wifi_link_main.c').read_text()
block=re.search(r'static const char PAGE\[\] =([\s\S]*?);\n\nstatic ',raw)[1]
html=''.join(json.loads(m[0]) for m in re.finditer(r'"(?:[^"\\]|\\.)*"',block))
print(len(html.encode('utf8')),hashlib.sha256(html.encode('utf8')).hexdigest())
(w/'page.html').write_text(html)
