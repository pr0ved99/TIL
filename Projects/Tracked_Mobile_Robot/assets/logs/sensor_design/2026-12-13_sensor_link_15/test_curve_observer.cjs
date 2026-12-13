const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const script=fs.readFileSync(process.argv[2],'utf8');
const js=script.slice(script.indexOf('function watch('),script.indexOf("await rpc('Page.addScriptToEvaluateOnNewDocument'"));
const recorded=[], on={};
const win={}; win.top=win;
const ctx=vm.createContext({location:{origin:'http://localhost',pathname:'/'},window:win,
 console:{info:(id,kind,at)=>recorded.push([id,kind,at])},performance:{timeOrigin:1000},
 document:{querySelector:()=>true,hasFocus:()=>true,hidden:false},
 addEventListener:(name,f,opts)=>{assert(opts.once||opts.passive);on[name]=f;}});
vm.runInContext(js+'\nwatch("http://localhost");',ctx);
on.DOMContentLoaded({timeStamp:1});
const emit=(kind,timeStamp,extra={})=>on[kind]({timeStamp,isTrusted:true,code:'KeyE',...extra});
emit('keydown',2,{code:'KeyW'});emit('keydown',3,{isTrusted:false});
emit('keydown',4,{repeat:true});emit('keydown',5,{ctrlKey:true});
emit('keydown',6,{target:{tagName:'INPUT'}});
emit('keydown',10);emit('keydown',670,{repeat:true});emit('keyup',2020);
emit('keydown',2050);emit('blur',2090);
assert.deepEqual(recorded.map(x=>x[1]),['ready','press','repeat','release','press','blur']);
assert.equal(recorded[3][2]-recorded[1][2],2010);
console.log('PASS isolated observer, simulated E, filtering and focus loss');
