// 발표자료(10장) 생성 스크립트.  node tools/slides/make_slides.js  →  media/presentation.pptx
// 수치는 results.json(대표 주행 + 5 회 반복), 그림은 media/ 에서 읽는다. 채점표는 요구조건 4 장의 A~E 100 점 기준.
const fs = require('fs');
const path = require('path');
const pptxgen = require('pptxgenjs');
const { applyTheme } = require(process.env.APPLY_THEME || './apply_theme.js');

const ROOT = path.resolve(__dirname, '..', '..');
const R = JSON.parse(fs.readFileSync(path.join(__dirname, 'results.json'), 'utf8'));
const MEDIA = path.join(ROOT, 'media');
const img = (name) => { const p = path.join(MEDIA, name); return fs.existsSync(p) ? p : null; };
const REP = R.rep, RPT = R.repeat;

const THEME = {
  name: 'USV Ocean',
  headFontFace: 'Arial', bodyFontFace: 'Arial',
  colors: { dk1: '0B1F33', lt1: 'FFFFFF', dk2: '065A82', lt2: 'EAF2F8',
            accent1: '1C7293', accent2: 'F9A825', accent3: '2E7D32', accent4: 'C62828',
            accent5: '7B1FA2', accent6: '21295C', hlink: '1C7293', folHlink: '7B1FA2' },
};

const pres = new pptxgen();
pres.layout = 'LAYOUT_WIDE';            // 13.33 x 7.5 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.author = '박수훈'; pres.title = 'USV 자율운항 Term Project — haeyangnuri 7 구간';
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: 'DARK', background: { color: THEME.colors.dk1 },
  objects: [
    { placeholder: { options: { name: 'title', type: 'title', x: 0.7, y: 0.6, w: 11.9, h: 1.2, fontSize: 38, bold: true, color: C.background1, margin: 0, align: 'left' } } },
    { placeholder: { options: { name: 'body', type: 'body', x: 0.7, y: 1.9, w: 11.9, h: 4.5, fontSize: 18, color: C.background1, margin: 0 } } },
  ],
});
pres.defineSlideMaster({
  title: 'LIGHT', background: { color: THEME.colors.lt1 },
  objects: [
    { placeholder: { options: { name: 'title', type: 'title', x: 0.6, y: 0.35, w: 12.1, h: 0.9, fontSize: 28, bold: true, color: C.text2, margin: 0, align: 'left' } } },
    { text: { text: 'USV 자율운항 Term Project · haeyangnuri 7 구간 · 충남대 캡스톤디자인 2026-2 · 박수훈', options: { x: 0.6, y: 7.05, w: 10, h: 0.3, fontSize: 10, color: '8899AA', margin: 0 } } },
    { slideNumber: { x: 12.3, y: 7.05, w: 0.6, h: 0.3, fontSize: 10, color: '8899AA' } },
  ],
});

const box = (s, x, y, w, h, fill, text, opt = {}) => {
  s.addShape(pres.ShapeType.roundRect, { x, y, w, h, fill: { color: fill }, line: { color: fill }, rectRadius: 0.08, objectName: opt.name || text });
  s.addText(text, { x, y, w, h, fontSize: opt.fs || 13, bold: opt.bold !== false, color: opt.color || C.background1, align: 'center', valign: 'middle', isTextBox: true, margin: 0.05, objectName: (opt.name || text) + ' label' });
};
const arrow = (s, x1, y1, x2, y2, color) => s.addShape(pres.ShapeType.line, { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1) || 0.01, h: Math.abs(y2 - y1) || 0.01, line: { color: color || THEME.colors.dk2, width: 1.75, endArrowType: 'triangle' }, flipH: x2 < x1, flipV: y2 < y1, objectName: 'arrow' });
const stat = (s, x, y, w, big, label, color) => {
  s.addText(big, { x, y, w, h: 0.8, fontSize: 32, bold: true, color: color || C.accent1, align: 'center', isTextBox: true, margin: 0, objectName: 'stat ' + label });
  s.addText(label, { x, y: y + 0.8, w, h: 0.4, fontSize: 11, color: '556677', align: 'center', isTextBox: true, margin: 0, objectName: 'stat label ' + label });
};
const bullets = (arr, fs = 14) => arr.map((t) => ({ text: t, options: { bullet: true, breakLine: true, fontSize: fs, paraSpaceAfter: 5 } }));
const hdr = (t) => ({ text: t, options: { bold: true, fill: { color: THEME.colors.dk2 }, color: 'FFFFFF', align: 'center' } });
const caption = (s, x, y, w, t) => s.addText(t, { x, y, w, h: 0.3, fontSize: 10, color: '667788', align: 'center', isTextBox: true, margin: 0, objectName: 'cap ' + t.slice(0, 20) });

