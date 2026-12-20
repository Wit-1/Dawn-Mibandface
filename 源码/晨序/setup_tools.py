"""Download the pinned EasyFace compiler from its upstream release."""
import hashlib
import io
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

def main():
    target=Path(__file__).resolve().parent/'ef'
    compiler=target/'Compiler.exe'
    if compiler.is_file() and (target/'DeviceInfo.db').is_file() and hashlib.sha256(compiler.read_bytes()).hexdigest()=='b40d179719cfe182488754c7dc96de198ffe7d0fe96da7f59567091b78e4b02d':
        print('EasyFace 4.51 is ready')
        return
    url='https://github.com/m0tral/EasyFace/releases/download/v4.51/EasyFace_Gen2_CompilerV451.zip'
    print('Downloading EasyFace 4.51 from its upstream release...')
    with urlopen(url,timeout=120) as response:
        archive=response.read()
    if hashlib.sha256(archive).hexdigest()!='70d4ee7a6f3595ac6c9a436b55798e5aa229c50542c89d49689a87a74a534d1e':
        raise ValueError('EasyFace archive checksum mismatch')
    with ZipFile(io.BytesIO(archive)) as z:
        target.mkdir(exist_ok=True)
        for name in ('Compiler.exe','DeviceInfo.db'):
            (target/name).write_bytes(z.read(name))
    print('EasyFace 4.51 is ready')

if __name__=='__main__':
    main()
