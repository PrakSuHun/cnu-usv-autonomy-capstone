// 발표자료(10장) 생성 스크립트.  node tools/slides/make_slides.js  →  media/presentation.pptx
// 수치는 results.json, 그림은 media/ 에서 읽는다.
const fs = require('fs');
const path = require('path');
const pptxgen = require('pptxgenjs');
const { applyTheme } = require(process.env.APPLY_THEME || './apply_theme.js');

const ROOT = path.resolve(__dirname, '..', '..');
const R = JSON.parse(fs.readFileSync(path.join(__dirname, 'results.json'), 'utf8'));
const MEDIA = path.join(ROOT, 'media');
const img = (name) => { const p = path.join(MEDIA, name); return fs.existsSync(p) ? p : null; };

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
pres.author = '박수훈'; pres.title = 'USV 자율운항 Term Project';
const C = pres.SchemeColor;
const W = 13.33, H = 7.5;

// ---------- 레이아웃 ----------
pres.defineSlideMaster({
  title: 'DARK', background: { color: THEME.colors.dk1 },
  objects: [
    { placeholder: { options: { name: 'title', type: 'title', x: 0.7, y: 0.6, w: 11.9, h: 1.2, fontSize: 40, bold: true, color: C.background1, margin: 0, align: 'left' } } },
    { placeholder: { options: { name: 'body', type: 'body', x: 0.7, y: 1.9, w: 11.9, h: 4.5, fontSize: 18, color: C.background1, margin: 0 } } },
  ],
});
pres.defineSlideMaster({
  title: 'LIGHT', background: { color: THEME.colors.lt1 },
  objects: [
    { placeholder: { options: { name: 'title', type: 'title', x: 0.6, y: 0.35, w: 12.1, h: 0.9, fontSize: 30, bold: true, color: C.text2, margin: 0, align: 'left' } } },
    { text: { text: 'USV 자율운항 Term Project · 충남대 캡스톤디자인 2026-2 · 박수훈', options: { x: 0.6, y: 7.05, w: 9, h: 0.3, fontSize: 10, color: '8899AA', margin: 0 } } },
    { slideNumber: { x: 12.3, y: 7.05, w: 0.6, h: 0.3, fontSize: 10, color: '8899AA' } },
  ],
});

const box = (s, x, y, w, h, fill, text, opt = {}) => {
  s.addShape(pres.ShapeType.roundRect, { x, y, w, h, fill: { color: fill }, line: { color: fill }, rectRadius: 0.08, objectName: opt.name || text });
  s.addText(text, { x, y, w, h, fontSize: opt.fs || 13, bold: opt.bold !== false, color: opt.color || C.background1, align: 'center', valign: 'middle', isTextBox: true, margin: 0.05, objectName: (opt.name || text) + ' label' });
};
const arrow = (s, x1, y1, x2, y2, color) => s.addShape(pres.ShapeType.line, { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1) || 0.01, h: Math.abs(y2 - y1) || 0.01, line: { color: color || THEME.colors.dk2, width: 1.75, endArrowType: 'triangle' }, flipH: x2 < x1, flipV: y2 < y1, objectName: 'arrow' });
const stat = (s, x, y, w, big, label, color) => {
  s.addText(big, { x, y, w, h: 0.9, fontSize: 36, bold: true, color: color || C.accent1, align: 'center', isTextBox: true, margin: 0, objectName: 'stat ' + label });
  s.addText(label, { x, y: y + 0.9, w, h: 0.4, fontSize: 12, color: '556677', align: 'center', isTextBox: true, margin: 0, objectName: 'stat label ' + label });
};
const bullets = (arr, fs = 15) => arr.map((t) => ({ text: t, options: { bullet: true, breakLine: true, fontSize: fs, paraSpaceAfter: 6 } }));