// ---------- 1. 표지 + GitHub ----------
pres.addSection({ title: '소개' });
{
  const s = pres.addSlide({ masterName: 'DARK', sectionTitle: '소개' });
  s.addText('USV 자율운항 Term Project', { placeholder: 'title' });
  s.addText('해양누리공원 KABOAT 종합임무 7 구간 — 항로추종 · 위치유지 · 옆걸음 도킹 · 탐색 · 장애물회피 · 종료  (VRX · WAM-V 3 추진기 · ROS 2 Humble)', { x: 0.7, y: 1.75, w: 12, h: 0.7, fontSize: 17, color: 'CADCFC', isTextBox: true, margin: 0, objectName: 'subtitle' });
  s.addShape(pres.ShapeType.roundRect, { x: 0.7, y: 2.7, w: 7.2, h: 1.1, fill: { color: THEME.colors.dk2 }, line: { color: THEME.colors.dk2 }, rectRadius: 0.1, objectName: 'github box' });
  s.addText([{ text: 'GitHub  ', options: { bold: true, color: 'CADCFC' } }, { text: R.github, options: { hyperlink: { url: R.github }, color: 'FFFFFF', bold: true } }],
    { x: 0.9, y: 2.7, w: 6.9, h: 1.1, fontSize: 15, valign: 'middle', isTextBox: true, margin: 0, objectName: 'github link' });
  s.addText([
    { text: '박수훈', options: { bold: true, fontSize: 20, breakLine: true } },
    { text: '충남대학교 자율운항시스템공학과 · 캡스톤디자인 2026-2', options: { fontSize: 14, breakLine: true } },
    { text: '2026. 12. 16.  텀프로젝트 발표', options: { fontSize: 14, color: 'CADCFC' } },
  ], { x: 0.7, y: 4.2, w: 7.2, h: 1.6, color: C.background1, isTextBox: true, margin: 0, objectName: 'author' });
  const f = img('frames/dock_sway.png') || img('trajectory_haeyang.png');
  if (f) s.addImage({ path: f, x: 8.3, y: 2.3, w: 4.4, h: 3.74, objectName: 'cover image' });
  s.addText(`레포에 포함: 소스코드 · 시연 영상(${R.video}) · 발표자료 · README(ROS 2/Simulink 실행법, 파일별 기능) · docs/agent_log.md · 5 회 반복 집계`, { x: 0.7, y: 6.4, w: 12, h: 0.4, fontSize: 12, color: '8FA8C8', isTextBox: true, margin: 0, objectName: 'repo note' });
}

// ---------- 2. 과제: 7 구간 ----------
pres.addSection({ title: '과제' });
{
  const s = pres.addSlide({ masterName: 'LIGHT', sectionTitle: '과제' });
  s.addText('과제: 공식 월드 haeyangnuri 에서 7 구간을 사람 개입 없이 한 번에', { placeholder: 'title' });
  const rows = [
    ['①', '항로추종', '적·녹 게이트 6 쌍(폭 9 m) 중앙 통과', THEME.colors.accent1],
    ['②⑤', '위치유지 WP1·WP2', '반경 5 m · ≤0.1 m/s · 5 s 정지 (부표 접촉 없이)', THEME.colors.accent2],
    ['③', '도킹', '지정 표식(색·모양) 베이에 순수 옆걸음 진입 · 선수각 오차 ≤5°', THEME.colors.accent5],
    ['④', '탐색', '빨강·초록 우현(시계) · 노랑 좌현(반시계) 반경 5 m 1 회전', THEME.colors.accent3],
    ['⑥', '장애물회피', '차단벽 4 열 남·북 교대 통로 무접촉, 가상경계 이탈 금지', THEME.colors.accent4],
    ['⑦', '종료', '종료 게이트(동 −70) 통과 — 15 분 안에, 접촉 1 회당 +30 s', THEME.colors.accent6],
  ];
  rows.forEach(([n, t, d, col], i) => {
    const y = 1.4 + i * 0.88;
    s.addShape(pres.ShapeType.ellipse, { x: 0.6, y, w: 0.62, h: 0.62, fill: { color: col }, line: { color: col }, objectName: 'num ' + t });
    s.addText(n, { x: 0.6, y, w: 0.62, h: 0.62, fontSize: 13, bold: true, color: 'FFFFFF', align: 'center', valign: 'middle', isTextBox: true, margin: 0, objectName: 'num label ' + t });
    s.addText([{ text: t, options: { bold: true, fontSize: 14, breakLine: true } }, { text: d, options: { fontSize: 11, color: '334455' } }],
      { x: 1.4, y: y - 0.05, w: 4.9, h: 0.8, isTextBox: true, margin: 0, valign: 'top', objectName: 'mission ' + t });
  });
  const f = img('trajectory_haeyang.png');
  if (f) s.addImage({ path: f, x: 6.5, y: 1.3, w: 6.3, h: 5.3, objectName: 'course map' });
  caption(s, 6.5, 6.65, 6.3, '대표 주행 궤적 (위성지도 위, 상태별 색) · 출발 (동 0, 북 −32) → 종료 게이트 (동 −70, 북 −39)');
  s.addText('입력: GPS · IMU · LiDAR · 카메라   출력: 선미 좌/우 + 선수추진기 3 개 추력', { x: 0.6, y: 6.75, w: 5.8, h: 0.3, fontSize: 11, color: '556677', isTextBox: true, margin: 0, objectName: 'io' });
}

