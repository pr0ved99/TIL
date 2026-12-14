// Serve only the PC fixture to a local, isolated test page. No device endpoint.
const http = require('node:http');
const {spawn} = require('node:child_process');
const {createInterface} = require('node:readline');
const {readFileSync} = require('node:fs');
const {wsServer} = require(process.argv[2]);  // Playwright 1.59.0 utilsBundle.js
const html = readFileSync('page.html');
let origin, used = false;
const server = http.createServer((req, res) => {
    if (req.url !== '/' || 'http://' + req.headers.host !== origin) {
        res.writeHead(404); res.end(); return;
    }
    res.writeHead(200, {'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store'});
    res.end(html);
});
const sockets = new wsServer({server, path:'/ws', maxPayload:512});
server.listen(0, '127.0.0.1', () => {
    origin = 'http://127.0.0.1:' + server.address().port;
    console.log(origin);
});
sockets.on('connection', (ws, req) => {
    if (used || req.headers.origin !== origin) return ws.close();
    used = true;
    const child = spawn('./drive',['normal'],{stdio:['pipe','pipe','inherit']});
    let queue = [], ready = true;
    ws.on('message', data => {
        const line = data.toString('utf8');
        if (!/^(HELLO|ARM|CMD|DISARM)(,|$)/.test(line) || /[\r\n]/.test(line) || data.length > 240 ||
           (line.startsWith('CMD,') && !line.endsWith(',vx_mmps=0,w_mradps=0'))) {
            console.error('Unexpected fixture input'); ws.close(); return;
        }
        queue.push(line);
    });
    createInterface({input:child.stdout}).on('line', line => {
        if (line.startsWith('TICK ')) ready = true;
        if (line.startsWith('MSG ') && ws.readyState === 1) ws.send(line.slice(4));
        if (line.startsWith('OBS ') && line.split(' ').slice(4,8).some(x=>Number(x)!==0)) {
            console.error('Unexpected simulated output'); ws.close();
        }
    });
    const timer = setInterval(() => {
        if (!ready || !child.stdin.writable) return;
        ready = false;
        child.stdin.write([...queue,'!tick'].join('\n')+'\n');
        queue = [];
    },20);
    child.on('exit',()=>{clearInterval(timer); ws.close();});
    ws.on('close',()=>{clearInterval(timer);child.stdin.end();server.close();});
});
