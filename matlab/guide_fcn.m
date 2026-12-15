function [u_d, v_d, psi_d, done, goal_rel] = Guide(mode, x_n, y_n, psi, u, v, r, front_min, avoid_rel, avoid_clear, bay_seen, valid, ...
                                                  gates, wp1, wp2, wp2via, dock, bayx, lookvia, search, obs, goal, bound, mp, dock_target, Ts)
%#codegen
% 유도 — mission_haeyang_node.py 의 상태별 거동을 그대로 옮긴 것. 모드(상태)는 Stateflow 차트가 준다.
%   입력은 NED (x_n 북, y_n 동, psi 북에서 시계 +, v 우현 +). 안에서는 파이썬과 같은 ENU (x 동, y 북, yaw 반시계 +, v 좌현 +) 로 계산한다.
%   출력  u_d 전진 [m/s] · v_d 횡 (NED 우현 +) · psi_d 선수각 명령 (NED) · done 끝난 구간 번호(한 스텝) · goal_rel 목표 상대방위 (ENU, 회피기용)
%   mp = [r_st v_st t_hold stand wp_r s_r s_n sway v_cr v_sl kp_h r_max]
persistent t prev_mode gate_i st_enter st_t0 via_i look_t0 bay loiter_i a0 search_i obs_i prog_d prog_t stuck_t0 esc_until prev_pos dock_t0 wp2via_done
if isempty(t)
    t = 0; prev_mode = 0; gate_i = 1; st_enter = -1; st_t0 = 0; via_i = 1; look_t0 = -1; bay = 2; loiter_i = 0; a0 = 0; search_i = 1;
    obs_i = 1; prog_d = 1e9; prog_t = 0; stuck_t0 = -1; esc_until = -1; prev_pos = [0 0]; dock_t0 = 0; wp2via_done = false;
end
t = t + Ts;
u_d = 0; v_d = 0; psi_d = psi; done = 0; goal_rel = 0;
if valid < 0.5 || mode < 1 || mode >= 12
    return
end
% ---- NED → ENU ----
x = y_n; y = x_n; yaw = pi/2 - psi; ve = -v;
% 파라미터
r_st = mp(1); v_st = mp(2); t_hold = mp(3); stand = mp(4); wp_r = mp(5); s_r = mp(6); s_n = mp(7); sway = mp(8);
v_cr = mp(9); v_sl = mp(10); kp_h = mp(11); r_max = mp(12);
% 월드 좌표 [북 동] → ENU (x y)
gates_e = [gates(:,2) gates(:,1)]; wp1_e = [wp1(2) wp1(1)]; wp2_e = [wp2(2) wp2(1)]; wp2via_e = [wp2via(2) wp2via(1)]; goal_e = [goal(2) goal(1)];
lookvia_e = [lookvia(:,2) lookvia(:,1)]; obs_e = [obs(:,2) obs(:,1)];
search_e = [search(:,2) search(:,1) search(:,3)];
stage_y = dock(3); inside_y = dock(4);   % dock = [입구 뒷벽 대기선 진입완료] (북)
% 모드가 바뀌면 구간 안 상태를 초기화
if mode ~= prev_mode
    st_enter = -1; look_t0 = -1; loiter_i = 0; prog_d = 1e9; prog_t = t; stuck_t0 = -1; esc_until = -1; dock_t0 = t;
    if mode == 3, via_i = 1; end
    if mode == 8, search_i = 1; end
    if mode == 10, obs_i = 1; end
    prev_mode = mode;
end
yaw_d = yaw; ud = 0; vd = 0;                  % ENU 명령

% ---- 공통: 끼임 탈출(ESCAPE) ----
if esc_until > 0
    if t < esc_until
        ud = -0.6; yaw_d = yaw + 0.5;          % 후진하며 살짝 선회
        [u_d, v_d, psi_d] = out_ned(ud, vd, yaw_d);
        prev_pos = [x y];
        return
    end
    esc_until = -1; prog_d = 1e9; prog_t = t;
end