// ---------- 3. 시스템 구성·환경 ----------
pres.addSection({ title: '알고리즘' });
{
  const s = pres.addSlide({ masterName: 'LIGHT', sectionTitle: '알고리즘' });
  s.addText('시스템 구성: 인지 → 판단 → 제어 (ROS 2 노드) · 개발 환경과 제약', { placeholder: 'title' });
  box(s, 0.6, 1.4, 12.1, 0.7, THEME.colors.accent6, 'Gazebo Garden + VRX · 교수님 월드 haeyangnuri.sdf · 교수님 배 wamv_term_lite.urdf (GPS · IMU · 선미 2 + 선수 1 추진기 · 접촉 센서)', { fs: 12 });
  const nodes = [
    ['localization_node', 'GPS+IMU → ENU 위치·선수각·속도\n안테나 −0.85 m 보정 → /usv/odom', THEME.colors.dk2],
    ['virtual_sensors_node', '월드 기하 + 자선 위치로\n2D LiDAR 72 빈 · 표식 검출 합성', THEME.colors.accent1],
    ['mission_haeyang_node', '상태기계 12 상태 · LOS · VFH\n표식 투표 · 3 자유도 정지 · 옆걸음', THEME.colors.accent2],
    ['controller_node', 'u·v·r 명령 → 3 추진기 추력\n전진 PI+FF · 선회 P · 횡 PI', THEME.colors.accent3],
  ];
  nodes.forEach(([n, d, col], i) => {
    const x = 0.6 + i * 3.1;
    box(s, x, 2.75, 2.8, 0.55, col, n, { fs: 12 });
    s.addText(d, { x, y: 3.35, w: 2.8, h: 0.8, fontSize: 10.5, color: '334455', align: 'center', isTextBox: true, margin: 0, objectName: 'desc ' + n });
    if (i < 3) arrow(s, x + 2.8, 3.0, x + 3.1, 3.0);
  });
  arrow(s, 2.0, 2.1, 2.0, 2.75); arrow(s, 11.3, 2.75, 11.3, 2.1);
  s.addText('센서 토픽 ↓', { x: 2.1, y: 2.2, w: 1.5, h: 0.3, fontSize: 10, color: '667788', isTextBox: true, margin: 0, objectName: 'lbl sensors' });
  s.addText('/wamv/thrusters/{left,right,bow}/thrust ↑', { x: 7.3, y: 2.2, w: 3.8, h: 0.3, fontSize: 10, color: '667788', align: 'right', isTextBox: true, margin: 0, objectName: 'lbl thrust' });
  s.addText([
    { text: '개발 환경', options: { bold: true, fontSize: 14, color: THEME.colors.dk2, breakLine: true } },
    ...bullets([
      'MacBook (M4 Pro, 24 GB) — Windows/WSL 없음 → Docker 에 Ubuntu 22.04 + ROS 2 Humble + Gazebo Garden + VRX 직접 빌드 (arm64)',
      'gz-sim 7.0.0 Thruster 가 VRX <topic> 을 무시 → 추력 브리지(thrust_bridge3.yaml) 로 3 추진기 연결',
      'run_all.sh 한 줄로 빌드 → URDF 생성 → 월드·노드 실행 → 배 풀기 (ROS_DOMAIN_ID 7 · GZ_PARTITION hy1)',
    ], 12),
  ], { x: 0.6, y: 4.35, w: 6.0, h: 2.6, isTextBox: true, margin: 0, color: C.text1, valign: 'top', objectName: 'env' });
  s.addText([
    { text: '제약과 대응 (정직하게)', options: { bold: true, fontSize: 14, color: THEME.colors.accent4, breakLine: true } },
    ...bullets([
      'GPU 없는 소프트웨어 렌더링에서 Gazebo LiDAR·카메라 불가 (ogre2 출력 0 · ogre ~1 Hz 시뮬 정지)',
      '→ 월드 배치 + GPS/IMU 자선 위치로 LiDAR·표식 검출을 기하학적으로 합성하는 가상 센서 노드 사용',
      'GNSS·IMU·3 추진기·유체역학·파랑·접촉(/vrx/contacts)은 Gazebo 실제 시뮬레이션 그대로',
      '실제 센서 노드(lidar_node·camera_node)도 같은 토픽으로 구현 → GPU PC 에서 virtual_sensors:=false',
    ], 12),
  ], { x: 6.9, y: 4.35, w: 5.9, h: 2.6, isTextBox: true, margin: 0, color: C.text1, valign: 'top', objectName: 'constraints' });
}

