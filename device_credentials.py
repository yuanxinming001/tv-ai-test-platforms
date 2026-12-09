"""Per-device installation PINs in the current Windows user's credential vault."""
import ctypes
from ctypes import wintypes
import os
import re

class Credential(ctypes.Structure):
    _fields_=[('Flags',wintypes.DWORD),('Type',wintypes.DWORD),('TargetName',wintypes.LPWSTR),('Comment',wintypes.LPWSTR),('LastWritten',wintypes.FILETIME),('CredentialBlobSize',wintypes.DWORD),('CredentialBlob',ctypes.POINTER(ctypes.c_ubyte)),('Persist',wintypes.DWORD),('AttributeCount',wintypes.DWORD),('Attributes',ctypes.c_void_p),('TargetAlias',wintypes.LPWSTR),('UserName',wintypes.LPWSTR)]

def target(device):
    if not re.fullmatch(r'[A-Za-z0-9_.:-]{1,120}',device):raise ValueError('无效设备标识')
    return 'tv-ai-test-platform/install-pin/'+device

def api():
    if os.name!='nt':raise RuntimeError('安装凭据需要Windows凭据管理器')
    dll=ctypes.WinDLL('Advapi32.dll',use_last_error=True)
    dll.CredWriteW.argtypes=[ctypes.POINTER(Credential),wintypes.DWORD];dll.CredWriteW.restype=wintypes.BOOL
    dll.CredReadW.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,ctypes.POINTER(ctypes.POINTER(Credential))];dll.CredReadW.restype=wintypes.BOOL
    dll.CredFree.argtypes=[ctypes.c_void_p];dll.CredFree.restype=None
    return dll

def save_pin(device,pin):
    if not isinstance(pin,str) or not re.fullmatch(r'[0-9]{4,12}',pin):raise ValueError('设备PIN需4至12位数字')
    dll=api();data=pin.encode('utf-16-le');blob=(ctypes.c_ubyte*len(data)).from_buffer_copy(data)
    credential=Credential(Type=1,TargetName=target(device),Comment='Authorized test-device installation verification',CredentialBlobSize=len(data),CredentialBlob=blob,Persist=2,UserName=device)
    if not dll.CredWriteW(ctypes.byref(credential),0):raise RuntimeError('保存设备安装凭据失败')

def read_pin(device):
    dll=api();pointer=ctypes.POINTER(Credential)()
    if not dll.CredReadW(target(device),1,0,ctypes.byref(pointer)):
        if ctypes.get_last_error()==1168:return None
        raise RuntimeError('读取设备安装凭据失败')
    try:return ctypes.string_at(pointer.contents.CredentialBlob,pointer.contents.CredentialBlobSize).decode('utf-16-le')
    finally:dll.CredFree(pointer)
