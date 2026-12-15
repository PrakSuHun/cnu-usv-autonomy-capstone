function TP_tcp_stop(mdl)
%TP_TCP_STOP  TP_auto_tcp 의 StopFcn — 추력 0, 통신 통계와 교수님 주행 요약
st = tcp_io('stat');
m = 0;
try, m = evalin('base', 'TP_last_mode'); catch, end
tcp_io('close', m);
if isstruct(st)
    fprintf('[%s] 수신 %d · 송신 %d 줄, 0.2 s 넘게 뒤처진 스텝 %d, 가제보 대기 시간초과 %d\n', mdl, st.nr, st.nw, st.late, st.timeout);
end
TP_manual_stop(mdl);                          % 이름이 _vrx 로 끝나지 않으므로 ROS 호출 없이 요약만 찍는다
end
