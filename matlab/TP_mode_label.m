function out = TP_mode_label(mode, t, cmd, nav)
%TP_MODE_LABEL  GCS 창 위에 현재 모드(Stateflow 상태)를 글자로 띄우고(요구조건 4-D3),
%               그래프에 Guidance 명령을 점선으로 겹쳐 그린다(4-D4~D7: 명령 대비 실제, 주행 중 실시간)
%
%   TP_mode_label(mode, t)              모드 글자만 (예전 호출)
%   TP_mode_label(mode, t, cmd, nav)    cmd = [u_d v_d psi_d] (Guidance 출력), nav = [x_n y_n psi u v r] (NED)
%   D = TP_mode_label('log')            이번 실행에서 쌓은 [t mode psi u v x_n y_n psi_d u_d v_d x_cmd y_cmd]
%
%   교수님 TP_gcs.m 은 고치지 않는다. 그 창의 축을 찾아 점선만 얹는다.
%   위치 명령(x_cmd y_cmd)은 위치유지 구간(mode 2 · 9)에서만 있다 — 부표에서 남쪽 stand [m] 인 정지점.
persistent H D n tDraw tLast tgt
if nargin == 1 && ischar(mode)
    if isempty(D), out = zeros(0, 12); else, out = D(1:n, :); end
    return
end
names = {'① 항로추종 GATES', '② 위치유지 WP1', '③ 도킹 — 표식 식별 DOCK_LOOK', '③ 도킹 — 정렬 DOCK_ALIGN', ...
         '③ 도킹 — 옆걸음 DOCK_SWAY', '③ 도킹 완료 DOCKED', '③ 도킹 — 이탈 DOCK_EXIT', '④ 탐색 SEARCH', ...
         '⑤ 위치유지 WP2', '⑥ 장애물 회피 OBS', '⑦ 종료 게이트 GOAL', '임무 완료 DONE'};
f = TP_gcs();
if isempty(f) || ~isvalid(f), return; end
h = getappdata(0, 'TP_mode_h');
if isempty(h) || ~isvalid(h) || ancestor(h, 'figure') ~= f
    h = uicontrol(f, 'Style', 'text', 'Units', 'normalized', 'Position', [0.02 0.955 0.5 0.04], ...
                  'FontSize', 13, 'FontWeight', 'bold', 'HorizontalAlignment', 'left', ...
                  'BackgroundColor', [1 1 0.85], 'ForegroundColor', [0.1 0.1 0.4]);
    setappdata(0, 'TP_mode_h', h);
end
k = round(mode);
if k >= 1 && k <= numel(names), nm = names{k}; else, nm = '대기'; end
str = sprintf('  모드: %s     t = %.0f s', nm, t);
if ~strcmp(get(h, 'String'), str), set(h, 'String', str); end

%  명령 겹쳐 그리기 — 축은 제목으로 찾는다 (TP_gcs 의 오른쪽 그래프: 선수각 · 속도 · 위치 · 추력)
if nargin >= 4
    if isempty(tLast) || t < tLast || isempty(H) || ~all(isgraphics(H))     % 새 실행 또는 창이 다시 섬
        H = gobjects(1, 5);
        ax = findall(f, 'Type', 'axes');
        key = {'선수각', '선수 방향 속도', '위치 [m]'};
        A = gobjects(1, 3);
        for i = 1:numel(ax)
            s = get(get(ax(i), 'Title'), 'String'); if iscell(s), s = s{1}; end
            for j = 1:3, if contains(s, key{j}), A(j) = ax(i); end, end
        end
        if all(isgraphics(A))
            P = @(a, c, w) plot(a, NaN, NaN, '--', 'Color', c, 'LineWidth', w, 'HandleVisibility', 'off');
            H(1) = P(A(1), [0 0 0], 1.2);                 % psi_cmd
            H(2) = P(A(2), [0.35 0 0], 1.2);              % u_cmd
            H(3) = P(A(2), [0.05 0.05 0.05], 1.0);        % v_cmd
            H(4) = P(A(3), [0.02 0.10 0.45], 1.2);        % x_cmd
            H(5) = P(A(3), [0.00 0.30 0.27], 1.2);        % y_cmd
            title(A(1), '선수각 \psi [deg] — 실선 실제 · 점선 명령 \psi_{cmd}   (\pm180 으로 접음)', 'FontSize', 10);
            title(A(2), '속도 [m/s] — 빨강 u · 회색 v(우현) · 점선 명령 u_{cmd} v_{cmd}', 'FontSize', 10);
            title(A(3), '위치 [m] — 파랑 x 북 · 초록 y 동 · 점선 위치유지 명령 x_{cmd} y_{cmd}', 'FontSize', 10);
        end
        D = nan(30000, 12); n = 0; tDraw = -inf;
        try
            w1 = evalin('base', 'wp1_tp'); w2 = evalin('base', 'wp2_tp'); mp = evalin('base', 'mission_prm');
            tgt = [w1(1) - mp(4), w1(2); w2(1) - mp(4), w2(2)];          % NED 정지점: 부표 남쪽 stand
        catch
            tgt = nan(2, 2);
        end
    end
    tLast = t;
    pc = [NaN NaN];
    if k == 2, pc = tgt(1, :); elseif k == 9, pc = tgt(2, :); end
    if n < size(D, 1)
        n = n + 1;
        D(n, :) = [t, k, nav(3), nav(4), nav(5), nav(1), nav(2), cmd(3), cmd(1), cmd(2), pc];
    end
    every = 1.0;
    if t - tDraw >= every && all(isgraphics(H))
        tDraw = t;
        ix = 1:4:n;  tt = D(ix, 1);
        pd = atan2d(sin(D(ix, 8)), cos(D(ix, 8)));
        pd([false; abs(diff(pd)) > 180]) = NaN;          % ±180 을 넘는 자리는 선을 끊는다
        set(H(1), 'XData', tt, 'YData', pd);
        set(H(2), 'XData', tt, 'YData', D(ix, 9));
        set(H(3), 'XData', tt, 'YData', D(ix, 10));
        set(H(4), 'XData', tt, 'YData', D(ix, 11));
        set(H(5), 'XData', tt, 'YData', D(ix, 12));
    end
end

%  캡처 — appdata 'TP_shot' 에 폴더·간격(모델 시간)을 주면 창을 한 장씩 남긴다 (run_tp_tcp 의 녹화)
%   파일 이름 gcs_<벽시계 ms>_<모델 시각>.jpg — 가제보 녹화와 벽시계로 맞춘다
c = getappdata(0, 'TP_shot');
if isstruct(c)
    if ~isfield(c, 'last') || t < c.last, c.last = -inf; end
    if t - c.last >= c.every
        if ~isfolder(c.dir), mkdir(c.dir); end
        c.last = t; setappdata(0, 'TP_shot', c);
        fr = getframe(f);
        imwrite(fr.cdata, fullfile(c.dir, sprintf('gcs_%013.0f_%07.1f.jpg', posixtime(datetime('now', 'TimeZone', 'UTC'))*1000, t)), 'Quality', 90);
    end
end
end
