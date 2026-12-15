// The simulated tab validates progress independently from the UART parser.
let seen=0;
function abortHint(x){
  if(x.reason==='model_guard')return '정지 전제 위반 · 모의 시험 중단';
  const side=['','왼쪽','오른쪽','양쪽'][x.sides];
  const issue={no_start:'출발 실패',stopped:'회전 멈춤',reverse:'역방향',motion_unknown:'회전 미확인'}[x.reason];
  return side && issue ? side+' '+issue+' · 모의 엔코더' : '해제 승인과 새 정지 표본을 확인했어.';
}
function total(p){
  const n=1+(p.hi-p.lo)/p.step;
  return p.m==='RESTART'?2*n:n+1;
}
function deadline(){
  const n=1+(picked.hi-picked.lo)/picked.step;
  return 2000+1000*n+(picked.m==='RESTART'?400*(n-1):0);
}
function progress(x){
  if(!uint(x.index) || !Number.isInteger(x.level))return false;
  const count=total(picked);
  if(x.index<seen || x.index>seen+1 || x.index>count)return false;
  const rest=picked.m==='RESTART';
  const i=rest?Math.floor((x.index-1)/2):x.index-1;
  const magnitude=picked.m==='DOWN'?picked.hi-i*picked.step:picked.lo+i*picked.step;
  const value=(!x.index || x.index===count || (rest && x.index%2===0))?0:
              (picked.d==='F'?1:-1)*magnitude;
  if(value!==x.level || (x.phase==='PASS' && x.index!==count))return false;
  if(x.index>seen){
    seen=x.index;
    $('next').textContent=value?signed(value):'0‰';
    $('counter').textContent=seen+' / '+count;
  }
  return true;
}
