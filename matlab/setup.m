%% setup.m — 모델 준비 스크립트 (요구조건 8-1 의 2 번). 경로·파라미터를 한 번에 올린다.
%
%   >> cd matlab; setup           % 그 뒤 TP_auto_vrx.slx 를 열고 Run (없으면 build_tp_auto 가 만든다)
%
%   좌표 규약 — 교수님 TP_manual 과 같은 NED (x_n 북, y_n 동, psi 북에서 시계방향 +).
%   미션 지점은 요구조건 3 장(ENU: 동 x, 북 y)의 숫자를 NED [북 동] 순서로 적는다.
%   파이썬 쪽(mission_haeyang.yaml)과 같은 값이어야 한다.

here = fileparts(mfilename('fullpath'));
repo = fileparts(here);
addpath(here);
addpath(fullfile(repo, 'official', '_tools'));                         % tidy_model · paint_roles · export_diagram …
addpath(fullfile(repo, 'official', '60-텀프로젝트', 'TP_manual'));     % TP_manual_setup · TP_gcs · 버스 변환 함수
addpath(fullfile(repo, 'official', '60-텀프로젝트', 'TP_haeyang'));    % haeyang_points

%% 1. 교수님 공통 설정 (시간·원점·추진기 배치·GCS·ROS Domain)
TP_manual_setup;            % Ts_tp 0.05, lat0_tp/lon0_tp, alloc_prm, d_gps, animate*, gcs_*, ros_domain_id '7'
T_end_tp = 900;

%% 2. 미션 지점 [북 동] (m) — 요구조건 3 장
gates_tp  = [-26.0  0.0; -20.5  2.6; -15.0  2.6; -9.5  0.0; -4.0 -2.6;  1.5 -2.6];   % 게이트 중심 6 (남→북)
wp1_tp    = [ 10.0  0.0];
wp2_tp    = [-14.0 -20.0];
wp2via_tp = [  0.0 -28.0];                 % 노랑 부표 → WP2 사이 경유점 (장애물 구역 모서리 회피)
dock_tp   = [22.5 29.8 15.5 26.0];         % 입구 북 · 뒷벽 북 · 대기선 북 · 진입 완료 북
bayx_tp   = [-8.6 0.0 8.6];                % 베이 중심 동 (서 파랑네모 · 중 초록원 · 동 빨강삼각)
lookvia_tp= [7.5 5.5; 13.0 5.5];           % WP1 → 대기선 경유점 2 개 [북 동]
search_tp = [28.0 -31.0  -1;               % 빨강  (우현 = 시계 = -1)
             23.0 -57.0  -1;               % 초록
              7.0 -42.0  +1];              % 노랑  (좌현 = 반시계 = +1)
obs_tp    = [-15.0 -30.0; -16.5 -34.5; -27.0 -39.0; -37.0 -44.0; -27.0 -49.0; -16.5 -54.0; -27.0 -59.0; -37.0 -64.0];
goal_tp   = [-39.0 -70.0];
bound_tp  = [-46.0 -8.0 -70.0 -30.0];      % 북최소 북최대 동최소 동최대

%  유지 8 s — 요구조건은 5 s 지만 유도가 보는 속력(GPS 위치 미분 + 필터)이 참값보다 늦게 따라간다.
%  6 s 로 두면 참값 속력 기준 연속 유지가 4.8 s 로 모자란 실행이 있었다 (2026-12-15 sl_g1) → 여유 3 s
%  판정·거동 숫자: 반경 5 m · 0.1 m/s · 유지 8 s · 정지점 4 m · 경유 반경 2.5 m · 탐색 반경 5 m · 12 점 · 옆걸음 0.4 m/s
mission_prm = [5.0 0.1 8.0 4.0 2.5 5.0 12 0.4 1.5 0.8 1.2 0.6];
%               r_st v_st t_hold stand wp_r  s_r  s_n sway  v_cr v_sl kp_h r_max

%% 3. 제어 게인 (controller_node 와 동일)
ctrl_prm = [51.3 72.4 250 40 400 900 300 1200 500 150 400];
%            X_u  X_uu kp_u ki_u i_lim kp_r kff_r X_max kp_v kff_v Y_max

%% 4. 지정 표식 (채점 시 지정) — 1 blue:square · 2 green:circle · 3 red:triangle
dock_target_tp = 2;

fprintf('[setup] 경로·파라미터 준비 완료. ROS_DOMAIN_ID = %s\n', ros_domain_id);