switch mode
    case 1   % GATES
        if gate_i > 6
            done = 1;
        else
            g = gates_e(gate_i, :);
            if prev_pos(2) < g(2) && g(2) <= y && abs(x - g(1)) < 4.5
                gate_i = gate_i + 1;
            end
            tgt = g;
            if gate_i <= 6
                tgt = gates_e(gate_i, :);
                if gate_i < 6 && hypot(tgt(1)-x, tgt(2)-y) < 3.0, tgt = gates_e(gate_i+1, :); end
            end
            [ud, yaw_d, goal_rel] = go_to(x, y, yaw, tgt, v_cr, false, 100, avoid_rel, avoid_clear, front_min, kp_h, r_max);
            if gate_i > 6, done = 1; end
        end
    case {2, 9}   % WP1 / WP2 위치유지
        if mode == 2, b = wp1_e; else, b = wp2_e; end
        if mode == 9 && ~wp2via_done
            if hypot(wp2via_e(1)-x, wp2via_e(2)-y) < 3.0
                wp2via_done = true;
            else
                [ud, yaw_d, goal_rel] = go_to(x, y, yaw, wp2via_e, v_cr, true, 100, avoid_rel, avoid_clear, front_min, kp_h, r_max);
            end
        end
        if mode == 2 || wp2via_done
            gpt = [b(1) b(2) - stand];
            dg = hypot(gpt(1)-x, gpt(2)-y); db = hypot(b(1)-x, b(2)-y); spd = hypot(u, ve);
            if dg > 2.5 && st_enter < 0
                far = dg > 6.0;
                if far, vmax = v_cr; else, vmax = v_sl; end
                [ud, yaw_d, goal_rel] = go_to(x, y, yaw, gpt, vmax, far, 100, avoid_rel, avoid_clear, front_min, kp_h, r_max);
                ud = min(ud, 0.35*dg);
            else
                if st_enter >= 0, hd = yaw_d; else, hd = pi/2; end
                [ud, vd, yaw_d] = hold_at(x, y, yaw, u, ve, gpt, hd, kp_h, r_max);
                if db <= r_st && spd <= v_st && dg < 1.5
                    if st_enter < 0, st_enter = t; end
                    if t - st_enter >= t_hold
                        done = mode; st_enter = -1;
                    end
                elseif st_enter >= 0 && (db > r_st || spd > v_st*3.5)
                    st_enter = -1;
                end
            end
        end
    case 3   % DOCK_LOOK — 경유점 → 대기선 → 표식 투표(파이썬 bay)
        stage = [bayx(2) stage_y];
        while via_i <= 2 && hypot(lookvia_e(via_i,1)-x, lookvia_e(via_i,2)-y) < 2.0, via_i = via_i + 1; end
        if via_i <= 2
            via = lookvia_e(via_i, :);
            [ud, yaw_d, goal_rel] = go_to(x, y, yaw, via, v_sl, false, 25, avoid_rel, avoid_clear, front_min, kp_h, r_max);
            ud = min(ud, max(0.3, 0.35*hypot(via(1)-x, via(2)-y)));
        elseif hypot(stage(1)-x, stage(2)-y) > 1.5
            [ud, yaw_d, goal_rel] = go_to(x, y, yaw, stage, v_sl, false, 100, avoid_rel, avoid_clear, front_min, kp_h, r_max);
            ud = min(ud, 0.35*hypot(stage(1)-x, stage(2)-y));
        else
            [ud, vd, yaw_d] = hold_at(x, y, yaw, u, ve, stage, pi/2, kp_h, r_max);
            if abs(wrap(pi/2 - yaw)) < deg2rad(10)
                if look_t0 < 0, look_t0 = t; end
                if (bay_seen >= 1 && t - look_t0 > 4.0) || t - look_t0 > 15.0
                    if bay_seen >= 1, bay = round(bay_seen); else, bay = dock_target; end
                    done = 3;
                end
            end
        end
    case 4   % DOCK_ALIGN — 베이 앞 대기점으로 횡이동 후 동향(0°) 정렬
        stage = [bayx(bay) stage_y];
        if hypot(stage(1)-x, stage(2)-y) > 1.0
            [ud, vd, yaw_d] = hold_at(x, y, yaw, u, ve, stage, pi/2, kp_h, r_max);
        else
            [ud, vd, yaw_d] = hold_at(x, y, yaw, u, ve, stage, 0, kp_h, r_max);
            if abs(wrap(0 - yaw)) < deg2rad(5) && hypot(u, ve) < 0.2, done = 4; end
        end
    case 5   % DOCK_SWAY — 순수 옆걸음으로 북쪽 베이 안으로
        bx = bayx(bay);
        if y >= inside_y
            done = 5;
        else
            ex = (bx - x)*cos(yaw) + (inside_y - y)*sin(yaw);
            ud = min(max(0.4*ex - 0.5*u, -0.25), 0.25);
            vd = sign(cos(yaw))*sway;                      % 북(0,1) 의 선체 좌현 성분 = cos(yaw)
            herr = abs(wrap(0 - yaw));
            if herr > deg2rad(25), vd = 0; ud = 0; elseif herr > deg2rad(10), vd = 0.5*vd; end
            yaw_d = 0;
        end
    case 6   % DOCKED — 3 s 정지
        [ud, vd, yaw_d] = hold_at(x, y, yaw, u, ve, [bayx(bay) y], 0, kp_h, r_max);
        if t - dock_t0 > 3.0, done = 6; end
    case 7   % DOCK_EXIT — 옆걸음으로 대기선까지
        bx = bayx(bay);
        if y <= stage_y + 1.0
            done = 7;
        else
            ex = (bx - x)*cos(yaw);
            ud = min(max(0.4*ex, -0.25), 0.25); vd = -sign(cos(yaw))*sway; yaw_d = 0;
        end
    case 8   % SEARCH — 부표 3 개 규정 방향 선회
        if search_i > 3
            done = 8;
        else
            b = search_e(search_i, 1:2); cw = search_e(search_i, 3) < 0;
            if cw, stp = -2*pi/s_n; else, stp = 2*pi/s_n; end
            if loiter_i == 0
                % 궤도에는 접선으로 들어간다. 부표를 정면으로 보고 들어가 궤도 위에서 90° 를 꺾으면 안쪽으로 밀려
                % 부표 중심 3.0~3.15 m 까지 붙는다 (접촉 한계 2.95 m — 2026-12-16 sl_v1 에서 2.97 m 로 접촉)
                d0 = hypot(x - b(1), y - b(2));
                a0 = atan2(y - b(2), x - b(1)) + sign(stp)*acos(min(s_r/max(d0, 1e-3), 1.0)); loiter_i = 1;
            end
            k = loiter_i - 1;
            tgt = [b(1) + s_r*cos(a0 + k*stp), b(2) + s_r*sin(a0 + k*stp)];
            if hypot(tgt(1)-x, tgt(2)-y) < 2.0
                loiter_i = loiter_i + 1;
                if loiter_i > s_n + 2
                    % 한 바퀴를 다 돌았다. 다음 지점으로 가는 직선이 이 부표를 3.5 m 안으로 스치면 궤도를 더 돈 뒤 떠난다
                    % (노랑 → WP2 경유점 직선은 부표 1.6 m 옆을 지난다 — 회피 여유에만 기대면 접촉이 난다, 2026-12-15 sl_s1)
                    if search_i < 3, nxt = search_e(search_i+1, 1:2); else, nxt = wp2via_e; end
                    if loiter_i > 2*s_n + 2 || seg_dist(b, [x y], nxt) >= 3.5
                        search_i = search_i + 1; loiter_i = 0;
                        if search_i > 3, done = 8; end
                    end
                end
            else
                av = loiter_i == 1;
                if av, vmax = v_cr; else, vmax = v_sl; end
                [ud, yaw_d, goal_rel] = go_to(x, y, yaw, tgt, vmax, av, 100, avoid_rel, avoid_clear, front_min, kp_h, r_max);
            end
        end
    case 10  % OBS — 진입 게이트 → 지그재그 경유점 8 개
        if obs_i > 8
            done = 10;
        else
            tgt = obs_e(obs_i, :);
            if hypot(tgt(1)-x, tgt(2)-y) < wp_r
                obs_i = obs_i + 1; prog_d = 1e9; prog_t = t;
                if obs_i > 8, done = 10; end
            else
                if obs_i > 1, vmax = v_sl; else, vmax = v_cr; end
                [ud, yaw_d, goal_rel] = go_to(x, y, yaw, tgt, vmax, true, 100, avoid_rel, avoid_clear, front_min, kp_h, r_max);
            end
        end
    case 11  % GOAL — 종료 게이트 통과
        if prev_pos(1) > goal_e(1) && goal_e(1) >= x && abs(y - goal_e(2)) < 5.0
            done = 11;
        else
            [ud, yaw_d, goal_rel] = go_to(x, y, yaw, [goal_e(1)-3.0 goal_e(2)], v_cr, true, 100, avoid_rel, avoid_clear, front_min, kp_h, r_max);
        end