// ---------- 4. 인지 ----------
{
  const s = pres.addSlide({ masterName: 'LIGHT', sectionTitle: '알고리즘' });
  s.addText('인지(Perception): LiDAR 히스토그램 · 표식 검출 → 베이 투표', { placeholder: 'title' });
  s.addText([
    { text: 'LiDAR → LaserScan (72 빔 · 5° · 40 m)', options: { bold: true, fontSize: 14, color: THEME.colors.dk2, breakLine: true } },
    ...bullets([
      '실제: 점군에서 수면 반사·자기 선체 제거 후 방위별 최소 거리 (lidar_node)',
      '가상: 월드 SDF 의 부표(원)·차단벽(22×0.9 m 상자)·도크 벽에 레이캐스팅 + 잡음 0.05 m',
      '판단 노드는 어느 쪽이든 같은 토픽 /usv/scan 만 본다',
    ], 12),
    { text: ' ', options: { breakLine: true } },
    { text: '카메라 → 표식 검출 JSON {shape, color, cx, cy}', options: { bold: true, fontSize: 14, color: THEME.colors.dk2, breakLine: true } },
    ...bullets([
      '실제: HSV 색 분할 → 외곽선 → 꼭짓점 수·원형도로 삼각형/사각형/원 분류 (camera_node)',
      '가상: 표식 위치·법선을 핀홀 투영(640×360, HFOV 80°), 시야·거리·정면 검사',
      `베이 식별: 베이 3 개의 예측 화소 x = W/2 − f·tan(상대방위) 와 지정 표식 cx 를 비교 → 가장 가까운 베이에 투표, ≥10 표면 확정 (대표 주행: 베이 ${REP.dock_bay} 에 ${REP.dock_votes} 표)`,
    ], 12),
  ], { x: 0.6, y: 1.4, w: 7.3, h: 5.5, isTextBox: true, margin: 0, color: C.text1, valign: 'top', objectName: 'perception text' });
  const f = img('frames/dock_look.png');
  if (f) s.addImage({ path: f, x: 8.6, y: 1.4, w: 3.9, h: 3.3, objectName: 'perception image' });
  caption(s, 8.2, 5.75, 4.6, '대기선에서 북쪽 도크를 보며 표식 투표 (가상 카메라 검출 → 베이 2)');
  s.addText('측위: WGS84 → ECEF → ENU, 안테나가 선체 중심 뒤 0.85 m 라 선수각으로 보정 (요구조건 7-1)', { x: 8.2, y: 6.15, w: 4.6, h: 0.7, fontSize: 11, color: C.text1, isTextBox: true, margin: 0.05, fill: { color: THEME.colors.lt2 }, objectName: 'loc note' });
}

// ---------- 5. 판단 ----------
{
  const s = pres.addSlide({ masterName: 'LIGHT', sectionTitle: '알고리즘' });
  s.addText('판단(Guidance): 상태기계 12 상태 — 구간별 전략', { placeholder: 'title' });
  const st = [['GATES', '1976d2'], ['WP1', 'f9a825'], ['DOCK_LOOK', '7b1fa2'], ['DOCK_ALIGN', '7b1fa2'], ['DOCK_SWAY', 'ad1457'], ['DOCKED', 'ad1457'], ['DOCK_EXIT', '7b1fa2'], ['SEARCH', '2e7d32'], ['WP2', 'f9a825'], ['OBS', 'c62828'], ['GOAL', '8d6e63'], ['DONE', '616161']];
  st.forEach(([n, col], i) => { const x = 0.6 + i * 1.02; box(s, x, 1.4, 0.95, 0.5, col, n, { fs: 9 }); if (i < 11) arrow(s, x + 0.95, 1.65, x + 1.02, 1.65); });
  s.addText('어느 항해 상태에서든: 25 s 접근 정체 또는 전진 명령 중 8 s 정지(걸림) → ESCAPE(6 s 후진·선회) 후 복귀', { x: 0.6, y: 1.95, w: 12.1, h: 0.3, fontSize: 10.5, color: '556677', isTextBox: true, margin: 0, objectName: 'escape note' });
  s.addText([
    { text: '① 항로추종', options: { bold: true, fontSize: 13, color: THEME.colors.dk2, breakLine: true } },
    ...bullets(['게이트 중심 6 점을 LOS 로, 3 m 안에 들면 다음 게이트 겨냥 → S 자 코스를 부드럽게', '통과 판정: 게이트 선을 북으로 넘고 중심 ±4.5 m (대표 주행 x 오차 ≤1.05 m)'], 11),
    { text: '②⑤ 위치유지', options: { bold: true, fontSize: 13, color: THEME.colors.dk2, breakLine: true } },
    ...bullets(['정지점 = 부표 남쪽 4 m (선수 돌출 2.45 m + 여유). 6 m 밖 회피 순항 → LOS 감속 접근(v ≤ 0.35·d)', '2.5 m 안에서 3 자유도 PD 정지(선수추진기 횡 성분, 불감대 0.25 m) — 5 m·0.1 m/s 가 6 s 이어지면 성공'], 11),
    { text: '③ 도킹', options: { bold: true, fontSize: 13, color: THEME.colors.dk2, breakLine: true } },
    ...bullets(['WP1 부표를 동쪽 경유점 2 개로 비켜 대기선(북 15.5) 중앙 북향 정지 → 표식 투표 → 베이 앞 횡이동 → 선수각 0° 정렬', '옆걸음: 선수추진기 횡추력, 선수각 오차 >25° 정지 · >10° 반속 → 북 26 m 진입 → 3 s 정지 → 옆걸음 이탈'], 11),
  ], { x: 0.6, y: 2.35, w: 6.2, h: 4.6, isTextBox: true, margin: 0, color: C.text1, valign: 'top', objectName: 'guidance left' });
  s.addText([
    { text: '④ 탐색', options: { bold: true, fontSize: 13, color: THEME.colors.dk2, breakLine: true } },
    ...bullets(['부표마다 반경 5 m 원 위 12 점을 현재 방위각에서 시작해 규정 방향으로 LOS 추종', `방향은 방위각 누적으로 검증: 빨강 ${REP.search_sweep.red}° · 초록 ${REP.search_sweep.green}° (시계) · 노랑 +${REP.search_sweep.yellow}° (반시계)`], 11),
    { text: '⑥ 장애물회피 — VFH 축약판', options: { bold: true, fontSize: 13, color: THEME.colors.dk2, breakLine: true } },
    ...bullets(['진입 게이트 → 차단벽 사이 지그재그 경유점 7 개(북·남 통로 중앙) → 종료 게이트', '후보 방향 ±90°·5°: 비용 = |θ−목표| + 0.15|θ−이전| + 스침 + 여유거리 벌점(전방 12 m, 반폭 2.4 m)', '속도 = 0.8 × clip(여유/8, 0.25, 1); 정면 2.5 m 안이면 후진 · 가상경계 이탈은 기록에 플래그'], 11),
    { text: '왜 이렇게?', options: { bold: true, fontSize: 13, color: THEME.colors.accent4, breakLine: true } },
    ...bullets(['초안은 정지점 3 m·회피 없는 접근이었고 "성공" 로그에도 /vrx/contacts 에 부표 접촉이 찍힘 → 정지점 4 m·원거리 회피·경유점으로 접촉 0', '제자리 선회는 회전 중심이 선미 쪽이라 선체 중심이 1~2 m 쓸림 → 부표 근처는 먼저 선회 후 전진(pivot 25°)'], 11),
  ], { x: 7.0, y: 2.35, w: 5.8, h: 4.6, isTextBox: true, margin: 0, color: C.text1, valign: 'top', objectName: 'guidance right' });
}