// ---------- 1. 표지 + GitHub ----------
pres.addSection({ title: '소개' });
{
  const s = pres.addSlide({ masterName: 'DARK', sectionTitle: '소개' });
  s.addText('USV 자율운항 Term Project', { placeholder: 'title' });
  s.addText('이안 → 장애물 회피 → 위치 유지 → 도킹  (VRX · WAM-V · ROS 2 Humble)', { x: 0.7, y: 1.75, w: 11.9, h: 0.5, fontSize: 20, color: 'CADCFC', isTextBox: true, margin: 0, objectName: 'subtitle' });
  s.addShape(pres.ShapeType.roundRect, { x: 0.7, y: 2.7, w: 7.2, h: 1.1, fill: { color: THEME.colors.dk2 }, line: { color: THEME.colors.dk2 }, rectRadius: 0.1, objectName: 'github box' });
  s.addText([{ text: 'GitHub  ', options: { bold: true, color: 'CADCFC' } }, { text: R.github, options: { hyperlink: { url: R.github }, color: 'FFFFFF', bold: true } }],
    { x: 0.9, y: 2.7, w: 6.9, h: 1.1, fontSize: 16, valign: 'middle', isTextBox: true, margin: 0, objectName: 'github link' });
  s.addText([
    { text: '박수훈', options: { bold: true, fontSize: 20, breakLine: true } },
    { text: '충남대학교 자율운항시스템공학과 · 캡스톤디자인 2026-2', options: { fontSize: 14, breakLine: true } },
    { text: '2026. 12. 16.  텀프로젝트 발표', options: { fontSize: 14, color: 'CADCFC' } },
  ], { x: 0.7, y: 4.2, w: 7.2, h: 1.6, color: C.background1, isTextBox: true, margin: 0, objectName: 'author' });
  const f = img('frames/docked.png') || img('trajectory.png');
  if (f) s.addImage({ path: f, x: 8.3, y: 2.5, w: 4.5, h: 3.4, objectName: 'cover image' });
  s.addText('레포에 포함: 소스코드 · 시연 영상(media/demo.mp4) · 발표자료 · README(실행법/파일별 기능)', { x: 0.7, y: 6.4, w: 12, h: 0.4, fontSize: 12, color: '8FA8C8', isTextBox: true, margin: 0, objectName: 'repo note' });
}

// ---------- 2. 과제와 코스 ----------
pres.addSection({ title: '과제' });
{
  const s = pres.addSlide({ masterName: 'LIGHT', sectionTitle: '과제' });
  s.addText('과제: 사람 개입 없이 4개 임무를 연속 수행', { placeholder: 'title' });
  const rows = [
    ['①', '이안', '부두 베이에서 스스로 빠져나옴', 'GNSS · IMU', THEME.colors.accent5],
    ['②', '장애물 회피', '부표 36개 해역을 충돌 없이 통과', 'LiDAR', THEME.colors.accent1],
    ['③', '위치 유지', '지정 지점 반경 5 m 안에서 5 초 정지', 'GNSS · IMU', THEME.colors.accent2],
    ['④', '도킹', '도크 3베이 중 지정 표식(녹색 삼각형)을 찾아 접안', '카메라 · LiDAR', THEME.colors.accent3],
  ];
  rows.forEach(([n, t, d, sen, col], i) => {
    const y = 1.5 + i * 1.25;
    s.addShape(pres.ShapeType.ellipse, { x: 0.6, y, w: 0.7, h: 0.7, fill: { color: col }, line: { color: col }, objectName: 'num ' + t });
    s.addText(n, { x: 0.6, y, w: 0.7, h: 0.7, fontSize: 18, bold: true, color: 'FFFFFF', align: 'center', valign: 'middle', isTextBox: true, margin: 0, objectName: 'num label ' + t });
    s.addText([{ text: t, options: { bold: true, fontSize: 17, breakLine: true } }, { text: d, options: { fontSize: 13, color: '334455', breakLine: true } }, { text: '센서: ' + sen, options: { fontSize: 11, color: '778899' } }],
      { x: 1.5, y: y - 0.1, w: 4.6, h: 1.1, isTextBox: true, margin: 0, valign: 'top', objectName: 'mission ' + t });
  });
  const f = img('trajectory.png');
  if (f) s.addImage({ path: f, x: 6.4, y: 1.4, w: 6.4, h: 5.2, objectName: 'course map' });
  s.addText('코스: 출발 부두 → 부표 36개(10×8.8 m 격자, ±1 m) → 위치 유지 링(반경 5 m) → 3베이 도크 · sydney_regatta 월드 ENU 좌표', { x: 6.4, y: 6.6, w: 6.4, h: 0.35, fontSize: 10, color: '667788', isTextBox: true, margin: 0, objectName: 'map caption' });
}

