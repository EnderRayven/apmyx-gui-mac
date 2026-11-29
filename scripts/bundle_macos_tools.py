"""Copy tools and their Mach-O dependency closure, removing Homebrew load paths."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys


def output(*args):
    return subprocess.check_output(args, text=True)


def rpaths(path):
    lines = output('otool', '-l', str(path)).splitlines()
    return [lines[index + 2].strip().split(' ', 2)[1]
            for index, line in enumerate(lines) if line.strip() == 'cmd LC_RPATH']


def dependencies(path):
    return [line.strip().split(' (compatibility', 1)[0]
            for line in output('otool', '-L', str(path)).splitlines()[1:] if line.strip()]


def bundle(destination):
    destination = Path(destination)
    (destination / 'bin').mkdir(parents=True, exist_ok=True)
    (destination / 'lib').mkdir(exist_ok=True)
    copied = {}
    used_names = {}
    formulas = set()

    def copy(source, binary=False):
        source = Path(source).resolve()
        if source in copied:
            return copied[source]
        target = destination / ('bin' if binary else 'lib') / source.name
        if target in used_names and used_names[target] != source:
            raise RuntimeError(f'Conflicting libraries: {source} and {used_names[target]}')
        copied[source] = target
        used_names[target] = source
        shutil.copy2(source, target)
        target.chmod(target.stat().st_mode | 0o200)
        subprocess.run(['codesign', '--remove-signature', str(target)], capture_output=True)
        if 'Cellar' in source.parts:
            index = source.parts.index('Cellar')
            formulas.add(Path(*source.parts[:index + 3]))
        for dependency in dependencies(source):
            if dependency.startswith(('/usr/lib/', '/System/')):
                continue
            candidates = []
            if dependency.startswith('@rpath/'):
                for value in rpaths(source):
                    value = value.replace('@loader_path', str(source.parent)).replace('@executable_path', str(source.parent))
                    candidates.append(Path(value) / dependency[len('@rpath/'):])
            else:
                candidates.append(Path(dependency.replace('@loader_path', str(source.parent))))
            resolved = next((path.resolve() for path in candidates if path.is_file()), None)
            if resolved == source:
                continue  # LC_ID_DYLIB is also printed by otool -L.
            if resolved is None:
                raise RuntimeError(f'Unresolved dependency {dependency} in {source}')
            library = copy(resolved)
            relative = '@loader_path/' + ('../lib/' if binary else '') + library.name
            subprocess.run(['install_name_tool', '-change', dependency, relative, str(target)], check=True)
        if not binary:
            subprocess.run(['install_name_tool', '-id', '@rpath/' + target.name, str(target)], check=True)
        for value in rpaths(target):
            if value.startswith(('/opt/homebrew', '/usr/local')):
                subprocess.run(['install_name_tool', '-delete_rpath', value, str(target)], check=True)
        return target

    for name in ('qemu-system-x86_64', 'ffmpeg', 'ffprobe'):
        source = shutil.which(name)
        if not source:
            raise RuntimeError(f'Missing build tool: {name}')
        copy(source, binary=True)
    share = destination / 'share/qemu'
    share.mkdir(parents=True, exist_ok=True)
    qemu_share = Path(output('brew', '--prefix', 'qemu').strip()) / 'share/qemu'
    patterns = ('bios*.bin', 'vgabios*.bin', '*.rom', 'kvmvapic.bin', 'linuxboot*.bin', 'pvh.bin', 'multiboot.bin')
    for pattern in patterns:
        for source in qemu_share.glob(pattern):
            if source.is_file():
                shutil.copy2(source, share / source.name)
    licenses = destination / 'licenses'
    licenses.mkdir(exist_ok=True)
    for formula in sorted(formulas):
        folder = licenses / formula.parent.name
        folder.mkdir(exist_ok=True)
        for pattern in ('LICENSE*', 'COPYING*', 'NOTICE*', '.brew/*.rb', 'share/doc/*/COPYING*'):
            for source in formula.glob(pattern):
                if source.is_file():
                    shutil.copy2(source, folder / source.name)
    manifest = [{'source': str(source), 'path': str(target.relative_to(destination)),
                 'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest()}
                for source, target in copied.items()]
    (destination / 'manifest.json').write_text(json.dumps(manifest, indent=2))
    print(f'Bundled {len(copied)} tools and libraries; {len(formulas)} formula notices.')


if __name__ == '__main__':
    bundle(sys.argv[1])