// ---------- 6. 제어 ----------
{
  const s = pres.addSlide({ masterName: 'LIGHT', sectionTitle: '알고리즘' });
  s.addText('제어(Control): u·v·r 명령 → 3 추진기 추력', { placeholder: 'title' });
  box(s, 0.6, 1.7, 1.5, 0.55, THEME.colors.dk2, 'u_d, u', { fs: 12 });
  box(s, 2.5, 1.7, 2.7, 0.55, THEME.colors.accent1, '항력 FF  X_u·u_d + X_uu·u_d|u_d|', { fs: 10 });
  box(s, 2.5, 2.4, 2.7, 0.55, THEME.colors.accent1, 'PI  Kp 250 · Ki 40', { fs: 11 });
  box(s, 5.6, 2.05, 1.5, 0.55, THEME.colors.accent6, 'T_common', { fs: 12 });
  box(s, 0.6, 3.4, 1.5, 0.55, THEME.colors.dk2, 'r_d, r', { fs: 12 });
  box(s, 2.5, 3.4, 2.7, 0.55, THEME.colors.accent1, 'FF 300·r_d + P 900·(r_d − r)', { fs: 10 });
  box(s, 5.6, 3.4, 1.5, 0.55, THEME.colors.accent6, 'T_diff', { fs: 12 });
  box(s, 0.6, 4.6, 1.5, 0.55, THEME.colors.dk2, 'v_d, v', { fs: 12 });
  box(s, 2.5, 4.6, 2.7, 0.55, THEME.colors.accent1, 'FF 150·v_d + P 500·(v_d − v)', { fs: 10 });
  box(s, 5.6, 4.6, 1.5, 0.55, THEME.colors.accent6, 'F_bow', { fs: 12 });
  box(s, 7.9, 2.05, 2.5, 0.55, THEME.colors.accent3, 'F_L = T_c − T_d', { fs: 12 });
  box(s, 7.9, 3.4, 2.5, 0.55, THEME.colors.accent3, 'F_R = T_c + T_d', { fs: 12 });
  box(s, 7.9, 4.6, 2.5, 0.55, THEME.colors.accent3, 'F_B = −F_bow (우현 +)', { fs: 11 });
  box(s, 10.9, 2.05, 1.9, 0.55, THEME.colors.accent4, '±1200 N 포화', { fs: 10 });
  box(s, 10.9, 4.6, 1.9, 0.55, THEME.colors.accent4, '±400 N 포화', { fs: 10 });
  arrow(s, 2.1, 1.97, 2.5, 1.97); arrow(s, 2.1, 1.97, 2.5, 2.67); arrow(s, 5.2, 1.97, 5.6, 2.25); arrow(s, 5.2, 2.67, 5.6, 2.45);
  arrow(s, 2.1, 3.67, 2.5, 3.67); arrow(s, 5.2, 3.67, 5.6, 3.67); arrow(s, 2.1, 4.87, 2.5, 4.87); arrow(s, 5.2, 4.87, 5.6, 4.87);
  arrow(s, 7.1, 2.3, 7.9, 2.3); arrow(s, 7.1, 3.67, 7.9, 3.67); arrow(s, 7.1, 2.3, 7.9, 3.6); arrow(s, 7.1, 3.67, 7.9, 2.4); arrow(s, 7.1, 4.87, 7.9, 4.87);
  arrow(s, 10.4, 2.3, 10.9, 2.3); arrow(s, 10.4, 3.67, 10.9, 2.4); arrow(s, 10.4, 4.87, 10.9, 4.87);
  s.addText([
    ...bullets([
      '입력 /usv/cmd (Twist): 전진 u_d · 횡 v_d · 선회율 r_d  ·  출력 /wamv/thrusters/{left,right,bow}/thrust [N], 20 Hz, 명령 1 s 끊기면 0 N',
      '항력 계수 X_u 51.3 · X_uu 72.4 는 VRX WAM-V 값 → 정상상태 추력을 피드포워드로, PI 는 오차만. 선수추진기의 요 모멘트는 선회 루프(T_diff)가 상쇄',
      `옆걸음 결과: 선수각 오차 최대 ${REP.dock_herr_max}° · 평균 ${REP.dock_herr_mean}° · 전진 |u| ≤ ${REP.dock_u_max} m/s (규정 ≤5°, ≤0.25 m/s)`,
      'Simulink: ROS Toolbox Subscribe(/usv/odom, /usv/cmd) → 위 블록 → Publish(추진기 3 토픽). 게인은 mission_haeyang.yaml 과 동일',
    ], 11.5),
  ], { x: 0.6, y: 5.4, w: 12.1, h: 1.6, isTextBox: true, margin: 0, color: C.text1, valign: 'top', objectName: 'control text' });
}