// ---------- 3. 시스템 구성 ----------
pres.addSection({ title: '알고리즘' });
{
  const s = pres.addSlide({ masterName: 'LIGHT', sectionTitle: '알고리즘' });
  s.addText('시스템 구성: 인지 → 판단 → 제어, ROS 2 노드 5개', { placeholder: 'title' });
  box(s, 0.6, 1.5, 12.1, 0.8, THEME.colors.accent6, 'Gazebo Garden + VRX  ·  WAM-V (GPS · IMU · 좌/우 추진기)  ·  커스텀 코스 월드 usv_course.sdf', { fs: 14 });
  const nodes = [
    ['localization_node', 'GPS+IMU → ENU 위치·헤딩·속도\n/usv/odom', THEME.colors.dk2],
    ['virtual_sensors_node', '가상 LiDAR → /usv/scan\n가상 카메라 → /usv/placards', THEME.colors.accent1],
    ['mission_node', '상태기계 · LOS 유도 · VFH 회피\n표식→베이 매칭 · 시각 서보 → /usv/cmd', THEME.colors.accent2],
    ['controller_node', '속도·선회율 → 좌/우 추력(N)\n피드포워드 + PI', THEME.colors.accent3],
  ];
  nodes.forEach(([n, d, col], i) => {
    const x = 0.6 + i * 3.1;
    box(s, x, 3.0, 2.8, 0.6, col, n, { fs: 13 });
    s.addText(d, { x, y: 3.65, w: 2.8, h: 1.0, fontSize: 11, color: '334455', align: 'center', isTextBox: true, margin: 0, objectName: 'desc ' + n });
    if (i < 3) arrow(s, x + 2.8, 3.3, x + 3.1, 3.3);
  });
  arrow(s, 2.0, 2.3, 2.0, 3.0); arrow(s, 11.3, 3.0, 11.3, 2.3);
  s.addText('센서 토픽 ↓', { x: 2.1, y: 2.4, w: 1.5, h: 0.3, fontSize: 10, color: '667788', isTextBox: true, margin: 0, objectName: 'lbl sensors' });
  s.addText('/wamv/thrusters/*/thrust ↑', { x: 8.3, y: 2.4, w: 2.8, h: 0.3, fontSize: 10, color: '667788', align: 'right', isTextBox: true, margin: 0, objectName: 'lbl thrust' });
  s.addText([
    { text: '설계 원칙', options: { bold: true, fontSize: 15, breakLine: true } },
    ...bullets([
      '인지·판단·제어를 노드로 분리 — 각 노드는 토픽 인터페이스만 공유 (교체·단독 테스트 가능)',
      '실제 센서 노드(lidar_node, camera_node)와 가상 센서 노드는 출력 형식이 동일 → launch 인자 하나로 전환',
      '모든 파라미터(웨이포인트, 게인, 도크 좌표)는 config/mission.yaml 한 곳에서 관리',
      'use_sim_time 으로 모든 타이머·시간 한계를 시뮬레이션 시간 기준으로 동작',
    ], 13),
  ], { x: 0.6, y: 4.9, w: 12.1, h: 2.0, isTextBox: true, margin: 0, color: C.text1, valign: 'top', objectName: 'principles' });
}

