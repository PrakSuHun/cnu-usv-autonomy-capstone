% test_guide_offline.m — Simulink 없이 유도 함수(guide_fcn.m)를 끝까지 돌려 보는 오프라인 검증 (MATLAB · GNU Octave 공용)
%
%   >> cd matlab; test_guide_offline
%
%   간단한 1 차 응답 운동학 모델(속도·선회율 명령을 0.3 비율로 추종)과 "가짜 Stateflow"(done == mode 면 다음 상태)로
%   GATES → … → DONE 까지 모드 전이 시각과 궤적을 찍는다. 인지 입력은 장애물 없음(front_min 99, avoid_rel = 목표 상대방위),
%   표식은 DOCK_LOOK 에서 지정 베이가 보이는 것으로 둔다. 결과: img/offline_track.png, 콘솔에 전이 시각.
%   (2026-12-15 Octave 11.3: 11 전이 모두 통과, 425 s 에 종료 게이트 (-70.2, -38.1) 도달)

here = fileparts(mfilename('fullpath'));
addpath(here);
run(fullfile(here, 'setup.m'));
% guide_fcn.m 의 함수 이름은 Guide (Simulink 블록 이름) — 파일 이름과 달라 복사본으로 부른다
tmp = tempname; mkdir(tmp); copyfile(fullfile(here, 'guide_fcn.m'), fullfile(tmp, 'Guide.m')); addpath(tmp);

Ts = 0.1; x = 0; y = -32; yaw = pi/2; u = 0; v = 0; r = 0; mode = 1; t = 0; goal_rel = 0;
track = zeros(0, 4); trans = zeros(0, 2);
names = {'GATES','WP1','DOCK_LOOK','DOCK_ALIGN','DOCK_SWAY','DOCKED','DOCK_EXIT','SEARCH','WP2','OBS','GOAL','DONE'};
for k = 1:15000
    t = t + Ts;
    x_n = y; y_n = x; psi = atan2(sin(pi/2 - yaw), cos(pi/2 - yaw)); v_ned = -v;     % ENU → NED
    bay_seen = double(mode == 3) * dock_target_tp;
    [u_d, v_d, psi_d, done, goal_rel] = Guide(mode, x_n, y_n, psi, u, v_ned, r, 99, goal_rel, 99, bay_seen, 1, ...
        gates_tp, wp1_tp, wp2_tp, wp2via_tp, dock_tp, bayx_tp, lookvia_tp, search_tp, obs_tp, goal_tp, bound_tp, mission_prm, dock_target_tp, Ts);
    if done == mode, trans(end+1, :) = [t mode]; fprintf('  %6.1f s  %-10s 끝\n', t, names{mode}); mode = mode + 1; end
    yaw_d = pi/2 - psi_d; e = atan2(sin(yaw_d - yaw), cos(yaw_d - yaw)); r = max(min(1.2*e, 0.6), -0.6);
    u = u + (u_d - u)*0.3; v = v + (-v_d - v)*0.3; yaw = yaw + r*Ts;
    x = x + (u*cos(yaw) - v*sin(yaw))*Ts; y = y + (u*sin(yaw) + v*cos(yaw))*Ts;
    if mod(k, 5) == 0, track(end+1, :) = [t mode x y]; end
    if mode >= 12, break; end
end
fprintf('끝: 모드 %s, t = %.1f s, 위치 (동 %.1f, 북 %.1f)\n', names{min(mode, 12)}, t, x, y);
rmpath(tmp);

f = figure('Visible', 'off'); hold on; axis equal; grid on;
plot(gates_tp(:,2), gates_tp(:,1), 'k.', 'MarkerSize', 10);
plot(wp1_tp(2), wp1_tp(1), 'ko', wp2_tp(2), wp2_tp(1), 'ko');
plot(search_tp(:,2), search_tp(:,1), 'g^');
plot([bound_tp(3) bound_tp(4) bound_tp(4) bound_tp(3) bound_tp(3)], [bound_tp(1) bound_tp(1) bound_tp(2) bound_tp(2) bound_tp(1)], 'r--');
cols = lines(12);
for m = 1:11
    s = track(track(:,2) == m, :);
    if ~isempty(s), plot(s(:,3), s(:,4), '-', 'Color', cols(m,:), 'LineWidth', 1.5); end
end
xlabel('동 x [m]'); ylabel('북 y [m]'); title('guide\_fcn 오프라인 검증 궤적 (운동학 모델)');
if ~isfolder(fullfile(here, 'img')), mkdir(fullfile(here, 'img')); end
print(f, fullfile(here, 'img', 'offline_track.png'), '-dpng', '-r110');
fprintf('그림: matlab/img/offline_track.png\n');
