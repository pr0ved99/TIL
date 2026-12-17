"""Render anchored blocks for the two PC candidates. Never edit a board project."""
from difflib import SequenceMatcher
from candidate91 import base, STM, ESP, OUT, sources, json, sys

SECTIONS={
    STM:[
        (926,932,'preview에 좌우 방향을 함께 저장하고 네 가지 조합만 해석한다.'),
        (961,965,'expected68에서 실제 오른쪽 출력 부호까지 대조한다.'),
        (1002,1015,'preview_input에서 기존 회전 검사를 위해 오른쪽 비교값의 방향만 맞춘다. 원본 센서 보고는 보존한다.'),
        (1075,1095,'reply69와 ack69가 승인한 방향을 되돌려 준다. 일반 ARM, 영점 확인, DISARM 형식은 유지한다.'),
        (1416,1451,'preview_message에서 선택 시 방향을 저장하고 양쪽 90‰ 한 단계만 허용한다.'),
        (1511,1521,'preview_intercept가 현재 회차와 다른 방향, 번호, 시험 종류를 거부한다.'),
        (1568,1575,'preview_poll에서 유지 요청과 실제 두 출력을 확인한다. 정지 경로는 기존대로 우선 처리한다.'),
    ],
    ESP:[
        (290,299,'새 시험 종류와 방향 선택 메뉴를 넣는다.'),
        (334,335,'plan에서 방향과 키를 한 쌍으로 정하고 듀티와 시간은 고정한다.'),
        (366,367,'outputMatches는 두 출력의 크기와 부호를 각각 확인한다.'),
        (390,391,'방향 응답이 다를 때 원인을 표시한다.'),
        (446,460,'준비 및 진행 중 좌우 요청을 함께 표시한다.'),
        (590,591,'소유자와 회차에 이어 좌우 방향까지 대조한다.'),
        (631,645,'완료한 좌우 듀티를 표시하고 유지 요청에 방향을 포함한다.'),
        (670,675,'양쪽 방향 시험에서는 다른 모드의 설정을 숨긴다.'),
        (717,718,'일치하는 키를 누른 경우 전용 요청을 한 번 보낸다.'),
        (1835,1842,'dp_plan_t에 방향 조합을 담는다. 0은 기존 시험이다.'),
        (3757,3769,'dp_search_valid와 방향 해석 함수가 허용한 네 방향과 고정 조건을 검사한다.'),
        (4104,4106,'dp_step에서 선택, 시작, 유지 요청에 같은 방향을 붙인다. 정지 요청은 기존 형식을 쓴다.'),
        (4198,4203,'dp_reply에서 거절과 방향 불일치를 구분하고 일치할 때만 다음 단계로 넘어간다.'),
        (4268,4276,'dp_output_matches에서 오른쪽의 실제 출력 방향을 확인한다.'),
        (4431,4443,'pv_parse에서 양쪽 방향 시험을 구분한다. 사용자가 보낸 크기나 시간은 받지 않는다.'),
        (4475,4479,'유지 요청에 포함된 방향을 해석하고 불필요한 꼬리 문자는 거부한다.'),
        (4524,4527,'pv_admit_locked에서 다른 방향으로 보낸 유지 요청을 거부한다.'),
        (4638,4639,'pv_snapshot이 현재 방향을 화면에 알려 준다.'),
    ]
}


def render():
    src=sources()
    assert base.prev.digests(src)==json.loads((OUT/'candidate_hashes.json').read_text())
    notes=['# SENSOR-LINK-91 · 수정 위치와 검증한 코드', '',
           'PC 검증 후보이며 실제 보드 소스에는 미반영이다. [동작과 시험 결과](README.md)를 먼저 확인한다. '
           '번호는 87회차까지 반영된 원본 기준이다. 파일별로 아래에서 위 순으로 배열해 앞쪽 줄 번호를 유지했다. '
           '표시한 첫 줄과 끝 줄을 모두 포함해 해당 범위만 교체한다. '
           '두 파일 모두 반영한 뒤 저장본 대조가 필요하다. 빌드와 실물 검증은 별도다.', '']
    for p,sections in SECTIONS.items():
        old=p.read_text().splitlines(keepends=True)
        new=src[p].splitlines(keepends=True)
        ops=SequenceMatcher(None,old,new,autojunk=False).get_opcodes()
        notes.extend(['## '+p.name,'','[수정 대상 원본](../../../../'+str(p.relative_to(base.c.ROOT))+')',''])
        for start,end,why in reversed(sections):
            # The original range must include every changed line within it.
            a,b=start-1,end
            first=next((j+a-i for op,i,k,j,l in ops if op=='equal' and i<=a<k),None)
            if first is None: first=next(j for op,i,k,j,l in ops if i==a)
            last=next((j+b-i for op,i,k,j,l in ops if op=='equal' and i<b<=k),None)
            if last is None: last=next(l for op,i,k,j,l in ops if k==b)
            segment=new[first:last]
            assert segment!=old[a:b],(p.name,start,end)
            old[a:b]=segment
            notes.extend([f'### {start}~{end}행','',why,'','```c',''.join(segment).removesuffix('\n'),'```',''])
        assert ''.join(old)==src[p],p.name
    (OUT/'blocks.md').write_text('\n'.join(notes))


def verify():
    expected=json.loads((OUT/'candidate_hashes.json').read_text())
    actual=base.prev.digests({p:p.read_text() for p in (STM,ESP,base.HDR,base.HEADER,base.MAIN)})
    missing=[name for name,digest in expected.items() if actual.get(name)!=digest]
    if missing:
        raise SystemExit('PC 후보와 다른 저장본 · '+', '.join(missing))
    print('두 보드 저장본과 검증한 후보 일치. 빌드와 실물은 별도.')


if __name__=='__main__':
    if sys.argv[1:]==['--saved']: verify()
    elif not sys.argv[1:]: render()
    else: raise SystemExit('usage: guide91.py [--saved]')