end

% ---- 공통 안전장치: 접근 정체 25 s · 걸림 8 s → ESCAPE 6 s ----
if any(mode == [1 2 3 8 9 10 11])
    dmin = hypot(u, ve);
    if ud >= 0.3 && dmin < 0.08
        if stuck_t0 < 0, stuck_t0 = t; end
        if t - stuck_t0 > 8.0, esc_until = t + 6.0; stuck_t0 = -1; end
    else
        stuck_t0 = -1;
    end
end
prev_pos = [x y];
[u_d, v_d, psi_d] = out_ned(ud, vd, yaw_d);
end

% ---------------------------------------------------------------------
function [u_d, v_d, psi_d] = out_ned(ud, vd, yaw_d)
u_d = ud; v_d = -vd; p = pi/2 - yaw_d; psi_d = atan2(sin(p), cos(p));
end

function d = seg_dist(c, p, q)
% 점 c 에서 선분 p→q 까지의 거리
v = q - p; L2 = v(1)^2 + v(2)^2;
if L2 < 1e-9, d = hypot(c(1)-p(1), c(2)-p(2)); return; end
k = min(max(((c(1)-p(1))*v(1) + (c(2)-p(2))*v(2))/L2, 0), 1);
d = hypot(c(1) - (p(1) + k*v(1)), c(2) - (p(2) + k*v(2)));
end

