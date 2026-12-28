"""Read skipped C preprocessor ranges using libclang. No compiler commands run."""
import ctypes as c
import json
from pathlib import Path
import shlex
import sys


class Unsaved(c.Structure):
    _fields_ = [('name', c.c_char_p), ('text', c.c_char_p), ('size', c.c_ulong)]


class Location(c.Structure):
    _fields_ = [('ptrs', c.c_void_p * 2), ('offset', c.c_uint)]


class Range(c.Structure):
    _fields_ = [('ptrs', c.c_void_p * 2), ('start', c.c_uint), ('end', c.c_uint)]


class RangeList(c.Structure):
    _fields_ = [('count', c.c_uint), ('ranges', c.POINTER(Range))]


def load_clang(xtensa):
    # The system libclang lacks the Xtensa backend. Never load a plugin from the database.
    if xtensa:
        root = Path.home() / '.espressif/tools/esp-clang-libs'
        libs = sorted(root.glob('*/esp-clang/lib/libclang.so'))
        if not libs:
            raise FileNotFoundError("esp-clang-libs unavailable")
        lib = c.CDLL(str(libs[-1]))
    else:
        lib = c.CDLL('libclang-18.so.18')
    ptr, string, num = c.c_void_p, c.c_char_p, c.c_uint

    def bind(name, result, *args):
        fn = getattr(lib, 'clang_' + name)
        fn.restype, fn.argtypes = result, args

    bind('createIndex', ptr, c.c_int, c.c_int)
    bind('parseTranslationUnit', ptr, ptr, string, c.POINTER(string), c.c_int,
         c.POINTER(Unsaved), num, num)
    bind('getFile', ptr, ptr, string)
    bind('getSkippedRanges', c.POINTER(RangeList), ptr, ptr)
    bind('getRangeStart', Location, Range)
    bind('getRangeEnd', Location, Range)
    bind('getSpellingLocation', None, Location, ptr, c.POINTER(num), ptr, ptr)
    bind('disposeSourceRangeList', None, c.POINTER(RangeList))
    bind('disposeTranslationUnit', None, ptr)
    bind('disposeIndex', None, ptr)
    return lib


def skipped(unit, flags, file, text, overlays=None):
    """Both directive lines are included, coordinates are one-based."""
    lib = load_clang('--target=xtensa-esp-elf' in flags)
    index = lib.clang_createIndex(0, 0)
    args = (c.c_char_p * len(flags))(*(arg.encode() for arg in flags))
    inputs = {**(overlays or {}), str(file): text}
    buffers = (Unsaved * len(inputs))()
    for i, (path, value) in enumerate(inputs.items()):
        source = value.encode()
        buffers[i] = Unsaved(path.encode(), source, len(source))
    tu = ranges = None

    def line(location):
        number = c.c_uint()
        lib.clang_getSpellingLocation(location, None, c.byref(number), None, None)
        return number.value

    try:
        # DetailedPreprocessingRecord | Incomplete | SkipFunctionBodies | KeepGoing.
        # The preprocessor still visits conditional directives inside functions.
        tu = lib.clang_parseTranslationUnit(index, str(unit).encode(), args, len(args),
                                           buffers, len(inputs), 0x001 | 0x002 | 0x040 | 0x200)
        if not tu:
            raise ValueError("libclang could not parse this translation unit")
        handle = lib.clang_getFile(tu, str(file).encode())
        if not handle:
            return []
        ranges = lib.clang_getSkippedRanges(tu, handle)
        if not ranges:
            return []
        return [(line(lib.clang_getRangeStart(r)), line(lib.clang_getRangeEnd(r)))
                for r in ranges.contents.ranges[:ranges.contents.count]]
    finally:
        if ranges:
            lib.clang_disposeSourceRangeList(ranges)
        if tu:
            lib.clang_disposeTranslationUnit(tu)
        lib.clang_disposeIndex(index)


def flags_for(entry):
    """Only import preprocessor inputs. Never pass response files, plugins or output flags."""
    argv = entry.get('arguments') or shlex.split(entry['command'])
    directory = Path(entry['directory'])
    compiler = Path(argv[0])
    flags = ['-x', 'c', '-w', '-ferror-limit=0']
    target = None
    if compiler.name == 'arm-none-eabi-gcc':
        target = 'arm-none-eabi'
        flags += ['--target=arm-none-eabi', '-mcpu=cortex-m4', '-mthumb',
                  '-mfpu=fpv4-sp-d16', '-mfloat-abi=hard']
    elif compiler.name.startswith('xtensa-'):
        target = 'xtensa-esp-elf'
        flags += ['--target=xtensa-esp-elf', '-mcpu=esp32s3']
    it = iter(argv[1:])
    for arg in it:
        if arg in ('-I', '-isystem', '-iquote', '-include', '-imacros'):
            flags += [arg, str(directory / next(it))]
        elif arg.startswith('-I') and len(arg) > 2:
            flags.append('-I' + str(directory / arg[2:]))
        elif arg in ('-D', '-U'):
            flags.append(arg + next(it))
        elif arg.startswith(('-D', '-U', '-std=')):
            flags.append(arg)
    if target:
        base = compiler.parent.parent
        flags.append('-nostdinc')
        includes = sorted((base / 'lib/gcc' / target).glob('*/include'))
        if target == 'xtensa-esp-elf' and (base / 'picolibc/include').is_dir():
            includes.append(base / 'picolibc/include')
        for include in includes + [base / target / 'include']:
            flags += ['-isystem', str(include)]
    return flags


def analyse(request):
    file = Path(request['file']).resolve()
    entries = json.loads(Path(request['database']).read_text())
    fallback = request.get('fallback')
    found = None
    for entry in entries:
        unit = Path(entry['directory']) / entry['file']
        if unit == file:
            found = (unit, entry)
            break
        if fallback and str(unit) == fallback and file.suffix in ('.h', '.inc'):
            found = (unit, entry)
    if not found:
        return []
    unit, entry = found
    return skipped(unit, flags_for(entry), file, request['text'], request.get('overlays'))


if __name__ == '__main__':
    json.dump(analyse(json.load(sys.stdin)), sys.stdout)
