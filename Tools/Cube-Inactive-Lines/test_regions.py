import json
from pathlib import Path
import tempfile
import unittest

import regions


class InactiveRanges(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.file = self.root / 'buffer.c'
        self.db = self.root / 'compile_commands.json'
        self.opts = ['fake-gcc', '-I', '.', '-DSELECTED=2', '-c', 'buffer.c']
        self.entry = {'directory': str(self.root), 'file': 'buffer.c', 'arguments': self.opts}

    def analyse(self, text, **extra):
        self.db.write_text(json.dumps([self.entry]))
        return regions.analyse(dict({'file': str(self.file), 'text': text,
                                     'database': str(self.db)}, **extra))

    def test_in_function_crlf_empty_line(self):
        text = 'void f(void) {\r\n#if !SELECTED\r\n\r\n int x;\r\n#endif\r\n}\r\n'
        self.assertEqual(self.analyse(text), [(2, 5)])

    def test_nested(self):
        text = '#if 0\n#if 1\nint x;\n#endif\n#endif\n#if 1\n#if 0\nint y;\n#endif\n#endif'
        self.assertEqual(self.analyse(text), [(1, 5), (7, 9)])

    def test_elif_else(self):
        text = '#if SELECTED == 1\nint x;\n#elif SELECTED == 2\nint y;\n#else\nint z;\n#endif'
        self.assertEqual(self.analyse(text), [(1, 3), (5, 7)])

    def test_comments_and_strings(self):
        text = '/*\n#if 0\n#endif\n*/\nchar *s = "#if 0";\n#if SELECTED\nint x;\n#endif'
        self.assertEqual(self.analyse(text), [])

    def test_unsaved_header(self):
        header = self.root / 'config.h'
        header.write_text('#define ENABLED 1\n')
        text = '#include "config.h"\n#if ENABLED\nint x;\n#endif'
        self.assertEqual(self.analyse(text), [])
        self.assertEqual(self.analyse(text, overlays={str(header): '#define ENABLED 0\n'}), [(2, 4)])
        self.assertEqual(header.read_text(), '#define ENABLED 1\n')

    def test_included_file_fallback(self):
        self.file.write_text('#include "part.inc"\n')
        inc = self.root / 'part.inc'
        inc.write_text('int old;\n')
        self.assertEqual(self.analyse('#if SELECTED != 2\nint x;\n#endif',
                                      file=str(inc), fallback=str(self.file)), [(1, 3)])

    def test_database_scope(self):
        self.assertEqual(self.analyse('#if 0\n#endif', file=str(self.root / 'other.c')), [])

    def test_allowlist_and_quoted_paths(self):
        del self.entry['arguments']
        self.entry['command'] = 'fake-cc -I"folder name" -D TEST -UOLD @args -o out -fplugin=ignored -c buffer.c'
        self.assertEqual(regions.flags_for(self.entry), [
            '-x', 'c', '-w', '-ferror-limit=0', '-I' + str(self.root / 'folder name'), '-DTEST', '-UOLD'])


if __name__ == '__main__':
    unittest.main()
