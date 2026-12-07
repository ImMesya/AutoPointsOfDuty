"""Build the .wotmod package with CPython 2.7."""

import os
import py_compile
import shutil
import sys
import tempfile
from zipfile import ZIP_STORED, ZipFile, ZipInfo


MOD_ID = 'autopointsofduty.collector'
VERSION = '1.0.1'
MODULE = 'mod_auto_points_of_duty'
META = '''<root>
  <id>{mod_id}</id>
  <version>{version}</version>
  <name>Auto Points of Duty</name>
  <description>Automatically claims completed Tour Missions in the garage.</description>
</root>
'''


def main():
    if sys.version_info[:2] != (2, 7):
        sys.exit('Build this package with CPython 2.7 to match the WoT client.')

    root = os.path.dirname(os.path.abspath(__file__))
    output = os.path.join(root, '{}_{}.wotmod'.format(MOD_ID, VERSION))
    temporary = tempfile.mkdtemp(prefix='autopointsofduty-')
    try:
        bytecode = os.path.join(temporary, MODULE + '.pyc')
        entry = 'res/scripts/client/gui/mods/' + MODULE + '.pyc'
        py_compile.compile(os.path.join(root, MODULE + '.py'), cfile=bytecode,
                           dfile=entry[4:-1], doraise=True)
        with open(bytecode, 'rb') as compiled:
            # Retain the Python magic number and omit the source timestamp.
            header = compiled.read(8)
            payload = header[:4] + b'\0' * 4 + compiled.read()
        with open(os.path.join(root, 'LICENSE'), 'rb') as license_file:
            license_text = license_file.read().replace(b'\r\n', b'\n')
        with ZipFile(output, 'w', ZIP_STORED) as archive:
            archive.writestr(ZipInfo('meta.xml'), META.format(mod_id=MOD_ID, version=VERSION))
            archive.writestr(ZipInfo('LICENSE'), license_text)
            for directory in ('res/', 'res/scripts/', 'res/scripts/client/',
                              'res/scripts/client/gui/', 'res/scripts/client/gui/mods/'):
                info = ZipInfo(directory)
                info.external_attr = 0o40755 << 16 | 0x10
                archive.writestr(info, '')
            archive.writestr(ZipInfo(entry), payload)
    finally:
        shutil.rmtree(temporary)
    print(output)


if __name__ == '__main__':
    main()