// ---------- 4. 개발 환경과 제약 ----------
{
  const s = pres.addSlide({ masterName: 'LIGHT', sectionTitle: '알고리즘' });
  s.addText('개발 환경과 제약: Mac + Docker, GPU 없음', { placeholder: 'title' });
  s.addText([
    { text: '환경', options: { bold: true, fontSize: 16, color: THEME.colors.dk2, breakLine: true } },
    ...bullets([
      'MacBook (Apple M4 Pro, 24 GB) — Windows/WSL·MATLAB 없음',
      'Docker: Ubuntu 22.04 + ROS 2 Humble + Gazebo Garden + VRX(humble) 이미지 직접 빌드 (arm64)',
      'ros_gz 소스 빌드, gz-sim 7.0.0 Thruster <topic> 미지원 → 추력 브리지 추가',
      'noVNC 가상 데스크톱으로 GUI 확인, ffmpeg 로 화면 녹화',
    ], 13),
  ], { x: 0.6, y: 1.4, w: 6.0, h: 3.0, isTextBox: true, margin: 0, color: C.text1, valign: 'top', objectName: 'env' });
  s.addText([
    { text: '제약과 대응 (정직하게)', options: { bold: true, fontSize: 16, color: THEME.colors.accent4, breakLine: true } },
    ...bullets([
      'GPU LiDAR·카메라를 소프트웨어 렌더링(llvmpipe)으로 돌리면 ogre2: 출력 0, ogre: ~1 Hz, 시뮬 정지',
      '→ 월드 배치 + GPS/IMU 자선 위치로 LiDAR·카메라 출력을 기하학적으로 합성하는 가상 센서 노드 사용',
      'GNSS·IMU·추진기·선체 유체역학은 Gazebo 실제 시뮬레이션 그대로',
      '실제 센서 파이프라인(포인트클라우드 필터·HSV 형상 분류)도 구현·포함 → GPU PC 에서 virtual_sensors:=false',
    ], 13),
  ], { x: 6.9, y: 1.4, w: 5.9, h: 3.0, isTextBox: true, margin: 0, color: C.text1, valign: 'top', objectName: 'constraints' });
  const items = [['Gazebo', 'GNSS · IMU\n추진기 · 유체력 · 파랑', THEME.colors.accent3], ['가상 센서', '2D LiDAR 히스토그램\n표식 검출(색·형상)', THEME.colors.accent2], ['동일 인터페이스', 'LaserScan / JSON\n실제 센서 노드와 호환', THEME.colors.accent1]];
  items.forEach(([t, d, col], i) => {
    const x = 0.6 + i * 4.1;
    box(s, x, 4.5, 3.9, 0.55, col, t, { fs: 14 });
    s.addText(d, { x, y: 5.1, w: 3.9, h: 0.9, fontSize: 12, color: '334455', align: 'center', isTextBox: true, margin: 0, objectName: 'item ' + t });
  });
  s.addText('* 발표자료·README·영상 오버레이 모두에 "가상 센서" 사용을 명시했습니다.', { x: 0.6, y: 6.2, w: 12, h: 0.35, fontSize: 11, italic: true, color: '667788', isTextBox: true, margin: 0, objectName: 'note' });
}

// ---------- 5. 인지 ----------
{
  const s = pres.addSlide({ masterName: 'LIGHT', sectionTitle: '알고리즘' });
  s.addText('인지(Perception): 2D 장애물 히스토그램과 표식 검출', { placeholder: 'title' });
  s.addText([
    { text: 'LiDAR → LaserScan (72빔, 5° 간격, 40 m)', options: { bold: true, fontSize: 15, color: THEME.colors.dk2, breakLine: true } },
    ...bullets([
      '실제: 3D 포인트클라우드에서 수면 반사(z<−1.2 m)·자기 선체(<2 m) 제거 후 각도별 최소 거리',
      '가상: 부표(원 r=0.4)·부두/도크 블록(사각형)에 레이캐스팅 + 가우시안 잡음 0.05 m',
      '자유 공간은 range_max 초과값으로 표시 → mission_node 는 어느 쪽이든 동일하게 처리',
    ], 12),
    { text: ' ', options: { breakLine: true } },
    { text: '카메라 → 표식 검출 JSON', options: { bold: true, fontSize: 15, color: THEME.colors.dk2, breakLine: true } },
    ...bullets([
      '실제: HSV 색 분할(빨강/녹색/파랑/노랑) → 외곽선 → 꼭짓점 수·원형도·충실도로 삼각형/사각형/원/십자 분류',
      '가상: 표식 위치·법선을 핀홀 투영(수평 FOV 80°, 640×360), 시야·거리·정면 여부 검사',
      '출력: {shape, color, cx, cy, area} 목록 — 도킹 단계에서 베이 식별·시각 서보에 사용',
    ], 12),
  ], { x: 0.6, y: 1.4, w: 7.4, h: 5.4, isTextBox: true, margin: 0, color: C.text1, valign: 'top', objectName: 'perception text' });
  // 레이 팬 다이어그램
  const cx = 10.4, cy = 4.6;
  s.addShape(pres.ShapeType.ellipse, { x: cx - 0.25, y: cy - 0.25, w: 0.5, h: 0.5, fill: { color: THEME.colors.dk2 }, line: { color: THEME.colors.dk2 }, objectName: 'usv' });
  const hits = { 0: 1.3, 20: 1.3, '-40': 1.6 };      // 장애물에 막힌 빔 (각도 → 거리)
  let bi = 0;
  for (let a = -80; a <= 80; a += 20) {
    const r = hits[a] || 2.4;
    const rad = (a - 90) * Math.PI / 180;
    const x2 = cx + r * Math.cos(rad), y2 = cy + r * Math.sin(rad);
    s.addShape(pres.ShapeType.line, { x: Math.min(cx, x2), y: Math.min(cy, y2), w: Math.abs(x2 - cx) || 0.01, h: Math.abs(y2 - cy) || 0.01, line: { color: hits[a] ? THEME.colors.accent4 : 'B0C4D8', width: 1 }, flipH: x2 < cx, flipV: y2 < cy, objectName: 'ray' });
    if (hits[a]) s.addShape(pres.ShapeType.ellipse, { x: x2 - 0.15, y: y2 - 0.15, w: 0.3, h: 0.3, fill: { color: THEME.colors.accent2 }, line: { color: 'B36B00' }, objectName: 'buoy' + (bi++) });
  }
  s.addText('선체 기준 극좌표 히스토그램\n빨강 = 장애물 반사, 회색 = 자유 공간', { x: 8.3, y: 5.3, w: 4.4, h: 0.7, fontSize: 11, color: '556677', align: 'center', isTextBox: true, margin: 0, objectName: 'ray caption' });
  s.addText('표식 → 베이 매칭: 각 베이 표식의 예상 화소 x = W/2 − f·tan(상대방위) 와 검출 cx 를 비교해 가장 가까운 베이에 투표', { x: 8.0, y: 1.5, w: 4.9, h: 1.2, fontSize: 12, color: C.text1, isTextBox: true, margin: 0, fill: { color: THEME.colors.lt2 }, objectName: 'match note' });
}