// ---------- 7. 결과: 대표 주행 ----------
pres.addSection({ title: '결과' });
{
  const s = pres.addSlide({ masterName: 'LIGHT', sectionTitle: '결과' });
  s.addText(`결과: 7 구간 연속 완주 ${REP.mission_time_s.toFixed(0)} s · 접촉 ${REP.contacts} 건`, { placeholder: 'title' });
  const frames = [['frames/gates.png', '① 항로추종 (게이트 6/6)'], ['frames/dock_sway.png', '③ 옆걸음 도킹 (베이 2)'], ['frames/search.png', '④ 탐색 (우현·좌현 선회)'], ['frames/obs.png', '⑥ 장애물 지그재그']];
  frames.forEach(([f, cap], i) => {
    const x = 0.6 + (i % 2) * 4.25, y = 1.3 + Math.floor(i / 2) * 2.55;   // 확대 프레임 520x442 비율
    const p = img(f);
    if (p) s.addImage({ path: p, x, y, w: 2.6, h: 2.21, objectName: 'frame ' + cap });
    else s.addShape(pres.ShapeType.rect, { x, y, w: 2.6, h: 2.21, fill: { color: THEME.colors.lt2 }, line: { color: 'CCD6E0' }, objectName: 'frame ph ' + cap });
    s.addText(cap, { x, y: y + 2.23, w: 4.1, h: 0.28, fontSize: 11, bold: true, color: '334455', isTextBox: true, margin: 0, objectName: 'cap ' + cap });
  });
  stat(s, 9.3, 1.35, 3.5, `${REP.gates}/6`, '게이트 통과 (x 오차 ≤1.05 m)');
  stat(s, 9.3, 2.6, 3.5, `${REP.wp1_mean_d} / ${REP.wp2_mean_d} m`, '위치유지 평균 부표 거리 (6 s · ≤0.1 m/s)', THEME.colors.accent2);
  stat(s, 9.3, 3.85, 3.5, `${REP.dock_herr_max}°`, `옆걸음 선수각 오차 최대 · 베이 ${REP.dock_bay} 정답 (${REP.dock_votes} 표)`, THEME.colors.accent5);
  stat(s, 9.3, 5.1, 3.5, `${REP.contacts} 건`, `/vrx/contacts 접촉 · 장애물 최소 여유 ${REP.obs_min_clear} m · 경계 이탈 없음`, REP.contacts === 0 ? THEME.colors.accent3 : THEME.colors.accent4);
  const seg = REP.seg;
  s.addText(`영상 ${R.video} · 구간 시간 [s]: 항로 ${seg.GATES} · WP1 ${seg.WP1} · 도킹 ${seg.DOCK} · 탐색 ${seg.SEARCH} · WP2 ${seg.WP2} · 장애물 ${seg.OBS} · 종료 ${seg.GOAL}`, { x: 0.6, y: 6.6, w: 12.1, h: 0.35, fontSize: 10.5, color: '556677', isTextBox: true, margin: 0, objectName: 'seg times' });
}