function a = wrap(a)
a = atan2(sin(a), cos(a));
end

function [ud, yaw_d, gb] = go_to(x, y, yaw, p, speed, avoid, pivot_deg, avoid_rel, avoid_clear, front_min, kp_h, r_max)
% LOS 유도 (+ 회피). 반환 yaw_d 는 ENU 절대 선수각. gb 는 목표 상대방위 (회피기 입력)
gb = wrap(atan2(p(2) - y, p(1) - x) - yaw);
if abs(gb) > deg2rad(pivot_deg)
    ud = 0; yaw_d = yaw + sign(gb)*r_max/kp_h; return
end
if avoid
    th = avoid_rel; clear = avoid_clear;
    ud = speed*min(max(min(clear, front_min)/8.0, 0.25), 1.0);
    if abs(gb) > deg2rad(60), ud = 0.3*ud; end
    if front_min < 2.5, ud = -0.3; end
    yaw_d = yaw + th;
else
    if abs(gb) > deg2rad(60), ud = 0.3*speed; else, ud = speed; end
    yaw_d = yaw + gb;
end
end

function [ud, vd, yaw_d] = hold_at(x, y, yaw, u, ve, p, heading, kp_h, r_max) %#ok<INUSD>
% 3 자유도 정지 유지 (PD + 불감대 0.25 m). ve 는 ENU 좌현 + 횡속도
dx = p(1) - x; dy = p(2) - y; c = cos(yaw); s = sin(yaw);
ex = dx*c + dy*s; ey = -dx*s + dy*c;
if abs(ex) < 0.25, ud = 0; else, ud = min(max(0.3*ex - 0.5*u, -0.45), 0.45); end
if abs(ey) < 0.25, vd = 0; else, vd = min(max(0.3*ey - 0.5*ve, -0.3), 0.3); end
yaw_d = heading;
end
