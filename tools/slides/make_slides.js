// Editable 10-slide PPTX. Run with Node and the Codex artifact-tool runtime.
// python3 tools/slides/embed_video.py output/ppt-redesign/draft.pptx media/presentation.pptx
const fs=require('node:fs/promises'),path=require('node:path'),os=require('node:os');
const {pathToFileURL}=require('node:url');
const ROOT=path.resolve(__dirname,'../..'), BUILD=path.join(ROOT,'output/ppt-redesign');
const R=require('./results.json'),FONT='Apple SD Gothic Neo';
const C={navy:'#09283D',teal:'#007F85',cyan:'#64E4D4',ink:'#15364B',muted:'#537082',pale:'#E8F3F6',white:'#FFFFFF',amber:'#AF650C',line:'#BDCFD8'};
const times=[15,20,70,30,35,30,25,20,25,15];
async function main(){
 let api;try{api=await import('@oai/artifact-tool');}catch{api=await import(pathToFileURL(process.env.ARTIFACT_TOOL_PATH||path.join(os.homedir(),'.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs')).href);}
 const {Presentation,PresentationFile}=api,p=Presentation.create({slideSize:{width:1280,height:720}}),A={};
 async function asset(key,file){const b=await fs.readFile(file);A[key]=b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength);}
 for(const f of ['design/ocean-cover.png','design/ocean-content.png','trajectory_haeyang.png','frames/gcs_panel.png'])await asset(f,path.join(ROOT,'media',f));
 await asset('poster',path.join(BUILD,'video-poster.jpg'));
 await asset('sfchart',path.join(ROOT,'matlab/img/TP_auto_vrx__Mission_chart.png'));
 await asset('sltop',path.join(ROOT,'matlab/img/TP_auto_vrx.png'));
 await asset('gcsrun',path.join(ROOT,'matlab/img/TP_gcs_run.png'));
 const sh=(s,n,x,y,w,h,f,g='rect')=>s.shapes.add({name:n,geometry:g,position:{left:x,top:y,width:w,height:h},fill:f,line:{fill:'none',width:0}});
 function tx(s,t,x,y,w,h,sz=20,c=C.ink,b=false,align='left'){const o=sh(s,t.slice(0,45),x,y,w,h,'none','textbox');o.text=t;o.text.style={typeface:FONT,fontSize:`${sz}pt`,color:c,bold:b,alignment:align,verticalAlignment:'middle',autoFit:'none',wrap:'square',insets:0};return o;}
 const im=(s,k,x,y,w,h,fit='contain',alt=k)=>s.images.add({blob:A[k],contentType:k==='poster'?'image/jpeg':'image/png',alt,fit,position:{left:x,top:y,width:w,height:h}});
 const rule=(s,x,y,w,c=C.line)=>sh(s,'Divider',x,y,w,1,c);
 const arrow=(s,x,y,w=28)=>sh(s,'Flow arrow',x,y,w,15,C.teal,'rightArrow');
 function slide(n,title,sub='',dark=false){const s=p.slides.add();im(s,dark?'design/ocean-cover.png':'design/ocean-content.png',0,0,1280,720,'cover','AI-generated decorative ocean background');if(dark)sh(s,'Dark overlay',0,0,1280,720,'#061D30/90');tx(s,title,56,39,1168,65,32,dark?C.white:C.navy,true);tx(s,sub,58,108,1140,30,15,dark?'#AFCAD8':C.muted);tx(s,`${String(n).padStart(2,'0')} / 10`,1140,674,84,22,11,C.white,false,'right');return s;}
 function note(s,n,t,src){s.speakerNotes.text=`발표 배분: ${times[n-1]}초 / 전체 4분 45초 (영상 포함)\n\n${t}\n\n근거: ${src}\n배경은 AI 생성 장식이며 실제 실험 화면이 아닙니다. 제목·본문·도표는 편집 가능합니다.`;}
 function table(s,vals,x,y,w,rh,widths,sz=17,total=false){const t=s.tables.add({rows:vals.length,columns:vals[0].length,left:x,top:y,width:w,height:vals.length*rh,columnWidths:widths,values:vals.map(r=>r.map(String))});t.borders.assign({fill:'#CCDDE4',width:.6});vals.forEach((r,i)=>{t.rows[i].height=rh;r.forEach((_,j)=>{const c=t.getCell(i,j);c.fill=i===0?C.navy:total&&i===vals.length-1?C.pale:i%2?'#FFFFFF':'#F1F7F9';c.text.style={typeface:FONT,fontSize:`${sz}pt`,bold:i===0||(total&&i===vals.length-1),color:i===0?C.white:C.ink,alignment:j===0||j===r.length-1?'left':'center',verticalAlignment:'middle',insets:{left:12,right:10,top:4,bottom:4}};});});return t;}
 // 1. Cover and GitHub.
 {
 const s=p.slides.add();im(s,'design/ocean-cover.png',0,0,1280,720,'cover','AI-generated conceptual autonomous vessel');
 tx(s,'충남대학교 · 캡스톤디자인 2026-2',58,55,720,35,17,'#A8CEDB');tx(s,'USV 자율운항',56,157,720,82,49,C.white,true);tx(s,'7개 임무를 한 번에',56,250,740,76,38,C.white,true);rule(s,58,351,76,C.cyan);
 tx(s,'해양누리공원 KABOAT 종합임무',58,379,710,39,22,'#C8E3EB');tx(s,'ROS 2 · Gazebo VRX · 3추진기 WAM-V',58,423,720,34,18,'#A8CEDB');tx(s,'박수훈 202001711  |  선박해양공학과',58,511,650,33,19,C.white,true);tx(s,'2026.12.16',58,549,500,27,15,'#A8CEDB');tx(s,'GitHub · 제출 자료',58,605,320,25,14,C.cyan,true);
 const url=tx(s,R.github,58,636,940,28,15,C.white);url.text.get(R.github).link={uri:R.github,isExternal:true};url.text.get(R.github).color='#C8F8F0';tx(s,'AI 생성 콘셉트 이미지',1050,682,174,17,9,'#9CB8C7',false,'right');
 note(s,1,'안녕하세요, 박수훈입니다. 공식 해양누리공원 월드에서 3추진기 무인수상선이 일곱 구간을 사람 개입 없이 수행하도록 구현했습니다. 소스코드와 PPT, 원본 녹화는 첫 장의 GitHub 링크에 있습니다. 검증된 구현은 ROS 2이며 Simulink 현황은 뒤에서 구분하겠습니다.','README.md; tools/slides/results.json');}
 // 2. Mission and evidence map.
 {
 const s=slide(2,'사람 개입 없이 이어지는 7개 임무','공식 월드 haeyangnuri · 선미 좌/우 + 선수 추진기');
 const rows=[['01','항로추종','적·녹 게이트 6쌍 통과'],['02','위치유지 WP1','5 m 안 · 0.1 m/s 이하 · 5초'],['03','옆걸음 도킹','지정 표식 베이 · 선수각 오차 ≤5°'],['04','탐색','빨강·초록 시계 / 노랑 반시계'],['05','위치유지 WP2','WP1과 같은 정지 조건'],['06','장애물회피','차단벽 4열 · 무접촉 · 경계 준수'],['07','종료','종료 게이트 통과']];
 rows.forEach(([n,t,d],i)=>{const y=166+i*65;tx(s,n,58,y,43,27,17,C.teal,true);tx(s,t,112,y-1,430,29,20,C.navy,true);tx(s,d,112,y+29,440,25,15,C.muted);});im(s,'trajectory_haeyang.png',575,156,634,514);
 note(s,2,'항로추종, 첫 번째 위치유지, 옆걸음 도킹, 탐색, 두 번째 위치유지, 장애물회피, 종료 순서입니다. 도킹은 선수각을 유지한 횡이동이고, 탐색은 부표 색마다 회전 방향이 다릅니다. 오른쪽은 실제 대표 주행 기록입니다.','official/텀프로젝트_요구조건.md §3; README.md §5; media/trajectory_haeyang.png. 범례의 DONE 519 s는 시뮬레이터 시각이며 임무 소요시간 506.9 s와 기준이 다릅니다.');}
 // 3. Full continuous recording at 20x. embed_video.py converts the poster to native video.
 {
 const s=slide(3,'7개 임무 연속 완주','원본 전체를 20배속으로 재생 · 약 27초 · 구간 편집 없음',true);im(s,'poster',56,157,968,514.25,'contain','VIDEO_POSTER');
 tx(s,'506.9',1053,182,170,67,37,C.cyan,true);tx(s,'임무 시간 [s]',1054,251,166,32,16,'#CFDEE6');tx(s,'0건',1053,323,170,67,38,C.white,true);tx(s,'선체–물체 접촉',1054,393,168,32,16,'#CFDEE6');tx(s,'6 / 6',1053,466,170,67,36,C.white,true);tx(s,'게이트 통과',1054,535,168,31,16,'#CFDEE6');tx(s,'화면 클릭 → 재생',1054,611,171,30,14,C.cyan,true);
 note(s,3,'[슬라이드 쇼에서 영상 화면을 클릭합니다. 27.4초 전체를 재생한 후 다음 장으로 넘깁니다.] 왼쪽은 Gazebo, 오른쪽은 GCS 항적과 실시간 플롯입니다. 옆걸음 도킹 뒤 세 부표를 돌아 장애물 구간과 종료 게이트까지 이동합니다. 원본 녹화는 546.867초이며 임무 자체의 시뮬레이션 소요시간은 506.9초입니다.','media/demo_haeyang.mp4; media/demo_presentation_8x.mp4; tools/slides/results.json');}
 // 4. Architecture and scope of virtual sensors.
 {
 const s=slide(4,'인지 → 판단 → 제어를 ROS 2 토픽으로 연결','검증 경로: Gazebo / VRX + ROS 2 Humble');
 const cols=[['측위','GPS + IMU','ENU 위치·선수각·속도','/usv/odom'],['인지','LiDAR + 표식','72빈 거리 · 색·모양','/usv/scan\n/usv/placards'],['판단','12단계 상태기계','LOS · VFH · 도킹 투표','/usv/cmd'],['제어','3추진기 추력','전진 PI+FF\n선회·횡 P+FF','left / right / bow']];
 cols.forEach(([a,b,c,d],i)=>{const x=56+i*300;rule(s,x,180,260,i===2?C.teal:C.line);tx(s,a,x,201,260,45,28,C.navy,true);tx(s,b,x,264,260,35,20,C.teal,true);tx(s,c,x,313,270,64,17);tx(s,d,x,396,264,68,17,C.muted);if(i<3)arrow(s,x+265,223,25);});rule(s,56,493,1150);tx(s,'인지 입력의 범위',56,520,270,38,21,C.navy,true);tx(s,'LiDAR·카메라 검출은 월드 기하로 합성한 가상 센서',345,515,850,42,23,C.teal,true);tx(s,'GNSS·IMU·추진기·유체역학·접촉 판정은 Gazebo 시뮬레이션',345,569,845,37,18);tx(s,'실제 센서 노드는 같은 토픽으로 교체 가능하며 GPU 환경 검증은 남아 있음',345,618,845,30,15,C.muted);
 note(s,4,'측위 노드가 ENU 위치를 만들고, 판단 노드가 인지 입력과 상태를 받아 속도 명령을 만듭니다. 제어 노드는 세 추진기 추력으로 바꿉니다. 개발 환경의 렌더링 제약으로 LiDAR와 카메라 검출은 월드 기하로 합성했습니다. 선체 운동과 접촉은 Gazebo에서 계산합니다. 실제 센서 환경 성능을 검증한 것으로 해석하면 안 됩니다.','README.md §3; virtual_sensors_node.py; controller_node.py');}
 // 5. Guidance/state transitions.
 {
 const s=slide(5,'상태 전이마다 주행 전략을 바꾼다','항로는 LOS · 도킹은 표식 투표와 옆걸음 · 장애물은 VFH');
 const flow=[['GATES','항로'],['WP1','정지'],['DOCK','도킹 5단계'],['SEARCH','탐색'],['WP2','정지'],['OBS','회피'],['GOAL / DONE','종료']];flow.forEach(([a,b],i)=>{const x=56+i*169;sh(s,a,x,164,148,79,i===2?C.teal:C.navy);tx(s,a,x+5,172,138,29,i===6?13:16,C.white,true,'center');tx(s,b,x+5,208,138,24,14,'#C2DFE7',false,'center');if(i<6)arrow(s,x+151,194,15);});
 const groups=[['표식 도킹','LOOK → ALIGN → SWAY\n→ DOCKED → EXIT','베이별 예측 화소와 검출값 비교\n10표 이상이면 목표 베이 확정\n선수각 정렬 후 횡이동'],['위치유지·탐색','3자유도 정지 / 원형 경로','부표 남쪽 4 m에서 감속·정지\n반경·속력 조건을 6초 연속 확인\n탐색은 반경 5 m의 12점 추종'],['장애물회피','목표 방향 + 여유 거리 비용','5° 간격의 후보 방향 평가\n8 m 안쪽 감속 · 2.5 m 긴급 후진\n차단벽 사이 경유점과 함께 사용']];groups.forEach(([a,b,c],i)=>{const x=56+i*398;tx(s,a,x,292,374,43,24,C.teal,true);tx(s,b,x,355,370,62,18,C.navy,true);tx(s,c,x,438,370,116,17);});rule(s,56,584,1150);tx(s,'공통 복구',56,608,160,37,19,C.navy,true);tx(s,'접근 정체 25초 또는 걸림 8초 → ESCAPE 6초 후 원래 상태 복귀',225,608,970,37,18);
 note(s,5,'12단계 주 상태에서 도킹은 다섯 단계로 나눴습니다. 표식의 검출 위치를 베이별 예상 위치와 비교해 열 표 이상이면 확정합니다. 위치유지는 6초를 확인하고, 탐색은 원 위 12점을 추종합니다. 장애물회피는 목표 방향과 여유 거리를 함께 평가합니다. 별도 ESCAPE는 정체나 걸림 때 후진·선회한 뒤 복귀합니다.','mission_haeyang_node.py; avoid.py; mission_haeyang.yaml');}
 // 6. Controller formulas verified against source, not the old slide wording.
 {
 const s=slide(6,'전진·선회·횡이동 명령을 3추진기에 배분','20 Hz 제어 · 명령이 1초 끊기면 추력 0 N');
 const lanes=[['전진 u','항력 피드포워드 + PI','T_c = ½ FF(u_d) + 250e_u + ∫40e_u dt','T_c'],['선회 r','선회율 피드포워드 + P','T_d = 300r_d + 900(r_d − r)','T_d'],['횡이동 v','횡속도 피드포워드 + P','F_b = 150v_d + 500(v_d − v)','F_b']];lanes.forEach(([a,b,c,d],i)=>{const y=166+i*130;tx(s,a,56,y+7,160,36,23,C.teal,true);tx(s,b,230,y,535,36,21,C.navy,true);tx(s,c,230,y+45,590,40,19);rule(s,230,y+100,560);arrow(s,805,y+36,34);tx(s,d,851,y+15,110,55,27,C.teal,true);});
 sh(s,'Allocation background',989,170,225,365,C.navy);tx(s,'추력 배분',1011,189,183,42,22,C.white,true);tx(s,'F_L = T_c − T_d\nF_R = T_c + T_d',1011,254,190,95,19,C.white);tx(s,'F_B = −F_b',1011,372,185,44,21,C.cyan,true);tx(s,'선미 ±1200 N\n선수 ±400 N',1011,447,185,62,17,'#BDD6E1');
 tx(s,'옆걸음 결과',56,595,260,39,22,C.navy,true);tx(s,`${R.rep.dock_herr_max}°`,360,578,150,68,39,C.teal,true);tx(s,'선수각 최대 오차 (기준 ≤5°)',518,603,333,34,17);tx(s,`|u| ≤ ${R.rep.dock_u_max} m/s`,895,595,320,40,23,C.teal,true);
 note(s,6,'전진은 항력 피드포워드와 PI, 선회와 횡이동은 피드포워드와 P입니다. 전진 피드포워드는 각 선미 추진기에 절반씩 적용합니다. 좌우 차동 추력으로 선회하고 선수추진기로 옆걸음합니다. 선수추진기의 요 모멘트는 선회 루프가 상쇄합니다. 대표 주행의 옆걸음 최대 선수각 오차는 1.7도, 전진속도 절댓값은 0.08 미터 매 초 이내였습니다. FF(u_d)=51.3u_d+72.4u_d|u_d|; e_u=u_d−u. 수식은 포화 전 명령입니다.','controller_node.py step(); tools/slides/results.json; mission_haeyang.yaml');}
 // 7. Editable repeat results table.
 {
 const s=slide(7,'5회 반복 완주 · 접촉 0건','같은 코드와 파라미터 · 바람·파랑 0 조건');tx(s,'5 / 5',56,160,300,77,48,C.teal,true);tx(s,'연속 임무 완주',56,244,300,34,19);tx(s,'506.0 ± 0.6 s',390,160,510,77,39,C.navy,true);tx(s,'평균 임무 시간 ± 표준편차',390,244,510,34,19);tx(s,'0 / 0',960,160,256,77,42,C.teal,true);tx(s,'접촉 / ESCAPE',960,244,256,34,19);
 table(s,[['회차','시간 [s]','도킹 오차 [°]','게이트 / 탐색','접촉 / 경계 이탈'],...R.repeat.rows.map(r=>[r[0],r[2].toFixed(1),r[5].match(/[\d.]+/)[0],'6/6 · 3/3','0 · 없음'])],56,312,1150,43,[100,190,230,300,330],17);
 tx(s,'지정 표식 3종도 정답 베이 도킹',56,589,565,40,22,C.navy,true);tx(s,'파랑 네모 → 1  ·  초록 원 → 2  ·  빨강 삼각형 → 3',56,635,1140,31,19,C.teal,true);
 note(s,7,'다섯 번 모두 완주했고 접촉과 ESCAPE는 없었습니다. 평균 시간은 506초, 표준편차는 0.6초입니다. 모든 반복에서 도킹 선수각 오차도 5도 이내였습니다. 표식을 세 종류로 바꿔도 정답 베이에 도킹했습니다. 외란이 없는 시뮬레이션 결과이므로 일반 환경 성공률로 확대하지 않았습니다.','docs/repeat_table.md; tools/slides/results.json. 파랑·빨강 표식은 각각 추가 1회 검증이며 초록 원 5회 반복과 구분.');}
 // 8. Reproduction and submission.
 {
 const s=slide(8,'실행 방법과 제출 파일을 README에 정리','GitHub 한 곳에서 PPT · 녹화영상 · 원본 소스코드 확인');tx(s,'ROS 2',56,169,540,42,28,C.teal,true);tx(s,'검증 완료',56,217,540,33,18,C.muted);sh(s,'ROS commands',56,275,550,122,C.navy);tx(s,'bash run_all.sh\nbash stop.sh',78,294,505,83,22,C.white);tx(s,'빌드 → 월드·노드 → 배 풀기 → 임무',56,419,555,37,20);tx(s,'ROS_DOMAIN_ID=7 · GZ_PARTITION=hy1',56,469,565,32,16,C.muted);
 tx(s,'Simulink / MATLAB',660,169,554,42,28,C.navy,true);tx(s,'가제보 폐루프 완주 5/5 · 접촉 0 (TCP 중계)',660,217,554,33,18,C.teal,true);sh(s,'Simulink captures',660,255,554,215,'#E6F0F4');im(s,'sfchart',668,260,280,150,'contain','Stateflow 12 상태 미션 차트 (TP_auto_vrx.slx)');im(s,'gcsrun',952,260,256,150,'contain','MATLAB GCS 실주행 화면 (Simulink 가 가제보 배를 모는 중)');tx(s,'Stateflow 12 상태 차트 · MATLAB GCS 실주행 화면 (matlab/img/)',668,412,540,30,13,C.muted);tx(s,'Mac: bash scripts/sl_cycle.sh a1  ·  Windows+WSL: TP_auto_vrx Run',668,440,540,26,13,C.navy);tx(s,'ROS 2 인지 → Stateflow 판단 → 제어·추력배분 → 3 추진기',660,484,554,34,16);
 rule(s,56,556,1150);tx(s,'제출 구성',56,585,180,36,20,C.navy,true);tx(s,'media/ 발표자료·영상   ros2_ws/ 원본 코드   matlab/ 모델 생성 스크립트',245,582,960,38,17);tx(s,'README 실행법·파일별 기능   docs/ 반복 집계·실패 분석·AI 활용 기록',245,625,960,31,17,C.muted);
 note(s,8,'ROS 2는 run_all.sh로 빌드부터 실행까지 이어집니다. Simulink는 생성 스크립트로 Stateflow 12상태 차트와 유도·제어·추력배분 블록을 만들었고, 이 모델이 가제보 배를 실제로 몰아 일곱 구간을 5/5 완주했습니다. 임무 시간은 515.3 ± 1.0초, 접촉은 없었습니다. 오른쪽 그림이 그때의 MATLAB GCS 화면이고 영상은 media/demo_simulink.mp4에 있습니다. 다만 제 PC는 Mac과 Docker라 둘 사이 DDS 통신이 막혀 있어, 모델의 통신 상자 세 개만 TCP로 바꾼 복사본으로 돌렸습니다. 판단·유도·제어 블록은 제출 모델과 같습니다. 제출 모델의 ROS 2 블록으로 직접 붙는 실행은 Windows와 WSL 환경에서 확인해야 하는 남은 항목입니다. 실제로 돌려 보니 컴파일로는 보이지 않던 포팅 오류 네 건이 나와 고쳤습니다. README에 두 실행법과 파일별 기능을 정리했고 제출 파일은 GitHub에 모았습니다.','README.md §1, §2, §4; matlab/README.md; docs/repeat_table.md (Simulink 폐루프 5 회)');}
 // 9. Failures and limits with an actual GCS screenshot.
 {
 const s=slide(9,'접촉 로그를 확인하며 실패를 수정했다','판정 근거: /usv/status 기록 + Gazebo /vrx/contacts');im(s,'frames/gcs_panel.png',56,161,365,490);tx(s,'발견한 문제',463,169,285,36,22,C.navy,true);tx(s,'수정한 내용',831,169,370,36,22,C.teal,true);
 [['정지 성공 로그에도 부표 접촉','정지점 3 → 4 m + 원거리 회피'],['부표 근처 선회 중 선체 쓸림','먼저 선회하고 전진하도록 조정'],['WP2 접근 중 걸림·정체','경유점 조정 + ESCAPE 복구']].forEach(([l,r],i)=>{const y=229+i*80;tx(s,l,463,y,335,58,18);arrow(s,802,y+20,21);tx(s,r,849,y,361,58,18,C.teal,true);rule(s,463,y+69,742);});tx(s,'남은 검증',463,505,747,37,22,C.navy,true);tx(s,'실제 LiDAR·카메라 · 외란 조건 · Simulink ROS 2 블록 직접 연동',463,553,747,43,21,C.amber,true);tx(s,'AI 초안과 수정 사유는 docs/agent_log.md, 변경 원본은 커밋 이력에 기록',463,613,747,40,15,C.muted);
 note(s,9,'처음에는 정지 성공 로그만 봤지만 접촉 토픽에는 충돌이 기록됐습니다. 정지점을 3미터에서 4미터로 옮기고 접근 회피를 추가했습니다. 부표 근처 선회 때 선체가 쓸리는 문제와 WP2 접근 걸림도 고쳤습니다. Simulink를 가제보에 붙여 돌렸을 때도 제어 게인이 절반으로 옮겨진 것과 부표를 스치는 경로가 접촉 기록으로 드러나 고쳤습니다. 실제 센서, 바람과 파랑 같은 외란, Simulink ROS 2 블록의 직접 연동은 아직 검증해야 합니다. AI 초안과 수정 기록도 함께 남겼습니다.','docs/report.md §6; docs/agent_log.md; media/frames/gcs_panel.png');}
 // 10. Original self-assessment, retained as a native editable table.
 {
 const s=slide(10,'채점표 · 자기평가','요구조건 A~E 100점 기준 · 2026-12-15 갱신');tx(s,'96 / 100',957,40,260,65,35,C.teal,true,'right');
 const rows=[['항목','배점','평가','근거'],['A1 항로추종',6,6,'게이트 6/6 통과'],['A2 위치유지 1',4,4,'5 m · 0.1 m/s · 6초 유지'],['A3 도킹',8,8,'정답 베이 · 옆걸음 선수각 최대 오차 1.7°'],['A4 탐색',9,9,'3개 부표의 지정 방향 회전'],['A5 위치유지 2',4,4,'평균 부표 거리 3.81 m · 접촉 없음'],['A6 장애물회피',9,9,'무접촉 통과 · 경계 이탈 없음'],['B 종합 임무',20,20,'연속 완주 · 3색 정답 베이 · 옆걸음 · 시간'],['C Stateflow·Simulink·추진기',14,13,'가제보 폐루프 완주 5/5 (TCP 중계) / ROS 2 블록 직접 연동 미검증'],['D GCS·실시간 플롯',16,14,'MATLAB GCS 지도·선수방향·모드·플롯 4종 / 명령값 겹침은 Python'],['E 저장소·재현·발표',10,9,'실행 스크립트 · README · 영상 · 5분 이내 발표 구성'],['합계',100,96,'가산점 F 미시도 · 교수님 최종 평가와 별도']];table(s,rows,56,154,1150,38.5,[335,85,85,645],16,true);tx(s,'가상 센서 입력과 Simulink ROS 2 블록 직접 연동 미검증을 반영해 판단해 주시기 바랍니다.',56,632,1150,33,17,C.muted);
 note(s,10,'자기평가 점수는 96점입니다. 임무 결과를 근거로 A와 B를 평가했고, C는 Simulink가 가제보 배를 몰아 완주한 결과에서 ROS 2 블록 직접 연동 미검증만큼 1점을, D는 MATLAB GCS 그래프에 명령값이 겹쳐 그려지지 않는 만큼 2점을 뺐습니다. 가상 센서 사용 범위도 공개했습니다. 최종 채점은 교수님 판단입니다. 감사합니다.','기존 media/presentation.pptx 자기평가표; official/텀프로젝트_요구조건.md §4; tools/slides/results.json');}
 await fs.mkdir(BUILD,{recursive:true});
 for(const [i,s]of p.slides.items.entries()){const b=await p.export({slide:s,format:'png',scale:1.5});await fs.writeFile(path.join(BUILD,`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await b.arrayBuffer()));}
 const out=process.argv[2]?path.resolve(process.argv[2]):path.join(BUILD,'draft.pptx');await(await PresentationFile.exportPptx(p)).save(out);await fs.writeFile(path.join(BUILD,'timing.json'),JSON.stringify({slideSeconds:times,totalSeconds:times.reduce((a,b)=>a+b,0)},null,2));console.log(`Wrote ${out}; 10 slides; 285 seconds.`);
}
main().catch(e=>{console.error(e);process.exitCode=1;});
