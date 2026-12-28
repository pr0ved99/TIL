'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { inMarkdownRoots, cBlocks, tokens, extendPreview, palette } = require('./markdown');

function bodies(md) {
    return Array.from(cBlocks(md), ([from, to]) => md.slice(from, to));
}

test('only selected folders, with directory boundaries', () => {
    const scope = name => inMarkdownRoots('/repo', name, ['firmware', 'docs/plans']);
    assert.ok(scope('/repo/firmware/tests/README.md'));
    assert.ok(scope('/repo/docs/plans/guide.md'));
    assert.ok(!scope('/repo/firmware-old/README.md'));
    assert.ok(!scope('/repo/docs/README.md'));
    assert.ok(inMarkdownRoots('/esp', '/esp/guide.md', ['.']));
    assert.ok(!inMarkdownRoots('/esp', '/esp/guide.md', []));
});

test('C only, preserving CRLF, Unicode, empty lines and incomplete #if snippets', () => {
    const md = '한글 🔧\r\n~~~C\r\n#if FLAG\r\n\r\n~~~~\r\n' +
        '~~~cpp\nint skip;\n~~~\n  ~~~c title\nint x;\n  ~~~\n~~~c\nint y;';
    assert.deepEqual(bodies(md), ['#if FLAG\r\n\r\n', 'int x;\n', 'int y;']);
});

test('a longer outer fence contains the literal Markdown example', () => {
    const tick = '\x60'.repeat(3);
    const md = [tick + '\x60md', tick + 'c', 'int skip;', tick, tick + '\x60',
        tick + 'c', 'int ok;', tick].join('\n');
    assert.deepEqual(bodies(md), ['int ok;\n']);
});

test('types, declarations, arguments, calls, fields and literals', () => {
    const code = 'static int test(const state_t *s, uint32_t dt) {\n' +
        '  int value = read(s->input, dt + 10U);\n  return value;\n}';
    const items = tokens(code);
    const kinds = name => items.filter(t => t.text === name).map(t => t.kind);
    assert.deepEqual(kinds('test'), ['definition']);
    assert.deepEqual(kinds('s'), ['parameter', 'parameter']);
    assert.deepEqual(kinds('dt'), ['parameter', 'parameter']);
    assert.deepEqual(kinds('read'), ['call']);
    assert.deepEqual(kinds('input'), ['field']);
    assert.deepEqual(kinds('10'), ['number']);
    assert.deepEqual(kinds('U'), ['plain']);
    assert.deepEqual(kinds('value'), ['declaration', 'local']);
    assert.deepEqual(kinds('state_t'), ['type']);
    assert.ok(items.every(t => code.slice(t.start, t.end) === t.text));
    assert.equal(tokens('value;')[0].kind, 'plain');
});

test('comments and quoted examples are opaque, enum and struct names are local to a fence', () => {
    const items = tokens('/*\n fake(); */ "fake()" // fake()\n' +
        'enum { A = 1, B }; struct { int x, y; }; run(A);');
    assert.deepEqual(items.slice(0,3).map(t => t.kind), ['comment', 'string', 'comment']);
    assert.deepEqual(items.filter(t => t.kind === 'field').map(t => t.text), ['x', 'y']);
    assert.deepEqual(items.filter(t => t.kind === 'enumerator').map(t => t.text), ['A', 'B', 'A']);
    assert.deepEqual(items.filter(t => t.kind === 'call').map(t => t.text), ['run']);
});

function preview(code, language = 'c', file = 'target') {
    const options = { highlight: () => 'default' };
    const md = {
        renderer: { rules: {
            fence: (list, i, opts) => '<pre><code data-line="8">' + opts.highlight(list[i].content) + '</code></pre>'
        } },
        utils: { escapeHtml: s => s.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;') }
    };
    extendPreview(md, uri => uri === 'target');
    const html = md.renderer.rules.fence([{ content: code, info: language }], 0, options, { currentDocument: file });
    assert.equal(options.highlight(), 'default');
    return html;
}

test('preview preserves markup and escapes code, both branches get the same colors', () => {
    const html = preview('#if 0\nrun();\n#else\nrun();\n#endif\n"<img>" && 1\n');
    assert.match(html, /^<pre class="cube-md-c"><code data-line="8">/);
    assert.doesNotMatch(html, /<img>|background|#1E1E1E/i);
    assert.match(html, /&lt;img&gt;/);
    assert.equal(html.split(palette.call[0]).length - 1, 2);
    assert.equal(html.replace(/<[^>]+>/g, ''), '#if 0\nrun();\n#else\nrun();\n#endif\n"&lt;img&gt;" &amp;&amp; 1\n');
});

test('other languages and unrelated files keep the original preview', () => {
    const expected = '<pre><code data-line="8">default</code></pre>';
    for (const tag of ['', 'cpp', 'c++', 'json', 'bash']) assert.equal(preview('', tag), expected);
    assert.equal(preview('', 'c', 'external'), expected);
});