// ---------- 6. 판단 ----------
{
  const s = pres.addSlide({ masterName: 'LIGHT', sectionTitle: '알고리즘' });
  s.addText('판단(Guidance): 상태기계 + LOS 유도 + VFH 회피', { placeholder: 'title' });
  const st = [['WAIT', '9e9e9e'], ['UNDOCK', '7b1fa2'], ['TRANSIT', '1976d2'], ['STATION', 'f9a825'], ['TO_DOCK', '0097a7'], ['ALIGN', 'e64a19'], ['APPROACH', 'c62828'], ['DOCKED', '2e7d32']];
  st.forEach(([n, col], i) => { const x = 0.6 + i * 1.55; box(s, x, 1.5, 1.35, 0.6, col, n, { fs: 12 }); if (i < 7) arrow(s, x + 1.35, 1.8, x + 1.55, 1.8); });
  const desc = ['', '직후진 12 m', 'WP 3개, 회피', '반경 5 m·8 s', '도크 전방 10 m', '헤딩 정렬·투표', '중심선 LOS·서보', 'x≥1.3 m 정지'];
  desc.forEach((d, i) => s.addText(d, { x: 0.6 + i * 1.55, y: 2.15, w: 1.35, h: 0.5, fontSize: 9.5, color: '556677', align: 'center', isTextBox: true, margin: 0, objectName: 'sd' + i }));
  s.addText([
    { text: 'VFH 식 회피 — 후보 방향 θ ∈ [−90°, 90°], 5° 간격', options: { bold: true, fontSize: 15, color: THEME.colors.dk2, breakLine: true } },
    ...bullets([
      '여유거리 clear(θ): 폭 2×2.8 m 통로 안에 들어오는 가장 가까운 장애물까지의 전방 거리',
      '비용 = |θ − 목표방위| + 0.15·|θ − 이전θ| + 0.8·스침(통로 밖 1.5 m 이내)',
      '  + 4 + 0.5·(7 − clear)  (clear < 7 m)   또는   1.2·(14 − clear)/7  (7 ≤ clear < 14 m)',
      '속도 = 순항 1.6 m/s × clip(clear/10, 0.3, 1); 목표가 60° 밖이면 ×0.3; 정면 3 m 이내면 후진',
    ], 12),
    { text: ' ', options: { breakLine: true } },
    { text: '도킹', options: { bold: true, fontSize: 15, color: THEME.colors.dk2, breakLine: true } },
    ...bullets([
      'ALIGN: 대기점에서 헤딩을 도크 축(1.0 rad)에 맞추고 6 s 동안 표식 투표(≥10표) → 베이 결정 (미검출 시 기본 베이 2)',
      'APPROACH: 베이 중심선 6 m 전방점 LOS + 표식 화소 오프셋 시각 서보(50 % 혼합), 베이 안쪽(x ≥ 1.3 m)에서 정지',
    ], 12),
  ], { x: 0.6, y: 2.8, w: 8.0, h: 4.1, isTextBox: true, margin: 0, color: C.text1, valign: 'top', objectName: 'guidance text' });
  const f = img('trajectory.png');
  if (f) s.addImage({ path: f, x: 8.9, y: 2.8, w: 4.0, h: 3.25, objectName: 'traj small' });
  s.addText('실제 주행 궤적 (상태별 색)', { x: 8.9, y: 6.1, w: 4.0, h: 0.3, fontSize: 10, color: '667788', align: 'center', isTextBox: true, margin: 0, objectName: 'traj cap' });
}

