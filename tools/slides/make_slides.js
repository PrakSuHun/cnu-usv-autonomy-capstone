// Editable 10-slide PPTX (talk within 5 minutes; slide order follows official/텀프로젝트_요구조건.md 8-2).
// Before: python3 tools/slides/prep_assets.py  (crops captures, video poster). Run with Node and the Codex artifact-tool runtime.
// python3 tools/slides/embed_video.py output/ppt-redesign/draft.pptx output/ppt-redesign/presentation_generated.pptx
// (media/presentation.pptx is the hand-designed final deck now — do not overwrite it with this generator's output.)
const fs=require('node:fs/promises'),path=require('node:path'),os=require('node:os');
const {pathToFileURL}=require('node:url');
const ROOT=path.resolve(__dirname,'../..'), BUILD=path.join(ROOT,'output/ppt-redesign');
const R=require('./results.json'),FONT='Malgun Gothic';   // 맑은 고딕: 발표 PC(Windows) 기본 글꼴, Mac PowerPoint 에도 내장
const C={navy:'#09283D',teal:'#007F85',cyan:'#64E4D4',ink:'#15364B',muted:'#537082',pale:'#E8F3F6',white:'#FFFFFF',amber:'#AF650C',line:'#BDCFD8'};
const times=[8,38,30,30,30,35,32,30,22,15];
async function main(){
 let api;try{api=await import('@oai/artifact-tool');}catch{api=await import(pathToFileURL(process.env.ARTIFACT_TOOL_PATH||path.join(os.homedir(),'.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs')).href);}
 const {Presentation,PresentationFile}=api,p=Presentation.create({slideSize:{width:1280,height:720}}),A={};
 async function asset(key,file){const b=await fs.readFile(file);A[key]=b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength);}
 for(const f of ['design/ocean-cover.png','design/ocean-content.png','trajectory_simulink.png'])await asset(f,path.join(ROOT,'media',f));
 await asset('poster',path.join(BUILD,'video-poster.jpg'));
 for(const [k,n] of [['subG','Guidance'],['subC','Control'],['subA','Allocation']])await asset(k,path.join(ROOT,`matlab/img/TP_auto_vrx__${n}.png`));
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
 const card=(s,x,y,w,h,f='#FFFFFF')=>sh(s,'Card',x,y,w,h,f,'roundRect');
 function stat(s,x,y,w,big,label,sub,col=C.teal){tx(s,big,x,y,w,56,36,col,true);tx(s,label,x,y+58,w,26,16,C.navy,true);if(sub)tx(s,sub,x,y+86,w,22,13,C.muted);}
 const S=R.sl,N=10,NOTES=[];
 // 1. Cover and GitHub.
 {
 const s=p.slides.add();im(s,'design/ocean-cover.png',0,0,1280,720,'cover','AI-generated conceptual autonomous vessel');
 tx(s,'충남대학교 · 캡스톤디자인 2026-2',58,55,720,35,17,'#A8CEDB');tx(s,'USV 자율운항',56,157,720,82,49,C.white,true);tx(s,'7개 임무 연속 수행',56,250,740,76,38,C.white,true);rule(s,58,351,76,C.cyan);
 tx(s,'해양누리공원 KABOAT 종합임무',58,379,710,39,22,'#C8E3EB');tx(s,'Simulink · Stateflow · ROS 2 · Gazebo VRX · 3추진기 WAM-V',58,423,720,34,18,'#A8CEDB');tx(s,'박수훈 202001711  |  선박해양공학과',58,511,650,33,19,C.white,true);tx(s,'2026.12.16',58,549,500,27,15,'#A8CEDB');tx(s,'GitHub · 발표자료 · 녹화영상 · 소스코드 원본',58,605,520,25,14,C.cyan,true);
 const url=tx(s,R.github,58,636,940,28,15,C.white);url.text.get(R.github).link={uri:R.github,isExternal:true};url.text.get(R.github).color='#C8F8F0';tx(s,'AI 생성 콘셉트 이미지',1050,682,174,17,9,'#9CB8C7',false,'right');
 note(s,1,'USV 자율운항 — 7개 임무 연속 수행',`안녕하세요, 박수훈입니다. 3추진기 무인선이 해양누리 코스의 일곱 임무를 사람 개입 없이 연속으로 수행하게 만들었습니다. 발표자료와 영상, 소스코드는 첫 장의 GitHub 링크에 있습니다.`,'README.md; tools/slides/results.json');}
 // 2. Continuous run video. embed_video.py converts the poster to native video.
 {
 const s=slide(2,'Simulink 폐루프 주행 — 7개 임무 연속 완주',`${S.video_speed}배속 · 약 ${S.video_s}초 · 편집 없음 · 좌 가제보 / 우 MATLAB GCS · 가제보 화면 갱신 지연 구간은 영상에 표시`,true);im(s,'poster',56,157,914,514,'contain','VIDEO_POSTER');
 tx(s,`${S.rep.t_done}`,1003,172,220,62,36,C.cyan,true);tx(s,'임무 시간 [s]',1004,236,220,30,16,'#CFDEE6');tx(s,`${S.rep.contacts}건`,1003,292,220,62,36,C.white,true);tx(s,'선체–물체 접촉',1004,356,220,30,16,'#CFDEE6');tx(s,'6 / 6',1003,412,220,62,36,C.white,true);tx(s,'게이트 통과',1004,476,220,30,16,'#CFDEE6');tx(s,'3 / 3',1003,532,220,62,36,C.white,true);tx(s,'부표 규정 방향 선회',1004,596,220,30,16,'#CFDEE6');tx(s,'화면 클릭 → 재생',1004,644,220,28,14,C.cyan,true);
 note(s,2,'연속 완주 영상',`[영상을 클릭해 재생합니다. ${S.video_speed}배속, 약 ${S.video_s}초.] 왼쪽은 Docker 안의 가제보, 오른쪽은 Mac의 MATLAB GCS입니다. 게이트 여섯 쌍을 지나 WP1에서 멈추고, 표식을 확인한 뒤 옆걸음으로 도킹합니다. 부표 세 개를 규정 방향으로 돌고, WP2에서 멈춘 다음 장애물 구간을 지나 종료 게이트를 통과합니다. 임무 시간 ${S.rep.t_done}초, 접촉은 ${S.rep.contacts}건이고 시뮬레이터 기록으로 판정했습니다. 가제보 화면은 소프트웨어 렌더링이라 몇 구간에서 갱신이 늦습니다. 그때도 시뮬레이션과 제어는 계속 진행되고, 해당 구간은 영상에 표시했습니다.`,'media/demo_simulink.mp4 (원본), media/demo_simulink_'+S.video_speed+'x.mp4; output/sl_'+S.rec_tag+'_status.csv');}
 // 3. Simulink top level: the capture, then the signal chain drawn large with the signal names on the arrows.
 {
 const s=slide(3,'Simulink 구조 ① 최상위 모델','TP_auto_vrx.slx · 20 Hz 고정 스텝 · 생성 스크립트 matlab/build_tp_auto.m');
 card(s,56,150,1168,248);im(s,'sltop',66,156,1148,236,'contain','TP_auto_vrx 최상위 모델 캡처');
 const chain=[['Mission','Stateflow',C.teal],['Guidance','유도',C.navy],['Control','제어',C.navy],['Allocation','추력배분',C.navy],['Thrusters','추진기 3개',C.muted]],sig=['mode','u_d · v_d · psi_d','X · Y · N','FL · FR · FB'];
 chain.forEach(([a,b,c],i)=>{const x=56+i*249.5;card(s,x,446,170,70,c);tx(s,a,x,452,170,32,19,C.white,true,'center');tx(s,b,x,484,170,24,13,'#CFE6EC',false,'center');if(i<4){arrow(s,x+196,472,28);tx(s,sig[i],x+100,414,220,26,15,C.teal,true,'center');}});
 [['Navigation','x_n · y_n · psi · u · v · r'],['Perception','front_min · avoid_rel · avoid_clear · bay'],['되먹임','done → Mission']].forEach(([a,b],i)=>{const x=[56,412,920][i];card(s,x,556,118,34,C.pale);tx(s,a,x,559,118,28,14,C.navy,true,'center');tx(s,b,x+130,559,380,28,15,C.ink);});
 tx(s,'Navigation · Perception 출력 → Guidance · Control 입력 (Goto/From 태그)',56,606,900,24,13,C.muted);
 note(s,3,'Simulink 구조 ① 최상위 모델',`최상위 모델입니다. Navigation이 위치 x_n, y_n, 선수각 psi와 속도 u, v, r을 내고, Perception이 front_min, avoid_rel, avoid_clear, bay를 받습니다. Mission이 mode를 정하면 Guidance가 u_d, v_d, psi_d를 만들고, Control이 X, Y, N으로, Allocation이 FL, FR, FB로 바꿔 Thrusters로 보냅니다. done은 Guidance에서 Mission으로 되돌아갑니다.`,'matlab/img/TP_auto_vrx.png; matlab/build_tp_auto.m (Ctrl, Alloc); matlab/setup.m ctrl_prm; matlab/guide_fcn.m; output/sl_v2_status.csv');}
 // 4. Guidance -> Control -> Allocation: one card each (capture, signals in/out, one key line) + sway docking result.
 {
 const s=slide(4,'Simulink 구조 ② 유도 → 제어 → 추력배분','서브시스템 캡처와 입출력 신호');
 const cols=[['Guidance','유도','subG','mode · 위치 · 속도\n인지 요약 4개','u_d · v_d · psi_d','mode 별 유도 법칙 5종',C.teal],['Control','제어','subC','u_d · v_d · psi_d\npsi · u · v · r','X · Y · N','전진 FF+PI · 선회 P–P · 횡 FF+P',C.navy],['Allocation','추력배분','subA','X · Y · N','FL · FR · FB','F_B = Y ,  F_L,R = X/2 ± M/2b',C.navy]];
 cols.forEach(([h,k,img,ins,outs,key,c],i)=>{const x=56+i*396;card(s,x,150,376,316);sh(s,h+' band',x,150,376,46,c);tx(s,h,x+18,156,220,34,20,C.white,true);tx(s,k,x+218,158,140,30,15,'#CFE6EC',false,'right');im(s,img,x+14,208,124,196,'contain',`TP_auto_vrx/${h} 서브시스템 캡처`);tx(s,'입력',x+156,210,200,22,13,C.muted,true);tx(s,ins,x+156,234,206,50,15);tx(s,'출력',x+156,300,200,22,13,C.muted,true);tx(s,outs,x+156,324,206,34,19,C.teal,true);sh(s,h+' key',x,416,376,50,C.pale);tx(s,key,x+14,422,348,38,15,C.navy,true,'center');if(i<2)arrow(s,x+376,300,20);});
 tx(s,'옆걸음 도킹\n결과',56,508,220,76,22,C.navy,true);
 [[`${S.rep.dock_herr_max}°`,'선수각 오차 최대','기준 ≤ 5°'],[`${S.rep.dock_u_max} m/s`,'전진속도 |u| 최대','기준 ≤ 0.25 m/s'],[`${S.rep.v_fast_s.toFixed(0)} s`,'|v| > 0.3 m/s 지속','기준 ≥ 2 s']].forEach(([a,b,c],i)=>stat(s,300+i*308,496,290,a,b,c));
 note(s,4,'Simulink 구조 ② 유도 · 제어 · 추력배분',`Guidance는 mode에 따라 LOS, 정지유지, 옆걸음, 궤도 선회, 회피 방향 중 하나로 u_d, v_d, psi_d를 냅니다. Control에서 전진은 항력 피드포워드와 PI로 X를, 선회는 선수각 P와 선회율 제어로 N을, 횡이동은 Y를 만듭니다. Allocation은 Y를 선수 추진기에 주고 나머지를 좌우 추진기에 나눕니다. 옆걸음 도킹의 선수각 오차는 최대 ${S.rep.dock_herr_max}도였습니다.`,'matlab/img/TP_auto_vrx__{Guidance,Control,Allocation}.png; matlab/build_tp_auto.m (Guide, Ctrl, Alloc); matlab/setup.m ctrl_prm; official/60-텀프로젝트/TP_manual/TP_manual_setup.m alloc_prm; output/sl_v2_status.csv');}
 // 5. Stateflow chart: capture, three key facts, and state entry times from the recorded run as a step strip.
 {
 const s=slide(5,'Stateflow 미션 차트','TP_auto_vrx / Mission · 상태 진입 시각은 영상 주행 기록');
 card(s,56,150,720,368,'#FFF6E3');im(s,'sfchart',66,156,700,356,'contain','Stateflow 12 상태 미션 차트 (TP_auto_vrx/Mission)');
 [['12 상태','단일 차트로 전 구간 수행'],['[done == mode]','전이 조건 (전 구간 공통)'],['done','Guidance 의 구간 완료 신호']].forEach(([a,b],i)=>{const y=156+i*124;rule(s,806,y,418,C.teal);tx(s,a,806,y+14,418,48,i===1?28:32,C.teal,true);tx(s,b,806,y+66,418,28,16,C.ink);});
 const st=[['mode 1','항로추종','GATES'],['mode 2','위치유지 1','WP1'],['mode 3–7','옆걸음 도킹','DOCK_LOOK'],['mode 8','탐색','SEARCH'],['mode 9','위치유지 2','WP2'],['mode 10','장애물회피','OBS'],['mode 11','종료 게이트','GOAL'],['mode 12','완주','DONE']];
 st.forEach(([m,a,k],i)=>{const x=56+i*147,last=i===7;card(s,x,546,139,88,last?C.teal:C.navy);tx(s,m,x,552,139,20,11,'#9FC6D2',false,'center');tx(s,a,x,572,139,28,16,C.white,true,'center');tx(s,`${k==='DONE'?S.rep.t_done:S.rep.seg[k].toFixed(0)} s`,x,600,139,28,17,C.cyan,true,'center');});
 note(s,5,'Stateflow 미션 차트',`판단은 Stateflow 차트 하나, 열두 상태입니다. 전이 조건은 모두 done이 현재 mode와 같을 때입니다. 표의 시각은 영상의 기록으로, ${S.rep.seg.DOCK_LOOK.toFixed(0)}초에 표식 식별, ${S.rep.seg.DOCK_SWAY.toFixed(0)}초에 옆걸음, ${S.rep.seg.SEARCH.toFixed(0)}초에 탐색, ${S.rep.seg.OBS.toFixed(0)}초에 장애물 구간에 들어갔습니다. 영상의 체크리스트와 GCS의 모드 글자가 이 상태입니다.`,'matlab/img/TP_auto_vrx__Mission_chart.png; output/sl_v2_status.csv seg_times; ros2_ws/src/usv_mission/usv_mission/{localization,virtual_sensors,percep_bridge}_node.py; launch/haeyang_bringup.launch.py (autonomy:=false)');}
 // 6. Python perception: what goes over which topic, no control, and the Mac <-> Docker link.
 {
 const s=slide(6,'파이썬 인지 — 토픽 전달 범위','ROS 2 Humble 노드 3개 · 제어 명령 미생성');
 const cols=[['측위','localization_node','GPS + IMU → 위치 · 속도','/usv/odom'],['가상 센서','virtual_sensors_node','LiDAR · 표식 합성','/usv/scan · /usv/placards'],['인지 요약','percep_bridge_node','거리 · 방향 · 베이 번호','/usv/percep/*'],['Simulink','Perception 블록','판단 · 유도 · 제어 전부','Mission · Guidance']];
 cols.forEach(([a,b,c,d],i)=>{const x=56+i*300,last=i===3;card(s,x,150,268,176,last?C.teal:'#FFFFFF');tx(s,a,x+18,160,232,38,24,last?C.white:C.navy,true);tx(s,b,x+18,202,240,26,15,last?'#C8F8F0':C.teal,true);tx(s,c,x+18,234,240,26,14,last?C.white:C.ink);card(s,x+14,278,240,34,last?'#0A6268':C.pale);tx(s,d,x+14,281,240,28,14,last?C.white:C.navy,true,'center');if(i<3)arrow(s,x+270,228,28);});
 card(s,56,346,574,48,C.pale);tx(s,'제어 명령 미생성',72,352,190,36,16,C.teal,true);tx(s,'autonomy:=false · 판단 · 제어 노드 미실행',264,352,360,36,14);
 card(s,650,346,574,48,'#FBF0E1');tx(s,'가상 센서 입력',666,352,170,36,16,C.amber,true);tx(s,'실제 LiDAR · 카메라 처리 미검증',840,352,376,36,14);
 card(s,56,430,440,130,C.navy);tx(s,'Mac',80,442,390,36,24,C.white,true);tx(s,'MATLAB R2026b',80,480,390,28,16,C.cyan,true);tx(s,'Simulink · Stateflow · GCS',80,512,390,28,15,'#C8E3EB');
 tx(s,'TCP 7777',506,440,268,40,25,C.teal,true,'center');tx(s,'← 측위 · 인지 요약',506,486,268,26,15,C.navy,true,'center');tx(s,'추력 3개 · mode →',506,516,268,26,15,C.navy,true,'center');
 card(s,784,430,440,130,C.teal);tx(s,'Docker',808,442,390,36,24,C.white,true);tx(s,'Ubuntu 22.04 · Gazebo VRX',808,480,390,28,16,'#C8F8F0',true);tx(s,'ROS 2 인지 노드 3개 + TCP 중계 노드',808,512,400,28,15,C.white);
 tx(s,'DDS 의 Mac ↔ 컨테이너 통신 불가 → 통신 블록 3개 내부만 TCP 로 교체 (수업 환경: Windows + WSL)',56,580,1168,26,14,C.muted);tx(s,'실행:  bash scripts/sl_cycle.sh <태그> gui',56,610,700,26,15,C.teal,true);
 note(s,6,'파이썬 인지 · 실행 환경',`파이썬은 인지까지만 합니다. 측위 노드가 usv odom을, 가상 센서 노드가 scan과 placards를 내고, 인지 요약 노드가 거리와 방향, 베이 번호 네 값을 percep 토픽으로 넘깁니다. 파이썬 판단, 제어 노드는 실행하지 않습니다. 제 환경은 Mac이라 가제보와 ROS 2는 Docker에서, MATLAB은 Mac에서 돌렸고, DDS가 통하지 않아 통신 블록 내부만 TCP로 바꿔 연결했습니다. 센서 검출은 가상 센서입니다.`,'ros2_ws/src/usv_mission/usv_mission/{localization,virtual_sensors,percep_bridge,tcp_bridge}_node.py; launch/haeyang_bringup.launch.py (autonomy:=false); matlab/build_tp_tcp.m; matlab/README.md');}
 // 7. Real-time plots: capture on the left, four RMS tiles and the repeat result on the right.
 {
 const s=slide(7,'실시간 플롯 4종 · RMS','MATLAB GCS 주행 중 1초 주기 갱신 · 실선: 측위 값 · 점선: Guidance 명령');
 card(s,56,150,510,500);im(s,'gcsplots',62,154,498,492,'contain','MATLAB GCS 그래프 (주행 중 캡처): 선수각 · 속도 · 위치 · 추력, 점선은 명령');
 [['D4 헤딩 (정상상태)',`${S.rms.psi_ss.toFixed(2)}°`,`기준 ≤ 5° · 전 구간 ${S.rms.psi_all.toFixed(1)}°`],['D5 전진속도',`${S.rms.u.toFixed(3)} m/s`,'기준 ≤ 0.2 m/s'],['D6 횡속도 (옆걸음)',`${S.rms.v_sway.toFixed(3)} m/s`,'기준 ≤ 0.15 m/s'],['D7 위치 (위치유지)',`${S.rms.pos1.toFixed(2)} m`,'기준 ≤ 1.0 m']].forEach(([a,b,c],i)=>{const x=596+(i%2)*319,y=150+Math.floor(i/2)*140;card(s,x,y,309,124);tx(s,a,x+18,y+10,280,24,14,C.muted,true);tx(s,b,x+18,y+36,280,52,32,C.teal,true);tx(s,c,x+18,y+90,280,24,14,C.navy);});
 rule(s,596,446,628,C.teal);tx(s,'반복 결과 (수정 후)',596,456,400,26,14,C.muted,true);
 [[`${S.ok} / ${S.n}`,'전 항목 통과'],[`${S.time_mean.toFixed(1)} s`,`임무 시간 (± ${S.time_std.toFixed(1)} s)`],['0 건','선체 접촉']].forEach(([a,b],i)=>{const x=596+i*212;tx(s,a,x,488,206,52,30,C.navy,true);tx(s,b,x,542,206,24,14,C.ink);});
 tx(s,'RMS 산출: tools/rms_check.py · 제한시간 7분 30초 초과',596,598,628,22,13,C.muted);
 note(s,7,'실시간 플롯 · 반복 결과',`GCS 그래프에 명령을 점선으로 겹쳐 주행 중에 그렸습니다. RMS는 헤딩 정상상태 ${S.rms.psi_ss.toFixed(1)}도, 전진속도 ${S.rms.u.toFixed(2)}, 옆걸음 횡속도 ${S.rms.v_sway.toFixed(2)} 미터 매 초, 위치유지 ${Math.max(S.rms.pos1,S.rms.pos2).toFixed(1)}미터로 ${S.rms_pass?'네 기준을 모두 채웠습니다':'기준을 넘긴 항목이 있습니다'}. 고친 뒤 ${S.n}번 돌려 ${S.ok}번 전 항목을 통과했고 접촉은 없었습니다. 제한시간 7분 30초는 넘겼습니다.`,'matlab/TP_mode_label.m; tools/rms_check.py; output/sl_v2_cmd.csv; docs/repeat_table.md; tools/slides/sl_results.py');}
 // 8. Failures: four before -> after cards.
 {
 const s=slide(8,'실패 분석과 성능 개선','판정 근거: 시뮬레이터 위치 기록 + Gazebo /vrx/contacts');
 const cards=[['옆걸음 도킹','89.8°',`${S.rep.dock_herr_max}°`,'선수각 오차 (기준 5°)','선미 추진기 벡터링의\n과도 응답','선수 추진기\n단독 횡추력'],['탐색 부표 선회','3.0 m',`${S.buoy_min.toFixed(1)} m`,'부표 최근접 (한계 2.95 m)','궤도 정면 진입 후\n90° 급선회','궤도 접선 진입'],['위치유지','15 s','0 s','부표 접촉 시간','정지점 여유 0.05 m\n(선수 돌출 2.45 m)','정지점 3 → 4 m'],['Simulink 이식','3~4 s',`${S.hold_min.toFixed(1)} s`,'정지 유지 시간 (기준 5 s)','PI 게인 1/2 이식 오류\n(한 쪽 ↔ 합력)','게인 보정']];
 cards.forEach(([h,a,b,cap,why,fix],i)=>{const x=56+i*298;card(s,x,150,274,396);sh(s,h+' band',x,150,274,44,C.navy);tx(s,h,x+18,155,240,34,18,C.white,true);tx(s,a+'  →',x+18,208,240,40,22,C.muted,true);tx(s,b,x+18,246,240,60,38,C.teal,true);tx(s,cap,x+18,308,240,24,13,C.muted);rule(s,x+18,346,238);tx(s,'원인',x+18,356,100,22,13,C.muted,true);tx(s,why,x+18,380,240,48,15);tx(s,'조치',x+18,446,100,22,13,C.muted,true);tx(s,fix,x+18,470,240,56,17,C.navy,true);});
 tx(s,'미검증',56,574,90,30,17,C.amber,true);tx(s,'실제 LiDAR · 카메라 / 바람 · 파랑 외란 / ROS 2 블록 직접 연동 (Windows + WSL)',150,574,1000,30,16,C.ink);
 note(s,8,'실패와 대책',`수치는 실패 기록에서 올렸습니다. 자체 로그는 성공인데 접촉 토픽에 접촉이 찍혀 정지점을 옮겼고, 옆걸음은 선수 추진기 단독으로 바꿨습니다. 무접촉이던 주행도 다시 보니 부표에 3미터까지 붙어 있어서, 궤도에 접선으로 진입하게 고쳐 ${S.buoy_min.toFixed(1)}미터로 벌렸습니다.`,'docs/report.md §6; docs/agent_log.md §2; output/sl_v1_status.csv (접촉 1), output/sl_f*_status.csv');}
 // 9. From course material to autonomy: what was reused, what was added.
 {
 const s=slide(9,'수업자료 대비 구현 범위','교수님 저장소(official/) 자료와 신규 구현의 구분');
 const L=['해양누리 월드 · 3추진기 WAM-V','Navigation · Thrusters 블록','추력배분식 · 추력 한계','위성지도 GCS'],Rr=['Perception · Mission · Guidance · Control','전진 · 선수각 · 횡 제어기','가상 센서 · 인지 요약 노드 · VFH 회피','GCS 모드 표시 · 명령값 겹침','Mac + Docker TCP 중계 하네스','판정 · 반복 측정 · 녹화 도구'];
 card(s,56,150,470,400);sh(s,'Reuse band',56,150,470,50,C.navy);tx(s,'수업자료 — 그대로 사용',76,157,430,36,20,C.white,true);L.forEach((t,i)=>{const y=232+i*78;sh(s,'dot',78,y+11,10,10,C.navy);tx(s,t,102,y,410,32,18);});
 tx(s,'+',540,318,80,70,48,C.teal,true,'center');
 card(s,634,150,590,400);sh(s,'New band',634,150,590,50,C.teal);tx(s,'신규 구현',654,157,540,36,20,C.white,true);Rr.forEach((t,i)=>{const y=218+i*53;sh(s,'dot',656,y+11,10,10,C.teal);tx(s,t,680,y,530,32,18,C.ink,i===0);});
 tx(s,'수동조종 모델  →  자율운항',56,576,1168,44,26,C.teal,true,'center');
 note(s,9,'수업자료 → 구현',`교수님 자료의 월드와 배, 수동조종 모델의 Navigation, Thrusters, GCS 블록, 추력배분식은 그대로 썼고, Perception, Stateflow 차트, Guidance, Control과 인지 노드, Mac용 하네스, 검증 도구를 새로 만들었습니다.`,'matlab/build_tp_auto.m 머리말; matlab/setup.m; official/60-텀프로젝트/TP_manual/build_tp_manual.m; ros2_ws/src/usv_mission/usv_mission/avoid.py');}
 // 10. Self-assessment (last slide).
 {
 const s=slide(10,'채점표 · 자기평가','요구조건 A~E 100점 기준 · 2026-12-16 갱신');tx(s,`${S.score.total} / 100`,957,40,260,65,35,C.teal,true,'right');
 const rows=[['항목','배점','평가','근거'],['A1 항로추종',6,S.score.A[0],'게이트 6/6 통과'],['A2 위치유지 WP1',4,S.score.A[1],`반경 5 m 진입 · 참값 속력 기준 ${S.rows[0][2].toFixed(1)}초 연속 정지`],['A3 위치유지 WP2',4,S.score.A[2],`반경 5 m 진입 · 참값 속력 기준 ${S.rows[0][3].toFixed(1)}초 연속 정지`],['A4 도킹',8,S.score.A[3],'지정 표식(초록 원) 베이 선택 일치 · 베이 안 진입 · 정지'],['A5 탐색 3색 선회',9,S.score.A[4],'빨강·초록 우현선회, 노랑 좌현선회 각 1회전'],['A6 장애물회피',9,S.score.A[5],'무접촉 통과 · 경계 이탈 없음'],['B 완주 · 방식',20,S.score.B,S.score.B_why],['C Stateflow·Simulink·추진기',14,S.score.C,`Simulink 폐루프 완주 ${S.ok}/${S.n} (TCP 중계) / ROS 2 블록 직접 연동 미검증`],['D GCS·실시간 플롯',16,S.score.D,'지도 · 선수방향 · 모드 · 명령 겹침 플롯 / u·v 동일 축 · 헤딩 RMS 정상상태'],['E 저장소·재현·발표',10,S.score.E,`README · 영상 · 발표 / Windows 채점 PC 재현 미확인 · 수정 후 반복 ${S.n}회`],['합계',100,S.score.total,'가산점 F 미시도 · 교수님 최종 평가와 별도']];table(s,rows,56,154,1168,38.5,[300,80,80,708],15,true);tx(s,'한계: 인지 입력은 가상 센서 (A 항목은 시뮬레이터 결과 기준으로 평가)',56,636,1168,30,15,C.muted);
 note(s,10,'채점표 · 자기평가',`자기평가는 ${S.score.total}점입니다. 제한시간 7분 30초 초과, ROS 2 블록 직접 연동 미검증, 플롯 구성, 채점 PC 재현 미확인과 반복 ${S.n}회만큼 뺐습니다. 인지 입력이 가상 센서라는 한계가 있습니다. 감사합니다.`,'official/텀프로젝트_요구조건.md §4; tools/slides/results.json');}
 await fs.mkdir(BUILD,{recursive:true});
 for(const [i,s]of p.slides.items.entries()){const b=await p.export({slide:s,format:'png',scale:1.5});await fs.writeFile(path.join(BUILD,`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await b.arrayBuffer()));}
 const out=process.argv[2]?path.resolve(process.argv[2]):path.join(BUILD,'draft.pptx');await(await PresentationFile.exportPptx(p)).save(out);await fs.writeFile(path.join(BUILD,'timing.json'),JSON.stringify({slideSeconds:times,totalSeconds:times.reduce((a,b)=>a+b,0)},null,2));await fs.writeFile(path.join(BUILD,'notes.json'),JSON.stringify(NOTES,null,1));console.log(`Wrote ${out}; ${N} slides; ${times.reduce((a,b)=>a+b,0)} seconds.`);
}
main().catch(e=>{console.error(e);process.exitCode=1;});
