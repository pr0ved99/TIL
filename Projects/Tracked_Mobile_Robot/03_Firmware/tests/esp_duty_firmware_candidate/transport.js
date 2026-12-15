// The ESP serves this page on its own origin. No automatic reconnection.
function connectPreview(){
  const ws=new WebSocket((location.protocol==='https:'?'wss:':'ws:')+'//'+location.host+'/ws');
  let timer=null,lastState=performance.now();
  mount({
    now:()=>performance.now(),
    send(text){
      if(ws.readyState!==WebSocket.OPEN || ws.bufferedAmount>0){
        ws.close();
        throw Error('연결 지연');
      }
      ws.send(text);
    },
    bind(receive,tick,lost){
      let ended=false;
      function disconnect(){
        if(ended)return;
        ended=true;
        clearInterval(timer);
        lost();
        ws.close();
      }
      ws.onopen=()=>{if(!ended)ws.send('HELLO')};
      ws.onmessage=e=>{
        if(ended)return;
        let x;
        try{x=JSON.parse(e.data)}catch{disconnect();return}
        if(!x || typeof x!=='object'){disconnect();return}
        // Legacy telemetry is still published for observers.
        if(x.kind==='pv_state')lastState=performance.now();
        else if(x.kind!=='pv_ack')return;
        receive(x);
      };
      ws.onclose=ws.onerror=disconnect;
      window.addEventListener('offline',disconnect);
      window.addEventListener('pagehide',disconnect);
      timer=setInterval(()=>{
        tick();
        if(performance.now()-lastState>=2000)disconnect();
      },25);
    }
  });
}
connectPreview();