// ---------- 7. 제어 ----------
{
  const s = pres.addSlide({ masterName: 'LIGHT', sectionTitle: '알고리즘' });
  s.addText('제어(Control): 속도·선회율 → 좌/우 추력', { placeholder: 'title' });
  box(s, 0.6, 1.9, 1.6, 0.6, THEME.colors.dk2, 'v_des, v', { fs: 12 });
  box(s, 2.7, 1.9, 2.6, 0.6, THEME.colors.accent1, '항력 FF  X_u·v + X_uu·v|v|', { fs: 11 });
  box(s, 2.7, 2.7, 2.6, 0.6, THEME.colors.accent1, 'PI  Kp 250 · Ki 40', { fs: 11 });
  box(s, 5.8, 2.3, 1.6, 0.6, THEME.colors.accent6, 'T_common', { fs: 12 });
  box(s, 0.6, 3.9, 1.6, 0.6, THEME.colors.dk2, 'r_des, r', { fs: 12 });
  box(s, 2.7, 3.9, 2.6, 0.6, THEME.colors.accent1, 'FF 300·r_des + P 900·(r_des−r)', { fs: 10 });
  box(s, 5.8, 3.9, 1.6, 0.6, THEME.colors.accent6, 'T_diff', { fs: 12 });
  box(s, 8.2, 2.3, 2.4, 0.6, THEME.colors.accent3, 'T_left = T_c − T_d', { fs: 12 });
  box(s, 8.2, 3.9, 2.4, 0.6, THEME.colors.accent3, 'T_right = T_c + T_d', { fs: 12 });
  box(s, 11.1, 3.1, 1.7, 0.6, THEME.colors.accent4, '±1200 N 포화', { fs: 11 });
  arrow(s, 2.2, 2.2, 2.7, 2.2); arrow(s, 2.2, 2.2, 2.7, 3.0); arrow(s, 5.3, 2.2, 5.8, 2.5); arrow(s, 5.3, 3.0, 5.8, 2.7);
  arrow(s, 2.2, 4.2, 2.7, 4.2); arrow(s, 5.3, 4.2, 5.8, 4.2);
  arrow(s, 7.4, 2.6, 8.2, 2.6); arrow(s, 7.4, 4.2, 8.2, 4.2); arrow(s, 7.4, 2.6, 8.2, 4.1); arrow(s, 7.4, 4.2, 8.2, 2.7);
  arrow(s, 10.6, 2.6, 11.1, 3.3); arrow(s, 10.6, 4.2, 11.1, 3.5);
  s.addText([
    ...bullets([
      '입력 /usv/cmd (Twist): linear.x = 전진속도 설정값 [m/s], angular.z = 선회율 설정값 [rad/s] · 출력 /wamv/thrusters/{left,right}/thrust [N]',
      '항력 계수 X_u = 51.3, X_uu = 72.4 는 VRX WAM-V 모델 값 그대로 → 정상 상태 추력을 피드포워드로 즉시 공급, PI 는 오차만 보정',
      '명령이 1 s 이상 끊기면 추력 0 (안전 정지) · 20 Hz · 시뮬레이션 시간 기준',
      'MATLAB 이 없어 ROS 2 Python 노드로 구현. Simulink 로 옮길 때 ROS Toolbox Subscribe → 위 블록도 → Publish 로 1:1 대응',
    ], 12),
  ], { x: 0.6, y: 5.0, w: 12.1, h: 2.0, isTextBox: true, margin: 0, color: C.text1, valign: 'top', objectName: 'control text' });
}

