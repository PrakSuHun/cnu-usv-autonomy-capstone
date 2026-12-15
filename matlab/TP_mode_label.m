function TP_mode_label(mode, t)
%TP_MODE_LABEL  GCS 창 위에 현재 모드(Stateflow 상태)와 경과 시간을 글자로 띄운다 (요구조건 4-D3)
names = {'① 항로추종 GATES', '② 위치유지 WP1', '③ 도킹 — 표식 식별 DOCK_LOOK', '③ 도킹 — 정렬 DOCK_ALIGN', ...
         '③ 도킹 — 옆걸음 DOCK_SWAY', '③ 도킹 완료 DOCKED', '③ 도킹 — 이탈 DOCK_EXIT', '④ 탐색 SEARCH', ...
         '⑤ 위치유지 WP2', '⑥ 장애물 회피 OBS', '⑦ 종료 게이트 GOAL', '임무 완료 DONE'};
f = TP_gcs();
if isempty(f) || ~isvalid(f), return; end
h = getappdata(0, 'TP_mode_h');
if isempty(h) || ~isvalid(h)
    h = uicontrol(f, 'Style', 'text', 'Units', 'normalized', 'Position', [0.02 0.955 0.5 0.04], ...
                  'FontSize', 13, 'FontWeight', 'bold', 'HorizontalAlignment', 'left', ...
                  'BackgroundColor', [1 1 0.85], 'ForegroundColor', [0.1 0.1 0.4]);
    setappdata(0, 'TP_mode_h', h);
end
k = round(mode);
if k >= 1 && k <= numel(names), nm = names{k}; else, nm = '대기'; end
str = sprintf('  모드: %s     t = %.0f s', nm, t);
if ~strcmp(get(h, 'String'), str), set(h, 'String', str); end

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
