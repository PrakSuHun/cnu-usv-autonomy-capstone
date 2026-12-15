function TP_tcp_init(mdl)
%TP_TCP_INIT  TP_auto_tcp 의 InitFcn — 파라미터·GCS 창을 세운 뒤 컨테이너에 접속한다 (ROS 토픽 확인 대신)
mdl = char(mdl);
evalin('base', 'setup');
assignin('base', 'gcs_window', 900);          % 한 화면에 전 구간
assignin('base', 'animate_every', 1.0);
setappdata(0, 'TP_keys', zeros(1, 6));
setappdata(0, 'TP_gcs_model', mdl);
setappdata(0, 'TP_gcs_on', true);
if isappdata(0, 'TP_mode_h'), rmappdata(0, 'TP_mode_h'); end
TP_gcs('init', mdl);                          % 지도 타일을 받는 동안 배가 흐르지 않게 접속보다 먼저
set(TP_gcs(), 'Name', '해양누리공원 GCS — Simulink 자율운항 (TP_auto_tcp)');
drawnow
if ~tcp_io('open')
    error('TP_tcp:noserver', '중계 노드에서 자료가 오지 않는다 — 컨테이너에서 run_simulink_mode.sh 를 먼저 띄울 것');
end
fprintf('[%s] 컨테이너 접속 — 가제보 자료 수신 중\n', mdl);
end
