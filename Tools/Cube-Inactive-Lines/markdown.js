'use strict';

const path = require('node:path');

function inMarkdownRoots(base, file, roots) {
    if (!Array.isArray(roots)) return false;
    return roots.some(root => {
        if (typeof root !== 'string' || !root.trim()) return false;
        const rel = path.relative(path.resolve(base, root), file);
        return rel !== '..' && !rel.startsWith('..' + path.sep) && !path.isAbsolute(rel);
    });
}

function isC(info) {
    return /^c(?:\s|$)/i.test(info.trim());
}

// Track non-C fences too, so examples inside a longer Markdown fence stay literal.
// Offsets are UTF-16, including the original line endings used by positionAt().
function* cBlocks(text) {
    let open;
    for (const line of text.matchAll(/^ {0,3}(\x60{3,}|~{3,})([^\r\n]*)(?:\r?\n|$)/gm)) {
        const [, marks, info] = line;
        if (!open) {
            if (marks[0] === '\x60' && info.includes('\x60')) continue;
            open = { marks, c: isC(info), start: line.index + line[0].length };
        } else if (marks.startsWith(open.marks) && !info.trim()) {
            if (open.c && open.start < line.index) yield [open.start, line.index];
            open = undefined;
        }
    }
    if (open?.c && open.start < text.length) yield [open.start, text.length];
}

// Syntax only. Examples can contain old code, new code and partial directives.
// Never resolve includes, evaluate #if or share symbol state across fences.
const palette = {
    plain:       ['#D9E8F7'],
    comment:     ['#626262'],
    keyword:     ['#DD2867', 'bold'],
    type:        ['#1290C3', 'bold'],
    string:      ['#17C6A3'],
    number:      ['#6897BB'],
    operator:    ['#E6E6FA'],
    punctuation: ['#F9FAF4'],
    definition:  ['#0DD140', 'bold'],
    call:        ['#A7EC21', 'bold'],
    declaration: ['#ED7F48'],
    local:       ['#FFBF26'],
    parameter:   ['#79ABFF'],
    field:       ['#66E1F8'],
    enumerator:  ['#8DDAF8', 'normal', 'italic']
};

const types = new Set('void char short int long signed unsigned float double _Bool bool'.split(' '));
const keywords = new Set(('auto break case const continue default do else enum extern for goto if inline ' +
    'register restrict return sizeof static struct switch typedef union volatile while _Alignas _Alignof ' +
    '_Atomic _Complex _Generic _Imaginary _Noreturn _Static_assert _Thread_local').split(' '));

function classify(text) {
    if (text.startsWith('/*') || text.startsWith('//')) return 'comment';
    if (/^["']/.test(text)) return 'string';
    if (/^[0-9]|^\.\d/.test(text)) return 'number';
    if (text.startsWith('#') || keywords.has(text) || (types.has(text) && text !== 'bool')) return 'keyword';
    if (/^[A-Za-z_]/.test(text)) {
        if (/(?:_t|TypeDef)$/.test(text)) return 'type';
        return 'plain';
    }
    return '(){}[],;'.includes(text) ? 'punctuation' : 'operator';
}

function tokens(source) {
    const lex = /\/\*[\s\S]*?(?:\*\/|$)|\/\/[^\r\n]*|"(?:\\[\s\S]|[^"\\\r\n])*"?|'(?:\\[\s\S]|[^'\\\r\n])*'?|#[ \t]*[a-zA-Z_]\w*|[a-zA-Z_]\w*|0[xX][\da-fA-F]+|0[bB][01]+|(?:\d+\.?\d*|\.\d+)(?:[Ee][+-]?\d+)?|->|[^\s]/gu;
    const result = Array.from(source.matchAll(lex), m => ({
        start: m.index, end: m.index + m[0].length, text: m[0], kind: classify(m[0])
    }));
    const items = result.filter(t => t.kind !== 'comment');
    const params = new Set(), locals = new Set(), enumerators = new Set();
    const braces = [];
    let signature = false, depth = 0;
    for (let i = 0; i < items.length; i++) {
        const t = items[i], name = t.text, prev = items[i - 1]?.text, next = items[i + 1]?.text;
        if (name === '{') {
            const tag = prev === 'enum' || prev === 'struct' || prev === 'union' ? prev : items[i - 2]?.text;
            braces.push(['enum', 'struct', 'union'].includes(tag) ? tag : 'block');
        }
        if (name === '}') braces.pop();
        if (name === '(') depth++;
        if (name === ')') depth = Math.max(0, depth - 1);
        if (name === ')' || name === ';' || name === '{') signature = false;
        if (!braces.length && (name === '}' || name === ';')) {
            params.clear();
            locals.clear();
        }
        if (t.kind !== 'plain' || types.has(name)) continue;
        let p = i - 1;
        while (items[p]?.text === '*') p--;
        const typed = types.has(items[p]?.text) || items[p]?.kind === 'type';
        const member = braces.at(-1);
        if (member === 'enum' && (prev === '{' || prev === ',') && !depth) enumerators.add(name);
        if (prev === '.' || prev === '->') t.kind = 'field';
        else if (/^#\s*define$/.test(prev)) t.kind = 'definition';
        else if (enumerators.has(name)) t.kind = 'enumerator';
        else if (next === '(' && typed) {
            t.kind = 'definition';
            signature = true;
            params.clear();
        } else if (/^[A-Z_][A-Z_0-9]*$/.test(name) || name === 'true' || name === 'false') continue;
        else if (next === '(') t.kind = 'call';
        else if (signature && typed) {
            t.kind = 'parameter';
            params.add(name);
        } else if (member && (typed || (!depth && prev === ',' && member !== 'enum'))) {
            if (member === 'struct' || member === 'union') t.kind = 'field';
            else {
                t.kind = 'declaration';
                locals.add(name);
            }
        } else if (params.has(name)) t.kind = 'parameter';
        else if (locals.has(name)) t.kind = 'local';
    }
    return result;
}

const styles = Object.fromEntries(Object.entries(palette).map(([key, [color, weight, style]]) =>
    [key, 'color:' + color + (weight ? ';font-weight:' + weight : '') + (style ? ';font-style:' + style : '')]));

function highlight(code, escape) {
    let html = '', offset = 0;
    for (const t of tokens(code)) {
        html += escape(code.slice(offset, t.start));
        html += '<span style="' + styles[t.kind] + '">' + escape(t.text) + '</span>';
        offset = t.end;
    }
    return html + escape(code.slice(offset));
}

function extendPreview(md, enabled) {
    const fence = md.renderer.rules.fence;
    md.renderer.rules.fence = (list, index, opts, env, renderer) => {
        if (!isC(list[index].info) || !enabled(env?.currentDocument)) {
            return fence(list, index, opts, env, renderer);
        }
        // Keep markdown-it's own attributes for scroll sync, copy and source links.
        const options = { ...opts, highlight: code => highlight(code, md.utils.escapeHtml) };
        return fence(list, index, options, env, renderer).replace(/^<pre>/, '<pre class="cube-md-c">');
    };
    return md;
}

module.exports = { inMarkdownRoots, cBlocks, tokens, palette, extendPreview };