// ---------- 8. 5 회 반복 ----------
{
  const s = pres.addSlide({ masterName: 'LIGHT', sectionTitle: '결과' });
  s.addText(`반복 시행 ${RPT.n} 회: 완주 ${RPT.done}/${RPT.n} · 임무 시간 ${RPT.time_mean.toFixed(1)} ± ${RPT.time_std.toFixed(1)} s`, { placeholder: 'title' });
  const rows = RPT.rows.length ? RPT.rows : [['—', '—', '—', '—', '—', '—', '—', '—', '—', '—', '—', '—']];
  s.addTable([
    [hdr('회'), hdr('완주'), hdr('시간 s'), hdr('게이트'), hdr('WP1'), hdr('도킹 (선수각 최대°)'), hdr('탐색'), hdr('WP2'), hdr('장애물'), hdr('경계 이탈'), hdr('접촉'), hdr('ESCAPE')],
    ...rows.map((r) => r.map((c, j) => ({ text: String(c), options: { align: 'center', bold: j === 0 } }))),
  ], { x: 0.6, y: 1.4, w: 12.1, colW: [0.6, 0.8, 1.1, 0.9, 0.8, 2.1, 0.9, 0.8, 1.0, 1.1, 0.9, 1.1], fontSize: 12, rowH: 0.42, border: { type: 'solid', color: 'CCD6E0', pt: 0.5 }, color: C.text1, objectName: 'repeat table' });
  s.addText([
    { text: '측정 방법', options: { bold: true, fontSize: 13, color: THEME.colors.dk2, breakLine: true } },
    ...bullets([`지정 표식 3 종 검증: ${R.three_color || ''}`], 11.5),
    ...bullets([
      'scripts/repeat_haeyang.sh 가 헤드리스로 N 회 실행, /usv/status(JSON)·/vrx/contacts 를 기록 → tools/analyze_haeyang.py 가 표를 만든다',
      '접촉은 시뮬레이터 접촉 토픽의 충돌 쌍(선체–물체) 을 2 s 간격으로 묶어 센다 — 자체 로그가 아니라 Gazebo 판정',
      '탐색 방향은 부표 둘레 방위각 누적(±360°), 옆걸음은 DOCK_SWAY 동안 선수각 오차 최대값, 경계는 구역 안에 들어온 뒤 이탈 여부',
    ], 11.5),
    { text: ' ', options: { breakLine: true } },
    { text: '관찰', options: { bold: true, fontSize: 13, color: THEME.colors.accent4, breakLine: true } },
    ...bullets([
      '시간 편차 ±0.6 s — 바람·파랑 0 의 결정적 시뮬레이션에 같은 코드·파라미터. 비결정성은 가상 LiDAR 잡음과 노드 타이밍뿐',
      '초기 반복(hy9·hy10)에서 WP2 접근 걸림·부표 접촉을 발견해 고쳤다 — "측정하지 않은 성공은 성공이 아니다" (docs/agent_log.md 2-7, 2-8)',
    ], 11.5),
  ], { x: 0.6, y: 4.2, w: 12.1, h: 2.8, isTextBox: true, margin: 0, color: C.text1, valign: 'top', objectName: 'repeat notes' });
}

// ---------- 9. GCS·Simulink·AI 활용·한계 ----------
{
  const s = pres.addSlide({ masterName: 'LIGHT', sectionTitle: '결과' });
  s.addText('GCS · Simulink/Stateflow 현황 · AI 에이전트 활용 · 한계', { placeholder: 'title' });
  const f = img('frames/gcs_panel.png');
  if (f) s.addImage({ path: f, x: 0.6, y: 1.4, w: 3.6, h: 5.1, objectName: 'gcs image' });
  caption(s, 0.6, 6.6, 3.6, 'GCS: 위성지도 항적 · 선수방향 · 모드 · ψ/u/v/추력 플롯');
  s.addText([
    { text: 'GCS (영상 오른쪽 칸)', options: { bold: true, fontSize: 13, color: THEME.colors.dk2, breakLine: true } },
    ...bullets(['Esri 위성 타일 위 실시간 항적 · 선체 아이콘이 실제 선수각으로 회전 · 현재 모드 = 상태기계 상태', 'ψ_cmd vs ψ · u_cmd vs u · v_cmd vs v · 추력 3 개를 1 Hz 로 갱신'], 11.5),
    { text: 'Simulink / Stateflow', options: { bold: true, fontSize: 13, color: THEME.colors.dk2, breakLine: true } },
    ...bullets([R.simulink_status || '기준 구현은 ROS 2 노드. 교수님 TP_manual 모델(ROS 2 Subscribe/Publish · Allocation · GCS) 위에 Stateflow 미션 차트와 유도·제어 블록을 얹는 작업은 MATLAB 설치 뒤 진행 (README 2 절)'], 11.5),
    { text: 'AI 에이전트 활용 (docs/agent_log.md)', options: { bold: true, fontSize: 13, color: THEME.colors.dk2, breakLine: true } },
    ...bullets(['Claude Code 가 초안을 쓰고 시뮬레이션 결과를 보며 고침 — 수정 사유 8 건 기록 (버전 차이·파일 형식 가정·좌표 부호·측정 누락 등)', '커밋 이력이 초안→최종 diff 의 원본'], 11.5),
    { text: '한계 · 다음 단계', options: { bold: true, fontSize: 13, color: THEME.colors.accent4, breakLine: true } },
    ...bullets(['인지 입력이 가상 센서 — 실제 센서 잡음·오검출은 GPU PC 에서 virtual_sensors:=false 로 검증 필요', '바람 0 조건. 외란 하 위치유지·옆걸음은 미검증', '탐색 구간이 전체 시간의 1/3 — 선회 속도 상향으로 단축 여지'], 11.5),
  ], { x: 4.4, y: 1.4, w: 8.4, h: 5.6, isTextBox: true, margin: 0, color: C.text1, valign: 'top', objectName: 'status text' });
}

