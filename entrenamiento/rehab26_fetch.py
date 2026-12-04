"""Descarga parcial verificable de ZIP públicos de REHAB26, sin extraer rutas arbitrarias."""
import argparse
import hashlib
import io
import json
import struct
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'data/datasets/rehab26'


class HTTPRangeFile(io.RawIOBase):
    def __init__(self, url, size):
        self.url, self.size, self.position = url, size, 0

    def seekable(self):
        return True

    def tell(self):
        return self.position

    def seek(self, offset, whence=0):
        target = offset if whence == 0 else self.position + offset if whence == 1 else self.size + offset
        if not 0 <= target <= self.size:
            raise ValueError('Rango remoto fuera del archivo')
        self.position = target
        return target

    def read(self, size=-1):
        size = min(self.size-self.position, size if size >= 0 else self.size-self.position)
        if not size:
            return b''
        start, stop = self.position, self.position+size-1
        request = urllib.request.Request(self.url, headers={'Range': f'bytes={start}-{stop}', 'Accept-Encoding': 'identity'})
        with urllib.request.urlopen(request, timeout=90) as response:
            expected = f'bytes {start}-{stop}/{self.size}'
            if response.status != 206 or response.headers.get('Content-Range') != expected:
                raise ValueError('El servidor no ha respetado el rango solicitado; se evita descargar el ZIP completo')
            content = response.read(size+1)
        if len(content) != size:
            raise ValueError('Rango remoto incompleto')
        self.position += size
        return content


def archive_metadata(key):
    record = json.loads((DATA / 'record.json').read_text(encoding='utf-8'))
    return next(item for item in record['files'] if item['key'] == key)


def inventory(key):
    metadata = archive_metadata(key)
    with zipfile.ZipFile(HTTPRangeFile(metadata['links']['self'], metadata['size'])) as archive:
        rows = [dict(name=item.filename, bytes=item.file_size, compressed_bytes=item.compress_size,
                     crc32=f'{item.CRC:08x}', offset=item.header_offset, compression=item.compress_type)
                for item in archive.infolist() if not item.is_dir()]
    (DATA / (key + '.inventory.json')).write_text(json.dumps(rows, indent=2), encoding='utf-8')
    return rows


def download_member(key, item):
    metadata = archive_metadata(key)
    remote = HTTPRangeFile(metadata['links']['self'], metadata['size'])
    remote.seek(item['offset'])
    header = remote.read(30)
    if header[:4] != b'PK\x03\x04':
        raise ValueError('Cabecera ZIP local incompatible')
    name_length, extra_length = struct.unpack_from('<HH', header, 26)
    remote.seek(item['offset'] + 30 + name_length + extra_length)
    # Descargar solamente el flujo comprimido; ZipFile comprueba CRC al leerlo.
    compressed = remote.read(item['compressed_bytes'])
    import zlib
    if item['compression'] == zipfile.ZIP_STORED:
        content = compressed
    elif item['compression'] == zipfile.ZIP_DEFLATED:
        content = zlib.decompress(compressed, -15)
    else:
        raise ValueError('Compresión ZIP no compatible con esta descarga selectiva')
    if len(content) != item['bytes'] or f'{zlib.crc32(content) & 0xffffffff:08x}' != item['crc32']:
        raise ValueError('Tamaño o CRC incorrecto')
    destination = (DATA / item['name']).resolve()
    if not destination.is_relative_to(DATA.resolve()):
        raise ValueError('Ruta de destino fuera del conjunto')
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        if destination.read_bytes() != content:
            raise ValueError('No sobrescribir un archivo previo distinto')
    else:
        destination.write_bytes(content)
    digest = hashlib.sha256(content).hexdigest()
    print(destination.name, len(content), flush=True)
    return dict(item, sha256=digest, archive=key, source=metadata['links']['self'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--videos', action='store_true')
    parser.add_argument('--list-only', action='store_true')
    args = parser.parse_args()
    key = 'videos.zip' if args.videos else 'jointSequences-mediapipe.zip'
    rows = inventory(key)
    chosen = [row for row in rows if 'ex6_' in row['name'] and
              any(part in row['name'] for part in ('_cam1', '_cam3')) and
              (row['name'].endswith('.mp4') if args.videos else row['name'].endswith('_2d.npy'))]
    print(json.dumps(dict(selected=len(chosen), compressed_bytes=sum(r['compressed_bytes'] for r in chosen), files=chosen)), flush=True)
    if not args.list_only:
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda row: download_member(key, row), chosen))
        (DATA / (key + '.downloaded.json')).write_text(json.dumps(results, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
