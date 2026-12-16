"""Construct an offline-only copy of the existing control page for Chrome tests."""
from stage70 import change

PICKER = """<label>시험 종류<select id="test" autocomplete="off">
<option value="duty">기존 듀티 시험</option>
<option value="speed">속도 제어 비교 · 양쪽</option></select></label>
<div id="speedFields" hidden>
<label>속도 보정<select id="ctl" autocomplete="off">
<option value="">선택</option><option value="OFF">OFF · 기본 출력</option>
<option value="P">P · 현재 오차</option><option value="PI">PI · 현재 오차와 누적 오차</option>
</select></label>
<label>양쪽 목표 속도 (CPS)<select id="goal" autocomplete="off">
<option value="">선택</option><option>280</option><option>300</option><option>320</option>
</select></label>
</div>"""

SPEED_PLAN = """  if($('test').value==='speed'){
    const ctl=$('ctl').value, goal=$('goal').value, d=$('dir').value;
    if(!['OFF','P','PI'].includes(ctl) || !['280','300','320'].includes(goal) ||
       !['F','R'].includes(d))return null;
    const sign=d==='F'?1:-1;
    return {ctl,goal:sign*Number(goal),d,lo:70,hi:70,step:1,m:'DOWN',
            target:0,down:true,restart:false,seek:false,key:d==='F'?'W':'S',value:sign*70};
  }
  if($('test').value!=='duty')return null;"""

CONTROL_CHECK = """    if(picked.ctl){
      const dir=Math.sign(picked.goal);
      return (x.left===0 && x.right===0) ||
             (Math.sign(x.left)===dir && Math.sign(x.right)===dir);
    }"""

REPORT_CHECK = """    if(picked.ctl){
      if(x.ctl!==picked.ctl || x.goal!==picked.goal || !uint(x.updates) ||
         x.updates<lastUpdate || x.updates>7 ||
         (!x.index && x.updates) || (x.phase==='PASS' && !x.updates))
        return invalid('보정 방식, 목표 속도 또는 보고 순번이 달라.');
      lastUpdate=x.updates;
      $('compare').textContent=picked.ctl+'  /  '+picked.goal+' CPS  /  보고 '+x.updates+'회';
    }else if('ctl' in x || 'goal' in x || 'updates' in x)
      return invalid('듀티 시험에 속도 시험 기록이 섞였어.');"""

CONFIGURE = """    const speed=$('test').value==='speed';
    $('speedFields').hidden=$('comparison').hidden=!speed;
    $('ctl').disabled=$('goal').disabled=!speed;
    $('target').parentElement.hidden=$('mode').parentElement.hidden=speed;
    $('lo').closest('.row').hidden=speed;
    if(speed){
      $('dir').disabled=false;
      $('seekNote').hidden=$('seekLog').hidden=true;
      $('valueTitle').textContent='완료한 출발 듀티';
      $('stepTitle').textContent='출발 단계 요청';
      $('compare').textContent='보고 대기';
      controls();
      return;
    }
    $('stepTitle').textContent='요청 듀티';
    $('goal').value=$('ctl').value='';"""


def page70(html):
    assert 'window.sim=' in html and 'new WebSocket' not in html
    html = change(html, "connect-src 'self'", "connect-src 'none'")
    html = change(html, '</style>', '[hidden]{display:none!important}\n#compare{font-weight:700}\n</style>')
    html = html.replace('저속 듀티 시험', '저속 출력과 속도 보정').replace('SENSOR-LINK 55', 'SENSOR-LINK 70')
    html = change(html, '<fieldset id="form">', '<fieldset id="form">\n'+PICKER)
    html = change(html, '<small>요청 듀티</small>', '<small id="stepTitle">요청 듀티</small>')
    key = '<small>전환 순번</small>'
    html = change(html, key, '''<div id="comparison" hidden><small>보정 / 목표 속도 / 수신 기록</small>
<div id="compare">보고 대기</div></div>''' + key)
    html = change(html, 'function plan(){', 'function plan(){\n'+SPEED_PLAN)
    html = change(html, '  function outputMatches(x){', '  function outputMatches(x){\n'+CONTROL_CHECK)
    html = change(html, "    $('plan').textContent=", """    $('plan').textContent=$('test').value==='speed'?
      (p?p.ctl+' · 양쪽 '+p.goal+' CPS · 출발 '+signed(p.value)+' · 1초':'보정 방식과 목표 속도를 선택해 줘.'):
      """)
    html = change(html, 'let seen=0,', 'let lastUpdate=0,seen=0,')
    key = "    if(x.phase==='UNCONFIRMED'){"
    # Even if the speed echo is lost, never downgrade an unconfirmed stop.
    html = change(html, '    if(finalAt!==null && (now()-finalAt>=150',
                  REPORT_CHECK+'\n    if(finalAt!==null && (now()-finalAt>=150')
    key = "    const seek=['SEEK','SSTEP'].includes($('mode').value);"
    html = change(html, key, CONFIGURE+'\n'+key)
    key = "    send(['SELECT','LEFT','RIGHT'][p.target],"
    html = change(html, key, """    if(p.ctl){
      send('SPEED',',k='+state.ticket+',d='+p.d+',cps='+Math.abs(p.goal)+',ctl='+p.ctl);
      return;
    }
""" + key)
    return html
