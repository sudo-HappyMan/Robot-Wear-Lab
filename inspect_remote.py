"""Read the archive index and selected text documentation via HTTP ranges."""
import io, json, zipfile, requests
from pathlib import Path
from download_data import URL, SIZE, ROOT

# I read just enough of the remote ZIP for Python to inspect its directory.
# This is the table of contents. Fetching the whole book can wait.
class RemoteFile(io.RawIOBase):
    def __init__(self): self.pos = 0; self.session = requests.Session()
    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.pos
    def seek(self, offset, whence=0):
        self.pos = offset if whence == 0 else self.pos + offset if whence == 1 else SIZE + offset
        return self.pos
    def read(self, size=-1):
        size = min(size if size >= 0 else SIZE-self.pos, SIZE-self.pos)
        if size <= 0: return b''
        r = self.session.get(URL, headers={'Range':f'bytes={self.pos}-{self.pos+size-1}'}, timeout=60)
        r.raise_for_status()
        if r.status_code != 206: raise ValueError('Server did not provide a range')
        self.pos += len(r.content); return r.content

if __name__ == '__main__':
    root = ROOT / 'metadata'; root.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(RemoteFile()) as z:
        entries = [dict(name=i.filename, size=i.file_size, compressed=i.compress_size, offset=i.header_offset) for i in z.infolist()]
        (root/'archive_index.json').write_text(json.dumps(entries,indent=2), encoding='utf-8')
        print('Entries:',len(entries),'Uncompressed GB:',sum(i['size'] for i in entries)/1e9)
        for info in z.infolist():
            if info.filename.lower().endswith(('.md','.py','.txt')) and info.file_size < 150000:
                data=z.read(info)
                (root/Path(info.filename).name).write_bytes(data)
                print(info.filename, info.file_size)
