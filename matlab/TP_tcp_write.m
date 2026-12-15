function TP_tcp_write(FL, FR, FB, goal_rel, mode)
%TP_TCP_WRITE  Thrusters 상자가 매 스텝 부른다 — 추력을 보내고, DONE 에 3 s 머물면 모델을 세운다
persistent n
if isempty(n) || mode < 12, n = 0; end
tcp_io('write', FL, FR, FB, goal_rel, mode);
assignin('base', 'TP_last_mode', mode);
if mode >= 12
    n = n + 1;
    if n == 60, set_param(getappdata(0, 'TP_gcs_model'), 'SimulationCommand', 'stop'); end
end
end