// ---------- 8. 결과 ----------
pres.addSection({ title: '결과' });
{
  const s = pres.addSlide({ masterName: 'LIGHT', sectionTitle: '결과' });
  s.addText('결과: 4개 임무 연속 완주 (영상 media/demo.mp4)', { placeholder: 'title' });
  const frames = [['frames/td_undock.png', '① 이안'], ['frames/td_transit.png', '② 장애물 회피'], ['frames/td_station.png', '③ 위치 유지'], ['frames/td_docked.png', '④ 도킹 (베이 2)']];
  frames.forEach(([f, cap], i) => {
    const x = 0.6 + (i % 2) * 4.25, y = 1.4 + Math.floor(i / 2) * 2.75;
    const p = img(f);
    if (p) s.addImage({ path: p, x, y, w: 4.1, h: 2.3, objectName: 'frame ' + cap });
    else s.addShape(pres.ShapeType.rect, { x, y, w: 4.1, h: 2.3, fill: { color: THEME.colors.lt2 }, line: { color: 'CCD6E0' }, objectName: 'frame ph ' + cap });
    s.addText(cap, { x, y: y + 2.32, w: 4.1, h: 0.3, fontSize: 11, bold: true, color: '334455', isTextBox: true, margin: 0, objectName: 'cap ' + cap });
  });
  stat(s, 9.3, 1.4, 3.5, `${R.total_time_s.toFixed(0)} s`, '이안 시작 → 도킹 완료 (시뮬 시간)');
  stat(s, 9.3, 2.8, 3.5, `${R.station_mean_err_m.toFixed(2)} m`, `위치 유지 평균 오차 (${R.station_hold_s} s 유지)`, THEME.colors.accent2);
  stat(s, 9.3, 4.2, 3.5, `베이 ${R.dock_bay_selected}`, `표식 인식 ${R.dock_votes}표 → 정답 베이 ${R.dock_bay_correct} ✔`, THEME.colors.accent3);
  stat(s, 9.3, 5.6, 3.5, `${R.buoy_contacts}회`, `부표 접촉 추정 (최근접 ${R.buoy_min_dist_m} m)`, R.buoy_contacts === 0 ? THEME.colors.accent3 : THEME.colors.accent4);
}

// ---------- 9. 분석·한계 ----------
{
  const s = pres.addSlide({ masterName: 'LIGHT', sectionTitle: '결과' });
  s.addText('분석과 한계, 다음 단계', { placeholder: 'title' });
  s.addTable([
    [{ text: '단계', options: { bold: true, fill: { color: THEME.colors.dk2 }, color: 'FFFFFF' } }, { text: '소요(s)', options: { bold: true, fill: { color: THEME.colors.dk2 }, color: 'FFFFFF' } }, { text: '핵심 지표', options: { bold: true, fill: { color: THEME.colors.dk2 }, color: 'FFFFFF' } }],
    ['이안', `${R.undock_s}`, '12 m 직후진 후 선회, 부두 접촉 없음'],
    ['장애물 회피', `${R.transit_s}`, `웨이포인트 3/3 · 접촉 추정 ${R.buoy_contacts}회 · 최근접 ${R.buoy_min_dist_m} m`],
    ['위치 유지', `${R.station_s}`, `반경 5 m 내 ${R.station_hold_s} s · 평균 오차 ${R.station_mean_err_m} m`],
    ['도킹', `${R.dock_s}`, `베이 ${R.dock_bay_selected} 선택(정답) · 중심선 오차 ${R.dock_centerline_err_m} m`],
  ], { x: 0.6, y: 1.4, w: 6.6, colW: [1.4, 0.9, 4.3], fontSize: 12, border: { type: 'solid', color: 'CCD6E0', pt: 0.5 }, color: C.text1, objectName: 'metrics table' });
  s.addText([
    { text: '한계', options: { bold: true, fontSize: 15, color: THEME.colors.accent4, breakLine: true } },
    ...bullets([
      '인지 입력이 가상 센서(월드 기하 + GPS 위치) — 실제 센서 잡음·오검출은 검증 못 함',
      '부표 간격 8 m 이하에서는 VFH 국소 최소(맴돌기)가 재현됨 → 간격 10×8.8 m 로 조정하고 통로 경유점·탈출 안전장치로 해결 (최종 접촉 ' + R.buoy_contacts + '회)',
      '바람 0 m/s 조건; 외란 하의 위치 유지는 미검증',
    ], 12),
    { text: ' ', options: { breakLine: true } },
    { text: '다음 단계', options: { bold: true, fontSize: 15, color: THEME.colors.accent3, breakLine: true } },
    ...bullets([
      'GPU PC(WSL2)에서 virtual_sensors:=false 로 실제 LiDAR·카메라 파이프라인 검증',
      '회피: 속도-곡률 제약을 고려한 DWA 로 교체, 부표 군집 클러스터링',
      '위치 유지: 바람·조류 외란 추가, 피드포워드 보상',
    ], 12),
  ], { x: 7.5, y: 1.4, w: 5.3, h: 5.4, isTextBox: true, margin: 0, color: C.text1, valign: 'top', objectName: 'limits' });
  s.addText(`시뮬레이션 실시간 비율(RTF) ≈ ${R.rtf} · 지형 메시 제외 월드(usv_course_lite)에서 녹화 — 지형 포함 월드는 GUI 렌더링이 4 s/프레임으로 느려 영상용으로 부적합`, { x: 0.6, y: 4.3, w: 6.6, h: 0.9, fontSize: 11, color: '556677', isTextBox: true, margin: 0, objectName: 'rtf note' });
}

