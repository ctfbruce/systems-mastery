"""Additional single-use Linux environments. No host command interpreter."""
import os
from pathlib import Path
import subprocess
import tempfile

from grader import _run, _text, _MIB, _MAX_OUTPUT, _TOOLCHAIN


def base():
    args=[_TOOLCHAIN[0],'--unshare-all','--unshare-user','--disable-userns',
          '--die-with-parent','--new-session','--cap-drop','ALL',
          '--ro-bind','/usr','/usr','--symlink','usr/bin','/bin',
          '--symlink','usr/lib','/lib','--ro-bind','/dev/null','/dev/null',
          '--size',str(8*_MIB),'--tmpfs','/tmp']
    if Path('/usr/lib64').exists():
        args+=['--symlink','usr/lib64','/lib64']
    return args


def bounded(cpu,megabytes,procs):
    return ['--remount-ro','/','--',_TOOLCHAIN[1],'--core=0','--nofile=64',
            f'--cpu={cpu}',f'--as={megabytes*_MIB}',f'--fsize={_MAX_OUTPUT}',f'--nproc={procs}','--']


def shell(work,source,stdin):
    script=work/'script'
    script.write_text(source)
    command=base()+['--ro-bind',str(script),'/submission','--size',str(4*_MIB),'--tmpfs','/lab','--chdir','/lab']
    return _run(command+bounded(2,128,12)+['/bin/bash','--noprofile','--norc','/submission'],stdin,3)


INIT=r'''#!/bin/sh
/bin/busybox --install -s /bin
mount -t proc proc /proc
mount -t sysfs sysfs /sys
cd /lab
echo MASTERY-BEGIN
/bin/sh /submission </input
echo MASTERY-END-$?
poweroff -f
'''


def guest_ready():
    kernel=os.getenv('MASTERY_VM_KERNEL')
    tools=('/usr/bin/qemu-system-x86_64','/usr/bin/cpio',
           os.getenv('MASTERY_VM_BUSYBOX','/usr/bin/busybox'))
    return bool(kernel and Path(kernel).is_file() and os.access(kernel,os.R_OK)
                and all(Path(x).is_file() and os.access(x,os.X_OK) for x in tools))


def guest(work,source,stdin):
    # Both paths are chosen by the operator. Never accept guest options from
    # the browser or from an interviewer. RAM-only guest, no block devices.
    kernel=os.getenv('MASTERY_VM_KERNEL')
    busybox=Path(os.getenv('MASTERY_VM_BUSYBOX','/usr/bin/busybox'))
    if not kernel or not Path(kernel).is_file() or not os.access(kernel,os.R_OK) or not busybox.is_file():
        raise OSError('Set MASTERY_VM_KERNEL to a readable x86-64 Linux bzImage and install static BusyBox.')
    root=work/'ram'
    root.mkdir()
    for sub in ('bin','dev','proc','sys','lab','tmp'):
        (root/sub).mkdir()
    for name,data in (('init',INIT),('submission',source),('input',stdin)):
        (root/name).write_text(data)
    (root/'init').chmod(0o755)
    (root/'bin/busybox').write_bytes(busybox.read_bytes())
    (root/'bin/busybox').chmod(0o755)
    (root/'bin/sh').symlink_to('busybox')
    archive=work/'boot.cpio'
    with archive.open('wb') as f:
        names='\n'.join(str(x.relative_to(root)) for x in sorted(root.rglob('*')))+'\n'
        subprocess.run(['/usr/bin/cpio','-o','-H','newc','--quiet','--owner=0:0'],input=names.encode(),
                       cwd=root,stdout=f,stderr=subprocess.DEVNULL,timeout=4,check=True)
    args=base()+['--ro-bind',str(archive),'/ram','--ro-bind',kernel,'/kernel',
                 '--proc','/proc','--ro-bind','/dev/urandom','/dev/urandom']
    cmd=['/usr/bin/qemu-system-x86_64','-nodefaults','-no-user-config','-display','none',
         '-monitor','none','-serial','stdio','-net','none','-no-reboot','-m','256M',
         '-accel','tcg,thread=single,tb-size=32','-smp','1','-cpu','max',
         '-sandbox','on,obsolete=deny,elevateprivileges=deny,spawn=deny,resourcecontrol=deny',
         '-kernel','/kernel','-initrd','/ram','-append',
         'console=ttyS0 quiet loglevel=0 panic=-1 init=/init rdinit=/init']
    status,out,err=_run(args+bounded(16,2048,32)+cmd,'',20)
    body=out.replace(b'\r',b'').partition(b'MASTERY-BEGIN\n')[2]
    data,marker,exitcode=body.rpartition(b'MASTERY-END-')
    if not marker:
        raise OSError('The guest failed to finish. Check QEMU, kernel, static BusyBox and timeout. '+_text(err or out[-600:],600))
    return (status or int(exitcode.splitlines()[0]) if exitcode.splitlines()[0].isdigit() else 1),data,err

