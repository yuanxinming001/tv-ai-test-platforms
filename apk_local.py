"""Read-only local APK metadata, without extracting or executing code."""
from pathlib import Path
import hashlib
import zipfile

def inspect_apk(value):
    path=Path(str(value).strip().strip('"'))
    if not path.is_absolute() or str(path).startswith(('\\\\','//')):raise ValueError('请填写服务器电脑上的本地绝对路径，不支持网络路径')
    path=path.resolve()
    if path.suffix.lower()!='.apk' or not path.is_file():raise ValueError('APK不存在或不是.apk文件')
    size=path.stat().st_size
    if size>1024**3:raise ValueError('暂不支持大于1GB的APK')
    try:
        with zipfile.ZipFile(path) as archive:
            if 'AndroidManifest.xml' not in archive.namelist():raise ValueError('不是有效APK：缺少AndroidManifest.xml')
    except zipfile.BadZipFile:raise ValueError('APK文件已损坏或格式无效') from None
    digest=hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''):digest.update(chunk)
    return dict(path=str(path),name=path.name,size=size,sha256=digest.hexdigest(),message='APK读取成功')
