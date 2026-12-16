"""Package only the six candidate sources that passed the host checks."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

from candidate70 import ROOT, OUT, HERE, render, diff, encoded


def manifest(items):
    return ''.join(f'{sha256(buf).hexdigest()}  {path}\n' for path,buf in items.items()).encode()


def package(out):
    with TemporaryDirectory(prefix='tmr70-zip-') as folder:
        root = Path(folder)
        files = render(root/'modules')
        before = {p:(ROOT/p).read_bytes() for p in files if (ROOT/p).exists()}
        after = {p:encoded(p,text) for p,text in files.items()}
        assert len(before)==4 and len(after)==6
        assert manifest(before)==(out/'inputs.sha256').read_bytes()
        assert diff(files)==(out/'review.diff').read_bytes()
        guide=(HERE/'APPLY_ko.md').read_bytes()
        meta = {'inputs.sha256':manifest(before),'outputs.sha256':manifest(after),
                'APPLY_ko.md':guide,'review.diff':diff(files)}
        contents = {'replacement/'+str(p):buf for p,buf in after.items()}
        contents.update(meta)
        name='TMR_70_replacements.zip'
        with ZipFile(root/name,'w') as z:
            for path,buf in contents.items():
                info=ZipInfo(path,(2026,12,17,0,0,0))
                info.external_attr=0o100644<<16
                z.writestr(info,buf,compress_type=ZIP_DEFLATED)
        with ZipFile(root/name) as z:
            assert z.testzip() is None and z.namelist()==list(contents)
            assert all(z.read(k)==v for k,v in contents.items())
            z.extractall(root/'unpacked')
        for p,buf in after.items():
            assert (root/'unpacked'/'replacement'/p).read_bytes()==buf
        for key in ('outputs.sha256','APPLY_ko.md'):
            (out/key).write_bytes(meta[key])
        (out/name).write_bytes((root/name).read_bytes())
        print('6 candidate sources and 4 review files verified',name,sha256((out/name).read_bytes()).hexdigest())


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    parser=ArgumentParser()
    parser.add_argument('--out',type=Path,default=OUT)
    package(parser.parse_args().out)
