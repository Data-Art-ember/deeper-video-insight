"""Export only files from the committed Git tree, with checksums."""
import hashlib
import subprocess
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

root = Path(__file__).resolve().parents[1]
target = root / 'DVI_Portable.zip'
tmp = target.with_suffix('.partial')
subprocess.run(['git', 'archive', '--format=zip', '--prefix=DVI/',
                '-o', str(tmp), 'HEAD'], cwd=root, check=True)
with ZipFile(tmp, 'a', compression=ZIP_DEFLATED) as archive:
    sums = []
    for entry in archive.infolist():
        if not entry.is_dir():
            checksum = hashlib.sha256(archive.read(entry)).hexdigest()
            sums.append(f'{checksum}  {entry.filename[4:]}\n')
    archive.writestr('DVI/SHA256SUMS', ''.join(sums))
with ZipFile(tmp) as archive:
    if archive.testzip():
        raise ValueError('Archive integrity check failed')
tmp.replace(target)
print(target, len(sums) + 1, target.stat().st_size)
