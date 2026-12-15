"""An ephemeral Chrome profile, JSON over two inherited pipes, no debug port."""
import base64
import json
import os
from pathlib import Path
import select
import shutil
import subprocess
import time


class Chrome:
    def __init__(self, directory):
        chrome = next((shutil.which(n) for n in ('google-chrome','chromium','chromium-browser')
                       if shutil.which(n)), None)
        if not chrome:
            raise RuntimeError("Headless Chrome or Chromium required")
        r1, self.write_fd = os.pipe()
        self.read_fd, w2 = os.pipe()
        self.buffer = b''
        self.seq = 0
        self.target = None
        try:
            # Chrome expects the DevTools pipe on file descriptors 3 and 4.
            self.proc = subprocess.Popen([
                'bash','-c', f'exec "$@" 3<&{r1} 4>&{w2}', 'browser',chrome,
                '--headless', '--disable-extensions', '--disable-background-networking',
                '--disable-sync','--disable-component-update','--disable-default-apps',
                '--no-first-run','--no-default-browser-check','--remote-debugging-pipe',
                '--host-resolver-rules=MAP * ~NOTFOUND','--disable-gpu',
                '--user-data-dir='+str(directory/'profile'), 'about:blank'],
                pass_fds=(r1,w2),stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                stderr=(directory/'browser.log').open('wb'))
        finally:
            os.close(r1)
            os.close(w2)

    def __enter__(self):
        try:
            self.version=self.call('Browser.getVersion')['product']
            target=self.call('Target.createTarget',url='about:blank')['targetId']
            self.target=self.call('Target.attachToTarget',targetId=target,flatten=True)['sessionId']
            self.call('Page.enable')
            self.call('Page.bringToFront')
            self.resize(920,690)
            return self
        except Exception:
            self.__exit__()
            raise

    def resize(self,width,height):
        self.call('Emulation.setDeviceMetricsOverride',width=width,height=height,
                  deviceScaleFactor=1,mobile=False)

    def __exit__(self,*args):
        os.close(self.write_fd)
        os.close(self.read_fd)
        try:
            self.proc.wait(timeout=4)
        except subprocess.TimeoutExpired:
            self.proc.terminate()
            self.proc.wait(timeout=4)

    def read(self):
        while b'\0' not in self.buffer:
            if not select.select([self.read_fd],[],[],7)[0]:
                raise TimeoutError('Chrome pipe')
            data=os.read(self.read_fd,65536)
            if not data:
                raise RuntimeError('Chrome exited')
            self.buffer+=data
        raw,self.buffer=self.buffer.split(b'\0',1)
        return json.loads(raw)

    def call(self,method,**params):
        self.seq+=1
        msg=dict(id=self.seq,method=method,params=params)
        if self.target:
            msg['sessionId']=self.target
        data=json.dumps(msg).encode()+b'\0'
        while data:
            data=data[os.write(self.write_fd,data):]
        while True:
            result=self.read()
            if result.get('id')==self.seq:
                if 'error' in result:
                    raise RuntimeError(result['error'])
                return result['result']

    def evaluate(self,expr):
        r=self.call('Runtime.evaluate',expression=expr,returnByValue=True,awaitPromise=True)
        if 'exceptionDetails' in r:
            raise RuntimeError(r['exceptionDetails'].get('exception',r['exceptionDetails']))
        return r['result'].get('value')

    def page(self,html):
        data=base64.b64encode(html.encode()).decode()
        self.call('Page.navigate',url='data:text/html;base64,'+data)
        deadline=time.monotonic()+7
        while self.read().get('method')!='Page.loadEventFired':
            if time.monotonic()>deadline:
                raise TimeoutError('Page load')
        assert self.evaluate("document.hasFocus() && !document.hidden")

    def screenshot(self,path):
        data=self.call('Page.captureScreenshot',format='png')
        Path(path).write_bytes(base64.b64decode(data['data']))

    def key(self,code,down=True,repeat=False):
        self.call('Input.dispatchKeyEvent',type='rawKeyDown' if down else 'keyUp',
                  code=code, key=code[-1].lower(),autoRepeat=repeat)
