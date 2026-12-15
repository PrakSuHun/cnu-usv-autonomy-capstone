// Editable 10-slide PPTX (talk within 5 minutes; slide order follows official/텀프로젝트_요구조건.md 8-2).
// Before: python3 tools/slides/prep_assets.py  (crops captures, video poster). Run with Node and the Codex artifact-tool runtime.
// python3 tools/slides/embed_video.py output/ppt-redesign/draft.pptx media/presentation.pptx
const fs=require('node:fs/promises'),path=require('node:path'),os=require('node:os');
const {pathToFileURL}=require('node:url');
const ROOT=path.resolve(__dirname,'../..'), BUILD=path.join(ROOT,'output/ppt-redesign');
const R=require('./results.json'),FONT='Apple SD Gothic Neo';
const C={navy:'#09283D',teal:'#007F85',cyan:'#64E4D4',ink:'#15364B',muted:'#537082',pale:'#E8F3F6',white:'#FFFFFF',amber:'#AF650C',line:'#BDCFD8'};
const times=[10,12,35,35,25,35,32,35,30,18];
async function main(){
 let api;try{api=await import('@oai/artifact-tool');}catch{api=await import(pathToFileURL(process.env.ARTIFACT_TOOL_PATH||path.join(os.homedir(),'.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs')).href);}
 const {Presentation,PresentationFile}=api,p=Presentation.create({slideSize:{width:1280,height:720}}),A={};
 async function asset(key,file){const b=await fs.readFile(file);A[key]=b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength);}
 for(const f of ['design/ocean-cover.png','design/ocean-content.png','trajectory_simulink.png'])await asset(f,path.join(ROOT,'media',f));
 await asset('poster',path.join(BUILD,'video-poster.jpg'));
 await asset('sfchart',path.join(ROOT,'matlab/img/TP_auto_vrx__Mission_chart.png'));
 await asset('sltop',path.join(BUILD,'sl_top.png'));
 await asset('gcsplots',path.join(BUILD,'gcs_plots.png'));
 const sh=(s,n,x,y,w,h,f,g='rect')=>s.shapes.add({name:n,geometry:g,position:{left:x,top:y,width:w,height:h},fill:f,line:{fill:'none',width:0}});
 function tx(s,t,x,y,w,h,sz=20,c=C.ink,b=false,align='left'){const o=sh(s,t.slice(0,45),x,y,w,h,'none','textbox');o.text=t;o.text.style={typeface:FONT,fontSize:`${sz}pt`,color:c,bold:b,alignment:align,verticalAlignment:'middle',autoFit:'none',wrap:'square',insets:0};return o;}
 const im=(s,k,x,y,w,h,fit='contain',alt=k)=>s.images.add({blob:A[k],contentType:k==='poster'?'image/jpeg':'image/png',alt,fit,position:{left:x,top:y,width:w,height:h}});
 const rule=(s,x,y,w,c=C.line)=>sh(s,'Divider',x,y,w,1,c);
 const arrow=(s,x,y,w=28)=>sh(s,'Flow arrow',x,y,w,15,C.teal,'rightArrow');
 function slide(n,title,sub='',dark=false){const s=p.slides.add();im(s,dark?'design/ocean-cover.png':'design/ocean-content.png',0,0,1280,720,'cover','AI-generated decorative ocean background');if(dark)sh(s,'Dark overlay',0,0,1280,720,'#061D30/90');tx(s,title,56,39,1168,65,32,dark?C.white:C.navy,true);tx(s,sub,58,108,1140,30,15,dark?'#AFCAD8':C.muted);tx(s,`${String(n).padStart(2,'0')} / ${N}`,1140,674,84,22,11,C.white,false,'right');return s;}
 function note(s,n,title,t,src){const tot=times.reduce((a,b)=>a+b,0);NOTES.push({n,title,seconds:times[n-1],text:t,src});s.speakerNotes.text=`발표 배분: ${times[n-1]}초 / 전체 ${Math.floor(tot/60)}분 ${tot%60}초 (영상 포함, 제한 5분)\n\n${t}\n\n근거: ${src}\n배경은 AI 생성 장식이며 실제 실험 화면이 아닙니다. 제목·본문·도표는 편집 가능합니다.`;}
 function table(s,vals,x,y,w,rh,widths,sz=17,total=false){const t=s.tables.add({rows:vals.length,columns:vals[0].length,left:x,top:y,width:w,height:vals.length*rh,columnWidths:widths,values:vals.map(r=>r.map(String))});t.borders.assign({fill:'#CCDDE4',width:.6});vals.forEach((r,i)=>{t.rows[i].height=rh;r.forEach((_,j)=>{const c=t.getCell(i,j);c.fill=i===0?C.navy:total&&i===vals.length-1?C.pale:i%2?'#FFFFFF':'#F1F7F9';c.text.style={typeface:FONT,fontSize:`${sz}pt`,bold:i===0||(total&&i===vals.length-1),color:i===0?C.white:C.ink,alignment:j===0||j===r.length-1?'left':'center',verticalAlignment:'middle',insets:{left:12,right:10,top:4,bottom:4}};});});return t;}
 const S=R.sl,N=10,NOTES=[];
 // 1. Cover and GitHub.
 {
 const s=p.slides.add();im(s,'design/ocean-cover.png',0,0,1280,720,'cover','AI-generated conceptual autonomous vessel');
 tx(s,'충남대학교 · 캡스톤디자인 2026-2',58,55,720,35,17,'#A8CEDB');tx(s,'USV 자율운항',56,157,720,82,49,C.white,true);tx(s,'7개 임무를 한 번에',56,250,740,76,38,C.white,true);rule(s,58,351,76,C.cyan);
 tx(s,'해양누리공원 KABOAT 종합임무',58,379,710,39,22,'#C8E3EB');tx(s,'Simulink · Stateflow · ROS 2 · Gazebo VRX · 3추진기 WAM-V',58,423,720,34,18,'#A8CEDB');tx(s,'박수훈 202001711  |  선박해양공학과',58,511,650,33,19,C.white,true);tx(s,'2026.12.16',58,549,500,27,15,'#A8CEDB');tx(s,'GitHub · 발표자료 · 녹화영상 · 소스코드 원본',58,605,520,25,14,C.cyan,true);
 const url=tx(s,R.github,58,636,940,28,15,C.white);url.text.get(R.github).link={uri:R.github,isExternal:true};url.text.get(R.github).color='#C8F8F0';tx(s,'AI 생성 콘셉트 이미지',1050,682,174,17,9,'#9CB8C7',false,'right');
 note(s,1,'USV 자율운항 — 7개 임무를 한 번에',`안녕하세요, 박수훈입니다. 3추진기 무인선이 해양누리 코스의 일곱 임무를 사람 개입 없이 한 번에 수행하게 만들었습니다. 발표자료와 영상, 소스코드는 첫 장의 GitHub 링크에 있습니다.`,'README.md; tools/slides/results.json');}
 // 2. Mission map.
 {
 const s=slide(2,'사람 개입 없이 이어지는 7개 임무','공식 월드 haeyangnuri · 선미 좌/우 + 선수 추진기');
 const rows=[['01','항로추종','적·녹 게이트 6쌍 통과'],['02','위치유지 WP1','5 m 안 · 0.1 m/s 이하 · 5초'],['03','옆걸음 도킹','지정 표식 베이 · 선수각 오차 ≤5°'],['04','탐색','빨강·초록 우현선회 / 노랑 좌현선회'],['05','위치유지 WP2','WP1과 같은 정지 조건'],['06','장애물회피','차단벽 4열 · 무접촉 · 경계 준수'],['07','종료','종료 게이트 통과']];
 rows.forEach(([n,t,d],i)=>{const y=166+i*65;tx(s,n,58,y,43,27,17,C.teal,true);tx(s,t,112,y-1,430,29,20,C.navy,true);tx(s,d,112,y+29,440,25,15,C.muted);});im(s,'trajectory_simulink.png',575,150,634,524,'contain','Simulink 폐루프 주행(v2)의 항적 — 시뮬레이터 위치 기록');
 note(s,2,'7개 임무',`항로추종, 위치유지, 옆걸음 도킹, 부표 탐색, 두 번째 위치유지, 장애물회피, 종료 순서입니다. 구간을 끊지 않고 처음부터 끝까지 한 번에 돕니다. 오른쪽은 실제 주행 항적입니다.`,'official/텀프로젝트_요구조건.md §3; media/trajectory_simulink.png (녹화 회차 v2 의 시뮬레이터 위치 기록, tools/plot_haeyang.py)');}
 // 3. Continuous run video. embed_video.py converts the poster to native video.
 {
 const s=slide(3,'Simulink 가 배를 몰아 7개 임무 연속 완주',`원본 전체를 ${S.video_speed}배속으로 재생 · 약 ${S.video_s}초 · 구간 편집 없음 · 왼쪽 가제보 / 오른쪽 MATLAB GCS`,true);im(s,'poster',56,157,914,514,'contain','VIDEO_POSTER');
 tx(s,`${S.rep.t_done}`,1003,172,220,62,36,C.cyan,true);tx(s,'임무 시간 [s]',1004,236,220,30,16,'#CFDEE6');tx(s,`${S.rep.contacts}건`,1003,292,220,62,36,C.white,true);tx(s,'선체–물체 접촉',1004,356,220,30,16,'#CFDEE6');tx(s,'6 / 6',1003,412,220,62,36,C.white,true);tx(s,'게이트 통과',1004,476,220,30,16,'#CFDEE6');tx(s,'3 / 3',1003,532,220,62,36,C.white,true);tx(s,'부표 규정 방향 선회',1004,596,220,30,16,'#CFDEE6');tx(s,'화면 클릭 → 재생',1004,644,220,28,14,C.cyan,true);
 note(s,3,'연속 완주 영상',`[영상을 클릭해 재생합니다. ${S.video_speed}배속, 약 ${S.video_s}초.] 왼쪽은 Docker 안의 가제보, 오른쪽은 Mac의 MATLAB GCS입니다. 게이트 여섯 쌍을 지나 WP1에서 멈추고, 표식을 확인한 뒤 옆걸음으로 도킹합니다. 부표 세 개를 규정 방향으로 돌고, WP2에서 멈춘 다음 장애물 구간을 지나 종료 게이트를 통과합니다. 임무 시간 ${S.rep.t_done}초, 접촉은 ${S.rep.contacts}건이고 시뮬레이터 기록으로 판정했습니다.`,'media/demo_simulink.mp4 (원본), media/demo_simulink_'+S.video_speed+'x.mp4; output/sl_v2_status.csv');}
 // 4. Development environment: Mac + Docker + MATLAB.
 {
 const s=slide(4,'Mac 에서 Docker 와 MATLAB 을 엮어 돌렸다','수업 환경은 Windows + WSL (MATLAB · ROS 2 가 같은 PC) · 내 환경은 Apple Silicon Mac');
 sh(s,'Mac box',56,158,474,236,C.navy);tx(s,'Mac  (macOS · Apple Silicon)',76,172,440,32,20,C.white,true);tx(s,'MATLAB R2026b',76,214,440,30,19,C.cyan,true);tx(s,'Simulink · Stateflow\n→ 판단 · 유도 · 제어 · 추력배분',76,252,440,56,17,C.white);tx(s,'MATLAB GCS\n→ 위성지도 · 실시간 그래프',76,318,440,56,17,C.white);
 tx(s,'TCP 7777',540,186,200,36,24,C.teal,true,'center');tx(s,'← 측위 · 인지 요약',540,238,200,30,16,C.navy,true,'center');tx(s,'추력 3개 · 모드 →',540,276,200,30,16,C.navy,true,'center');tx(s,'JSON 한 줄 · 20 Hz',540,322,200,28,15,C.muted,false,'center');
 sh(s,'Docker box',750,158,474,236,C.teal);tx(s,'Docker 컨테이너  (Ubuntu 22.04)',770,172,440,32,20,C.white,true);tx(s,'Gazebo Garden + VRX',770,214,440,30,19,'#C8F8F0',true);tx(s,'선체 · 유체력 · 센서 · 접촉 판정',770,252,440,28,17,C.white);tx(s,'ROS 2 Humble: 측위 · 가상 센서 · 인지 요약\ntcp_bridge_node: 값 전달만 (제어 없음)',770,304,445,60,17,C.white);
 rule(s,56,416,1168);
 [['왜 TCP 인가','ROS 2(DDS)가 Mac ↔ 컨테이너 가상 네트워크를 넘지 못함. 디스커버리 서버 · 유니캐스트 피어도 실패'],['무엇을 바꿨나','제출 모델의 통신 상자 3개(Perception · Navigation · Thrusters) 속만 TCP 로 — 판단 · 유도 · 제어는 그대로'],['시간 맞추기','Simulink 가 스텝마다 가제보 시뮬레이션 시간을 기다림 → 실시간보다 느려져도 제어 주기 20 Hz 유지'],['실행','bash scripts/sl_cycle.sh <태그> gui  → 기동 · 폐루프 · 판정을 한 번에 (실행법 · 파일별 기능은 README)']].forEach(([a,b],i)=>{const y=434+i*56;tx(s,a,56,y,190,34,19,C.navy,true);tx(s,b,250,y+2,974,34,16,i===3?C.teal:C.ink,i===3);});
 note(s,4,'개발 환경 — Mac + Docker + MATLAB',`수업 환경은 Windows와 WSL인데 저는 Mac입니다. 그래서 가제보와 ROS 2는 Docker 컨테이너에서, MATLAB은 Mac에서 돌렸습니다. 그런데 ROS 2 통신이 Mac과 컨테이너 사이를 넘지 못해서, 제출 모델에서 통신 상자 세 개의 속만 TCP로 바꾼 복사본으로 붙였습니다. Stateflow와 유도, 제어 블록은 그대로이고, 컨테이너의 중계 노드는 값만 전달합니다.`,'matlab/README.md; matlab/build_tp_tcp.m; ros2_ws/src/usv_mission/usv_mission/tcp_bridge_node.py; scripts/sl_cycle.sh');}
 // 5. From course material to autonomy.
 {
 const s=slide(5,'수업자료에서 출발해 자율운항을 얹었다','교수님 저장소(official/)의 무엇을 그대로 쓰고, 무엇을 새로 만들었나');
 table(s,[['수업자료 (교수님 저장소)','그대로 쓴 것','새로 구현한 것'],['월드 TP_haeyang · 배 make_wamv_term.sh','해양누리 월드 · 3추진기 WAM-V','run_all.sh · Docker 실행 환경 · 반복 측정 스크립트'],['수동조종 모델 TP_manual_vrx','Navigation · Thrusters · GCS · Logging 블록','조종 버튼 자리에 Perception · Mission · Guidance · Control'],['추력배분식 · alloc_prm','배분식과 추력 한계','전진 PI+FF · 선수각 P · 횡 P+FF 제어기'],['위성지도 GCS  TP_gcs.m','지도 · 항적 · 선수방향 · 그래프 4개','모드 글자(= Stateflow 상태) · 명령값 점선 겹침'],['인지 예제 tp_percep.py (시작점)','코드는 가져오지 않음','가상 센서 · 표식 투표 · 인지 요약 노드 · VFH 회피(9주차)'],['실행 환경  Windows + WSL','—','Mac + Docker TCP 중계 하네스 · 판정 · 녹화 도구']],56,156,1168,62,[330,330,508],15);
 tx(s,'수업자료는 "버튼으로 모는 배"까지 — 판단 · 유도 · 제어 · 인지 요약 · 검증 도구를 더해 자율운항으로',56,612,1168,36,19,C.teal,true);
 note(s,5,'수업자료 → 구현',`교수님 자료에서 월드와 배, 수동조종 모델의 Navigation, Thrusters, GCS 블록, 추력배분식은 그대로 썼습니다. 조종 버튼이 있던 자리에 Perception, Stateflow 미션 차트, Guidance, Control을 새로 넣었고, 인지 노드와 Mac용 하네스, 판정 도구를 만들었습니다.`,'matlab/build_tp_auto.m 머리말; matlab/setup.m; official/60-텀프로젝트/TP_manual/build_tp_manual.m; ros2_ws/src/usv_mission/usv_mission/avoid.py');}
 // 6. Simulink structure: top level capture + what each block does (guidance -> control -> allocation).
 {
 const s=slide(6,'Simulink 구조 — 유도 → 제어 → 추력배분','TP_auto_vrx.slx · 생성 스크립트 matlab/build_tp_auto.m · 20 Hz 고정 스텝 · 신호는 왼쪽에서 오른쪽으로');
 sh(s,'Top capture bg',56,148,1168,244,'#FFFFFF');im(s,'sltop',60,150,1160,240,'contain','TP_auto_vrx 최상위 모델 캡처');
 table(s,[['블록','내보내는 신호','하는 일'],['Navigation','x_n · y_n · psi · u · v · r','GPS · IMU → NED 위치 · 속도 (교수님 블록)'],['Perception','front_min · avoid_rel · avoid_clear · bay','파이썬 인지 요약을 받는 자리'],['Mission  (Stateflow)','mode  (1 ~ 12)','구간 판단 — done 을 받으면 다음 상태로'],['Guidance','u_d · v_d · psi_d · done','mode 별 유도: LOS · 3자유도 정지 · 옆걸음 · 궤도 접선 선회 · VFH 회피'],['Control','X · Y · N','전진 항력 FF + PI / 선수각 P → 선회율 FF + P / 횡속도 FF + P'],['Allocation → Thrusters','FL · FR · FB','F_B = Y,  F_L,R = X/2 ± (N − l₃F_B)/2b · 한계 ±500 / ±250 N (교수님 배분식)']],56,402,1168,30,[230,330,608],14);
 tx(s,`옆걸음 도킹:  선수각 오차 최대 ${S.rep.dock_herr_max}° (≤ 5°) · |u| ≤ ${S.rep.dock_u_max} m/s (≤ 0.25) · |v| > 0.3 m/s ${S.rep.v_fast_s.toFixed(0)}초 (≥ 2초)`,56,640,1000,28,16,C.teal,true);
 note(s,6,'Simulink 구조',`최상위 모델입니다. Navigation이 위치와 속도를, Perception이 인지 요약을 내면 Mission이 mode를 정합니다. Guidance가 속도와 선수각 명령 u_d, v_d, psi_d를 만들고, Control이 힘 X, Y, N으로, Allocation이 세 추진기 추력으로 바꿉니다. 전진은 항력 피드포워드와 PI, 선회는 선수각 P 뒤에 선회율 제어, 횡이동은 선수 추진기가 맡습니다.`,'matlab/img/TP_auto_vrx.png; matlab/build_tp_auto.m (Ctrl, Alloc); matlab/setup.m ctrl_prm; matlab/guide_fcn.m; output/sl_v2_status.csv');}
 // 7. Stateflow chart with state start times from the recorded run + Python perception boundary.
 {
 const s=slide(7,'판단은 Stateflow 차트 하나 · 파이썬은 인지까지만','12 상태 · 전이 조건은 전부 [done == 현재 mode] — Guidance 가 구간 완료를 알리면 다음 상태로');
 sh(s,'Chart bg',56,150,606,300,'#FFF6E3');im(s,'sfchart',60,153,598,294,'contain','Stateflow 12 상태 미션 차트 (TP_auto_vrx/Mission)');
 tx(s,'파이썬 (ROS 2 Humble) — 인지만',56,464,606,32,20,C.navy,true);
 [['측위','localization_node → /usv/odom'],['가상 센서','virtual_sensors_node → /usv/scan · /usv/placards'],['인지 요약','percep_bridge_node → /usv/percep/* (거리 · 방향 · 베이 번호)'],['제어 없음','autonomy:=false — 파이썬 판단 · 제어 노드를 띄우지 않음'],['한계','LiDAR · 카메라 검출은 월드 기하로 합성한 가상 센서']].forEach(([a,b],i)=>{const y=502+i*33;tx(s,a,56,y,110,28,15,i===4?C.amber:C.teal,true);tx(s,b,170,y,492,28,14);});
 const cond={GATES:'게이트 6쌍 통과',WP1:'5 m 안 · 0.1 m/s 이하 8초',DOCK_LOOK:'지정 표식 베이 확정',DOCK_ALIGN:'선수각 정렬',DOCK_SWAY:'옆걸음으로 베이 진입',DOCKED:'베이 안 정지 유지',DOCK_EXIT:'베이 밖으로 이탈',SEARCH:'부표 3개 규정 방향 1회전',WP2:'WP1 과 같은 정지 조건',OBS:'경유점 8개 통과',GOAL:'종료 게이트 선 통과',DONE:'추력 0 · 모델 정지'};
 table(s,[['상태 (mode)','시작 [s]','다음 상태로 가는 조건'],...Object.keys(cond).map((k,i)=>[`${i+1}  ${k}`,S.rep.seg[k].toFixed(0),cond[k]])],684,150,540,38.5,[190,90,260],14);
 tx(s,'시작 시각 = 영상의 주행 기록',684,654,300,20,12,C.muted);
 note(s,7,'Stateflow 차트 · 파이썬 인지',`판단은 Stateflow 차트 하나, 열두 상태입니다. Guidance가 구간이 끝났다고 done으로 알리면 다음 상태로 넘어가고, 표의 시각은 방금 영상의 기록입니다. 파이썬은 인지까지만 합니다. 거리와 방향, 베이 번호만 넘기고 제어 노드는 띄우지 않습니다. LiDAR와 카메라 검출은 월드 기하로 합성한 가상 센서라는 한계가 있습니다.`,'matlab/img/TP_auto_vrx__Mission_chart.png; output/sl_v2_status.csv seg_times; ros2_ws/src/usv_mission/usv_mission/{localization,virtual_sensors,percep_bridge}_node.py; launch/haeyang_bringup.launch.py (autonomy:=false)');}
 // 8. Real-time plots with RMS numbers + repeat results.
 {
 const s=slide(8,'실시간 플롯 4개와 반복 결과','MATLAB GCS 가 주행 중 1초마다 갱신 · 실선 = 측위 값 · 점선 = Guidance 명령 · 판정은 시뮬레이터 기록');
 sh(s,'Plot bg',56,150,470,520,'#FFFFFF');im(s,'gcsplots',60,153,462,514,'contain','MATLAB GCS 그래프 (주행 중 캡처): 선수각 · 속도 · 위치 · 추력, 점선은 명령');
 table(s,[['플롯','겹쳐 그린 것','RMS','기준'],['D4 헤딩 (정상상태)','ψ_cmd  vs  ψ',`${S.rms.psi_ss.toFixed(2)}°`,'≤ 5°'],['D5 전진속도','u_cmd  vs  u',`${S.rms.u.toFixed(3)} m/s`,'≤ 0.2 m/s'],['D6 횡속도 (옆걸음)','v_cmd  vs  v',`${S.rms.v_sway.toFixed(3)} m/s`,'≤ 0.15 m/s'],['D7 위치 (위치유지)','x_cmd·y_cmd  vs  x·y',`${S.rms.pos1.toFixed(2)} / ${S.rms.pos2.toFixed(2)} m`,'≤ 1.0 m']],548,150,676,40,[186,210,150,130],15);
 tx(s,`주행 중 20 Hz 기록 → tools/rms_check.py · 정상상태 = 명령이 3초간 5° 안 (전 구간 ${S.rms.psi_all.toFixed(1)}°)`,548,372,676,22,13,C.muted);
 tx(s,`${S.ok} / ${S.n}`,548,410,150,56,34,C.teal,true);tx(s,`고친 뒤 ${S.n}회 주행 모두 전 항목 통과\n${S.time_mean.toFixed(1)} ± ${S.time_std.toFixed(1)} s · 접촉 0 · 경계 이탈 없음`,700,412,524,54,17,C.navy,true);
 table(s,[['구현','통과','임무 시간 [s]','접촉','부표 최근접 [m]'],['ROS 2 단독 기준 구현','5 / 5','506.0 ± 0.6','0','3.13 ~ 3.18'],['Simulink — 고치기 전','5 / 5','515.3 ± 1.0','0','3.01 ~ 3.09'],['Simulink — 접선 진입 (최종)',`${S.ok} / ${S.n}`,`${S.time_mean.toFixed(1)} ± ${S.time_std.toFixed(1)}`,'0',`${S.buoy_lo.toFixed(2)} ~ ${S.buoy_hi.toFixed(2)}`]],548,476,676,34,[240,76,140,64,156],14);
 tx(s,`위치유지 참값 기준 연속 ${S.hold_min.toFixed(1)} s 이상 (기준 5 s) · 제한 7분 30초는 초과`,548,632,676,22,13,C.muted);
 note(s,8,'실시간 플롯 · 반복 결과',`GCS 그래프에 명령을 점선으로 겹쳐 주행 중에 그렸습니다. RMS는 헤딩 정상상태 ${S.rms.psi_ss.toFixed(1)}도, 전진속도 ${S.rms.u.toFixed(2)}, 옆걸음 횡속도 ${S.rms.v_sway.toFixed(2)} 미터 매 초, 위치유지 ${Math.max(S.rms.pos1,S.rms.pos2).toFixed(1)}미터로 ${S.rms_pass?'네 기준을 모두 채웠습니다':'기준을 넘긴 항목이 있습니다'}. 고친 뒤 ${S.n}번 돌려 ${S.ok}번 전 항목을 통과했고 접촉은 없었습니다. 제한시간 7분 30초는 넘겼습니다.`,'matlab/TP_mode_label.m; tools/rms_check.py; output/sl_v2_cmd.csv; docs/repeat_table.md; tools/slides/sl_results.py');}
 // 9. Failures and how the numbers were raised.
 {
 const s=slide(9,'실패에서 수치를 끌어올린 과정','판정 근거: 시뮬레이터 위치 기록 + Gazebo /vrx/contacts — 자체 로그의 "성공" 은 믿지 않았다');
 table(s,[['기록에서 본 증상','원인','고친 것','결과'],['"정지 성공" 인데 부표 접촉 4초 · 15초','정지점 여유 0.05 m (선수 돌출 2.45 m)','정지점 3 → 4 m','위치유지 접촉 0'],['옆걸음 중 선수각이 89.8° 틀어짐','선미 추진기 벡터링의 과도 응답','선수 추진기 단독 횡추력','오차 최대 '+S.rep.dock_herr_max+'° (기준 5°)'],['Simulink 첫 완주: WP2 접촉 · 유지 3~4초','PI 게인을 절반으로 옮김 (한 쪽 ↔ 합력)','게인 보정 · 유지 6 → 8초','참값 기준 유지 '+S.hold_min.toFixed(1)+'초 이상'],['"무접촉" 5회가 모두 부표 3.0~3.1 m, 6회째에 접촉','궤도에 정면 진입 후 90° 급선회 (한계 2.95 m)','궤도 접선 진입','최근접 '+S.buoy_min.toFixed(1)+' m 로 확대'],['인지 값이 안 와 도킹장에 접촉 · 미완주','안 죽은 보조 노드 120개 → DDS 발견 실패','정리 스크립트 · 수신 확인 뒤 출발','이후 시작 실패 0']],56,152,1168,66,[360,320,258,230],15);
 tx(s,'배운 것',56,566,150,34,20,C.navy,true);tx(s,'성공은 시뮬레이터 기록으로 판정하고, "무접촉" 도 여유 거리를 재서 확인한다',210,566,1014,34,19,C.teal,true);tx(s,'남은 검증',56,612,150,34,20,C.navy,true);tx(s,'실제 LiDAR · 카메라 / 바람 · 파랑 외란 / ROS 2 블록 직접 연동 (Windows + WSL)',210,612,1014,34,18,C.amber,true);
 note(s,9,'실패와 대책',`수치는 실패 기록에서 올렸습니다. 자체 로그는 성공인데 접촉 토픽에 접촉이 찍혀 정지점을 옮겼고, 옆걸음은 선수 추진기 단독으로 바꿨습니다. 무접촉이던 주행도 다시 보니 부표에 3미터까지 붙어 있어서, 궤도에 접선으로 진입하게 고쳐 ${S.buoy_min.toFixed(1)}미터로 벌렸습니다.`,'docs/report.md §6; docs/agent_log.md §2; output/sl_v1_status.csv (접촉 1), output/sl_f*_status.csv');}
 // 10. Self-assessment (last slide).
 {
 const s=slide(10,'채점표 · 자기평가','요구조건 A~E 100점 기준 · 2026-12-16 갱신');tx(s,`${S.score.total} / 100`,957,40,260,65,35,C.teal,true,'right');
 const rows=[['항목','배점','평가','근거'],['A1 항로추종',6,6,'게이트 6/6 통과'],['A2 위치유지 WP1',4,4,`반경 5 m 진입 · 참값 속력 기준 ${S.rows[0][2].toFixed(1)}초 연속 정지`],['A3 위치유지 WP2',4,4,`반경 5 m 진입 · 참값 속력 기준 ${S.rows[0][3].toFixed(1)}초 연속 정지`],['A4 도킹',8,8,'지정 표식(초록 원) 베이 선택 일치 · 베이 안 진입 · 정지'],['A5 탐색 3색 선회',9,9,'빨강·초록 우현선회, 노랑 좌현선회 각 1회전'],['A6 장애물회피',9,9,'무접촉 통과 · 경계 이탈 없음'],['B 완주 · 방식',20,S.score.B,S.score.B_why],['C Stateflow·Simulink·추진기',14,S.score.C,`Simulink 폐루프 완주 ${S.ok}/${S.n} (TCP 중계) / ROS 2 블록 직접 연동 미검증`],['D GCS·실시간 플롯',16,S.score.D,'위성지도 · 선수방향 · 모드 · 명령 겹침 플롯 / u·v 는 한 축'],['E 저장소·재현·발표',10,S.score.E,'실행 스크립트 · README · 영상 · 발표 / 채점자 PC 재현은 미확인'],['합계',100,S.score.total,'가산점 F 미시도 · 교수님 최종 평가와 별도']];table(s,rows,56,154,1168,38.5,[335,85,85,663],16,true);tx(s,'가상 센서 입력과 Simulink ROS 2 블록 직접 연동 미검증을 반영해 판단해 주시기 바랍니다.',56,632,1168,33,17,C.muted);
 note(s,10,'채점표 · 자기평가',`자기평가는 ${S.score.total}점입니다. 제한시간 7분 30초 초과, ROS 2 블록 직접 연동 미검증, 채점자 PC 재현 미확인만큼 뺐습니다. 감사합니다.`,'official/텀프로젝트_요구조건.md §4; tools/slides/results.json');}
 await fs.mkdir(BUILD,{recursive:true});
 for(const [i,s]of p.slides.items.entries()){const b=await p.export({slide:s,format:'png',scale:1.5});await fs.writeFile(path.join(BUILD,`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await b.arrayBuffer()));}
 const out=process.argv[2]?path.resolve(process.argv[2]):path.join(BUILD,'draft.pptx');await(await PresentationFile.exportPptx(p)).save(out);await fs.writeFile(path.join(BUILD,'timing.json'),JSON.stringify({slideSeconds:times,totalSeconds:times.reduce((a,b)=>a+b,0)},null,2));await fs.writeFile(path.join(BUILD,'notes.json'),JSON.stringify(NOTES,null,1));console.log(`Wrote ${out}; ${N} slides; ${times.reduce((a,b)=>a+b,0)} seconds.`);
}
main().catch(e=>{console.error(e);process.exitCode=1;});
