'use strict';

const vscode = require('vscode');
const { execFile } = require('node:child_process');
const { homedir } = require('node:os');
const path = require('node:path');
const { window, workspace } = vscode;
const { inMarkdownRoots, cBlocks, tokens, palette, extendPreview } = require('./markdown');

function markdownEnabled(uri) {
    if (!workspace.isTrusted || uri?.scheme !== 'file') return false;
    const folder = workspace.getWorkspaceFolder(uri);
    if (!folder) return false;
    const roots = workspace.getConfiguration('cubeInactiveLines', uri).get('markdownRoots', []);
    return inMarkdownRoots(folder.uri.fsPath, uri.fsPath, roots);
}

function markdownEditor(context) {
    const create = options => window.createTextEditorDecorationType({
        rangeBehavior: vscode.DecorationRangeBehavior.ClosedClosed, ...options
    });
    const decorations = { block: create({ isWholeLine: true, backgroundColor: '#2F2F2F' }) };
    for (const [key, [color, fontWeight = 'normal', fontStyle = 'normal']] of Object.entries(palette)) {
        decorations[key] = create({ color, fontWeight, fontStyle });
    }
    const painted = new WeakSet();
    function paint(editor) {
        const doc = editor.document;
        const enabled = doc.languageId === 'markdown' && markdownEnabled(doc.uri);
        if (!enabled && !painted.has(editor)) return;
        const ranges = Object.fromEntries(Object.keys(decorations).map(k => [k, []]));
        if (enabled) {
            const text = doc.getText();
            const range = (from, to) => new vscode.Range(doc.positionAt(from), doc.positionAt(to));
            for (const [from, to] of cBlocks(text)) {
                ranges.block.push(range(from, to - 1));
                for (const t of tokens(text.slice(from, to))) {
                    ranges[t.kind].push(range(from + t.start, from + t.end));
                }
            }
            painted.add(editor);
        } else {
            painted.delete(editor);
        }
        for (const [key, decoration] of Object.entries(decorations)) {
            editor.setDecorations(decoration, ranges[key]);
        }
    }
    let timer;
    const refresh = () => window.visibleTextEditors.forEach(paint);
    context.subscriptions.push(
        ...Object.values(decorations),
        window.onDidChangeVisibleTextEditors(refresh),
        workspace.onDidChangeConfiguration(e => {
            if (e.affectsConfiguration('cubeInactiveLines.markdownRoots')) refresh();
        }),
        workspace.onDidChangeTextDocument(e => {
            if (!e.contentChanges.length || e.document.languageId !== 'markdown') return;
            clearTimeout(timer);
            timer = setTimeout(refresh, 180);
        }),
        { dispose: () => clearTimeout(timer) }
    );
    refresh();
    return refresh;
}

function projectFor(doc) {
    if (doc.uri.scheme !== 'file' || doc.languageId !== 'c') return;
    const folder = workspace.getWorkspaceFolder(doc.uri);
    if (!folder || !workspace.isTrusted) return;
    const base = folder.uri.fsPath;
    const resolve = p => p.startsWith('~/') ? path.join(homedir(), p.slice(2)) : path.resolve(base, p);
    const projects = workspace.getConfiguration('cubeInactiveLines', doc.uri).get('projects', []);
    for (const p of projects) {
        if (!p || typeof p.root !== 'string' || typeof p.database !== 'string') continue;
        const root = resolve(p.root);
        const relative = path.relative(root, doc.fileName);
        if (relative.startsWith('..' + path.sep) || path.isAbsolute(relative)) continue;
        return {
            root,
            database: resolve(p.database),
            fallback: typeof p.fallback === 'string' ? resolve(p.fallback) : undefined
        };
    }
}

function activate(context) {
    const refreshMarkdown = markdownEditor(context);
    const shade = window.createTextEditorDecorationType({
        isWholeLine: true,
        backgroundColor: '#1E1E1E',
        rangeBehavior: vscode.DecorationRangeBehavior.ClosedClosed
    });
    const log = window.createOutputChannel('Cube Inactive Lines', { log: true });
    const pending = new Map();
    const helper = context.asAbsolutePath('regions.py');

    function cancel(doc) {
        const job = pending.get(doc);
        if (!job) return;
        pending.delete(doc);
        clearTimeout(job.timer);
        job.child?.kill();
    }

    function paint(doc, ranges) {
        for (const editor of window.visibleTextEditors) {
            if (editor.document === doc) editor.setDecorations(shade, ranges);
        }
    }

    function analyse(doc, project, job) {
        const version = doc.version;
        const overlays = {};
        for (const other of workspace.textDocuments) {
            if (other !== doc && other.isDirty && projectFor(other)?.root === project.root) {
                overlays[other.fileName] = other.getText();
            }
        }
        const request = { ...project, file: doc.fileName, text: doc.getText(), overlays };
        job.child = execFile('/usr/bin/python3', ['-I', '-B', helper], { timeout: 8000 },
            (error, stdout) => {
                if (pending.get(doc) !== job) return;
                pending.delete(doc);
                if (doc.isClosed || doc.version !== version) return;
                try {
                    if (error) throw error;
                    const ranges = JSON.parse(stdout)
                        .filter(([start, end]) => start > 0 && end >= start && end <= doc.lineCount)
                        .map(([start, end]) => new vscode.Range(
                            start - 1, 0, end - 1, doc.lineAt(end - 1).text.length));
                    paint(doc, ranges);
                    log.debug(path.basename(doc.fileName) + ': ' + ranges.length + ' ranges');
                } catch (e) {
                    paint(doc, []);
                    log.warn(path.basename(doc.fileName) + ': ' + e.message);
                }
            });
        // The helper can be cancelled while a dirty buffer is being sent.
        job.child.stdin.on('error', err => {
            if (pending.get(doc) === job) log.warn(err.message);
        });
        job.child.stdin.end(JSON.stringify(request));
    }

    function refresh(delay = 0) {
        const visible = new Set(window.visibleTextEditors.map(e => e.document));
        for (const doc of pending.keys()) cancel(doc);
        for (const doc of visible) {
            const project = projectFor(doc);
            if (!project) {
                paint(doc, []);
                continue;
            }
            const job = {};
            pending.set(doc, job);
            job.timer = setTimeout(() => analyse(doc, project, job), delay);
        }
    }

    context.subscriptions.push(
        shade, log,
        vscode.commands.registerCommand('cubeInactiveLines.refresh', () => {
            refresh();
            refreshMarkdown();
        }),
        window.onDidChangeVisibleTextEditors(() => refresh()),
        workspace.onDidChangeConfiguration(e => {
            if (e.affectsConfiguration('cubeInactiveLines')) refresh();
        }),
        workspace.onDidChangeTextDocument(e => {
            if (e.contentChanges.length && projectFor(e.document)) refresh(400);
        }),
        workspace.onDidCloseTextDocument(doc => {
            cancel(doc);
            if (projectFor(doc)) refresh(100);
        }),
        workspace.onDidSaveTextDocument(doc => {
            if (projectFor(doc) || path.basename(doc.fileName) === 'compile_commands.json') refresh(100);
        }),
        { dispose: () => { for (const doc of pending.keys()) cancel(doc); } }
    );
    refresh();
    return { extendMarkdownIt: md => extendPreview(md, markdownEnabled) };
}

module.exports = { activate };