// ---------- 10. 채점표 (요구조건 4 장 A~E) ----------
{
  const s = pres.addSlide({ masterName: 'LIGHT', sectionTitle: '결과' });
  s.addText('채점표 (자기 평가) — 요구조건 4 장 A~E 100 점 기준', { placeholder: 'title' });
  const SC = R.self_score || {};
  const rows = [
    ['A1 항로추종', 6, SC.A1 ?? 6, `게이트 ${REP.gates}/6 통과`],
    ['A2 위치유지 1', 4, SC.A2 ?? 4, `반경 5 m · 0.1 m/s · 6 s (평균 거리 ${REP.wp1_mean_d} m, 접촉 없음)`],
    ['A3 도킹', 8, SC.A3 ?? 8, `지정 표식 베이 ${REP.dock_bay} 에 옆걸음 진입 (선수각 오차 최대 ${REP.dock_herr_max}°)`],
    ['A4 탐색', 9, SC.A4 ?? 9, '3 부표 규정 방향 1 회전 (방위각 누적으로 확인)'],
    ['A5 위치유지 2', 4, SC.A5 ?? 4, `평균 거리 ${REP.wp2_mean_d} m, 접촉 없음`],
    ['A6 장애물회피', 9, SC.A6 ?? 9, `무접촉 통과 (최소 여유 ${REP.obs_min_clear} m), 경계 이탈 없음`],
    ['B 종합 (완주·3색·옆걸음·시간)', 20, SC.B ?? 18, `완주 ${REP.mission_time_s.toFixed(0)} s · 반복 ${RPT.done}/${RPT.n} · 3 색 표식 모두 정답 베이(${R.three_color || '초록·파랑·빨강'})`],
    ['C Stateflow·Simulink·3 추진기', 14, SC.C ?? 3, R.c_reason || '3 추진기 실사용 3 · 판단·제어가 파이썬 노드 (Simulink 미완)'],
    ['D GCS·실시간 플롯', 16, SC.D ?? 12, R.d_reason || '위성지도 항적·선수방향·모드 + 플롯 4 종 (파이썬 GCS, MATLAB 아님 → −4)'],
    ['E 저장소·재현·발표', 10, SC.E ?? 9, 'run_all.sh 원커맨드 · README · 영상 · agent_log · 10 분 발표'],
  ];
  const total = rows.reduce((a, r) => a + r[2], 0);
  s.addTable([
    [hdr('항목'), hdr('배점'), hdr('자기 평가'), hdr('근거')],
    ...rows.map(([m, p, g, why]) => [{ text: m, options: { bold: true } }, { text: String(p), options: { align: 'center' } }, { text: String(g), options: { align: 'center', bold: true, color: g === p ? THEME.colors.accent3 : THEME.colors.accent4 } }, why]),
    [{ text: '합계', options: { bold: true, fill: { color: THEME.colors.lt2 } } }, { text: '100', options: { align: 'center', bold: true, fill: { color: THEME.colors.lt2 } } }, { text: String(total), options: { align: 'center', bold: true, fill: { color: THEME.colors.lt2 }, color: THEME.colors.dk2 } }, { text: '가산점 F 는 시도하지 않음', options: { fill: { color: THEME.colors.lt2 } } }],
  ], { x: 0.6, y: 1.35, w: 12.1, colW: [2.8, 0.8, 1.1, 7.4], fontSize: 11, rowH: 0.42, valign: 'middle', border: { type: 'solid', color: 'CCD6E0', pt: 0.5 }, color: C.text1, objectName: 'rubric' });
  s.addText('근거 수치는 output/ 기록과 tools/analyze_haeyang.py 로 재현됩니다. 인지 입력이 가상 센서라는 점은 A 항목 판단 시 참고 바랍니다.', { x: 0.6, y: 6.55, w: 12.1, h: 0.4, fontSize: 11, italic: true, color: '667788', isTextBox: true, margin: 0, objectName: 'rubric note' });
}

(async () => {
  const out = path.join(MEDIA, 'presentation.pptx');
  fs.mkdirSync(MEDIA, { recursive: true });
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log('wrote', out);
})();