// ---------- 10. 채점표 ----------
{
  const s = pres.addSlide({ masterName: 'LIGHT', sectionTitle: '결과' });
  s.addText('채점표 (자기 평가)', { placeholder: 'title' });
  const avoidScore = Math.max(0, 25 - R.buoy_contacts * 3);
  const rows = [
    ['① 이안', 20, 20, '부두 베이에서 사람 개입 없이 이탈, 접촉 없음'],
    ['② 장애물 회피', 25, avoidScore, `36개 해역 통과, 접촉 ${R.buoy_contacts}회 · 최근접 ${R.buoy_min_dist_m} m (접촉 시 −3점/회)`],
    ['③ 위치 유지', 20, 20, `반경 5 m 내 ${R.station_hold_s} s 유지, 평균 오차 ${R.station_mean_err_m} m`],
    ['④ 도킹', 25, R.dock_bay_selected === R.dock_bay_correct ? 20 : 8, `표식 인식으로 정답 베이 접안 (−5: 카메라 입력이 가상 센서)`],
    ['코드·문서', 10, 9, 'README(실행법·파일별 기능), 커스텀 월드, 재현 가능한 Docker 환경'],
  ];
  const total = rows.reduce((a, r) => a + r[2], 0);
  const hdr = (t) => ({ text: t, options: { bold: true, fill: { color: THEME.colors.dk2 }, color: 'FFFFFF', align: 'center' } });
  s.addTable([
    [hdr('임무'), hdr('배점'), hdr('자기 평가'), hdr('근거')],
    ...rows.map(([m, p, g, why]) => [{ text: m, options: { bold: true } }, { text: String(p), options: { align: 'center' } }, { text: String(g), options: { align: 'center', bold: true, color: g === p ? THEME.colors.accent3 : THEME.colors.accent4 } }, why]),
    [{ text: '합계', options: { bold: true, fill: { color: THEME.colors.lt2 } } }, { text: '100', options: { align: 'center', bold: true, fill: { color: THEME.colors.lt2 } } }, { text: String(total), options: { align: 'center', bold: true, fill: { color: THEME.colors.lt2 }, color: THEME.colors.dk2 } }, { text: '', options: { fill: { color: THEME.colors.lt2 } } }],
  ], { x: 0.6, y: 1.4, w: 12.1, colW: [2.0, 1.0, 1.3, 7.8], fontSize: 13, rowH: 0.55, valign: 'middle', border: { type: 'solid', color: 'CCD6E0', pt: 0.5 }, color: C.text1, objectName: 'rubric' });
  s.addText('감점 근거는 영상·로그(media/mission_log.csv)·tools/analyze_run.py 로 재현할 수 있습니다.', { x: 0.6, y: 6.3, w: 12.1, h: 0.4, fontSize: 11, italic: true, color: '667788', isTextBox: true, margin: 0, objectName: 'rubric note' });
}

(async () => {
  const out = path.join(MEDIA, 'presentation.pptx');
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log('wrote', out);
})();
