function build_tp_tcp()
% BUILD_TP_TCP  제출 모델 TP_auto_vrx.slx 를 복사해 TP_auto_tcp.slx 를 만든다 (Mac + Docker 검증 하네스)
%
%   Mac 의 MATLAB 과 Docker 컨테이너 사이에는 ROS 2(DDS) 가 통하지 않는다. 그래서 ROS 블록이 든 상자
%   셋(Perception · Navigation · Thrusters)의 **속만** TCP 로 바꾼다. Mission(Stateflow) · Guidance · Control ·
%   Allocation · GCS · Logging 은 손대지 않는다 — 제출 모델과 같은 블록이 가제보 배를 몬다.
%
%   >> setup; build_tp_tcp;   그 뒤  run_tp_tcp

here = fileparts(mfilename('fullpath'));
addpath(here); cd(here);
evalin('base', 'setup');
src = 'TP_auto_vrx'; m = 'TP_auto_tcp';
for k = {m, src}, if bdIsLoaded(k{1}), close_system(k{1}, 0); end, end
f = fullfile(here, [m '.slx']);
if exist(f, 'file'), delete(f); end
load_system(fullfile(here, [src '.slx']));
set_param(src, 'InitFcn', '', 'StopFcn', '', 'PostLoadFcn', '');
save_system(src, f);                                  % 메모리의 모델 이름이 TP_auto_tcp 로 바뀐다 (원본 파일은 그대로)
set_param(m, 'InitFcn', sprintf('TP_tcp_init(''%s'');', m), 'StopFcn', sprintf('TP_tcp_stop(''%s'');', m), ...
             'PostLoadFcn', sprintf('addpath(fileparts(get_param(''%s'',''FileName'')));', m), ...
             'EnablePacing', 'off');                  % 빠르기는 tcp_io('read') 가 가제보 시각에 맞춘다

%% Navigation — TCP 로 받은 값을 교수님 Navigation 과 같은 태그로 (+ 인지 태그 넷)
ss = [m '/Navigation']; wipe(ss);
add_block('simulink/Sources/Digital Clock', [ss '/Clk'], 'Position', [40 60 100 90], 'SampleTime', 'Ts_tp');
fcn(ss, 'TcpRead', [180 40 340 120], [ ...
'function y = TcpRead(t)'                                              newline ...
'%#codegen'                                                            newline ...
'% y = [x_n y_n psi u v r x_true y_true valid front_min avoid_rel avoid_clear bay t_gz] (NED)' newline ...
'coder.extrinsic(''tcp_io'');'                                         newline ...
'y = zeros(14,1);'                                                     newline ...
'y = tcp_io(''read'', t);']);
add_line(ss, 'Clk/1', 'TcpRead/1');
add_block('simulink/Signal Routing/Demux', [ss '/Demux'], 'Outputs', '14', 'Position', [420 40 426 740]);
add_line(ss, 'TcpRead/1', 'Demux/1');
tg = {'x_n','y_n','psi','u','v','r','x_true','y_true','valid','front_min','avoid_rel','avoid_clear','bay'};
for k = 1:13
    y = 40 + (k-1)*50;
    add_block('simulink/Signal Routing/Goto', [ss '/Go_' tg{k}], 'Position', [540 y 630 y+25], 'GotoTag', tg{k}, 'TagVisibility', 'global');
    add_line(ss, sprintf('Demux/%d', k), ['Go_' tg{k} '/1'], 'autorouting', 'on');
end
add_block('simulink/Sinks/Terminator', [ss '/End'], 'Position', [540 690 560 710]);
add_line(ss, 'Demux/14', 'End/1', 'autorouting', 'on');

%% Perception — 인지 태그는 Navigation 이 함께 낸다 (한 줄로 같이 온다). 설명만 남긴다
ss = [m '/Perception']; wipe(ss);
add_block('built-in/Note', [ss '/n'], 'Position', [60 60 60 60], 'Text', ...
    ['TCP 판 : front_min · avoid_rel · avoid_clear · bay 는 Navigation/TcpRead 가 같은 줄에서 받아 태그로 낸다.' newline ...
     'goal_rel 은 Thrusters/TcpWrite 가 추력과 함께 보낸다.']);

%% Thrusters — 추력 셋 + goal_rel + mode 를 한 줄로 보낸다
ss = [m '/Thrusters']; wipe(ss);
in = {'FL','FR','FB'};
fcn(ss, 'TcpWrite', [260 40 420 300], [ ...
'function ok = TcpWrite(FL, FR, FB, goal_rel, mode)'                   newline ...
'%#codegen'                                                            newline ...
'coder.extrinsic(''TP_tcp_write'');'                                   newline ...
'ok = 1;'                                                              newline ...
'TP_tcp_write(FL, FR, FB, goal_rel, mode);']);
for k = 1:3, add_line(ss, [in{k} '/1'], sprintf('TcpWrite/%d', k), 'autorouting', 'on'); end
tg = {'goal_rel','mode_tag'};
for k = 1:2
    add_block('simulink/Signal Routing/From', [ss '/Fr_' tg{k}], 'Position', [60 190+k*50 140 215+k*50], 'GotoTag', tg{k});
    add_line(ss, ['Fr_' tg{k} '/1'], sprintf('TcpWrite/%d', k+3), 'autorouting', 'on');
end
add_block('simulink/Sinks/Terminator', [ss '/End'], 'Position', [500 160 520 180]);
add_line(ss, 'TcpWrite/1', 'End/1', 'autorouting', 'on');

save_system(m);
fprintf('완료: %s.slx (TP_auto_vrx 복사 + 통신 상자 셋만 TCP)\n', m);
end

function wipe(ss)
%WIPE  상자 속을 비운다 (Inport · Outport 는 남긴다 — 바깥 선이 살아 있게)
delete_line(find_system(ss, 'FindAll', 'on', 'SearchDepth', 1, 'Type', 'line'));
b = find_system(ss, 'SearchDepth', 1, 'LookUnderMasks', 'all', 'Type', 'block');
for k = 1:numel(b)
    if strcmp(b{k}, ss) || any(strcmp(get_param(b{k}, 'BlockType'), {'Inport','Outport'})), continue; end
    delete_block(b{k});
end
delete(find_system(ss, 'FindAll', 'on', 'SearchDepth', 1, 'Type', 'annotation'));
end

function fcn(sys, name, pos, code)
add_block('simulink/User-Defined Functions/MATLAB Function', [sys '/' name], 'Position', pos);
ch = sfroot().find('-isa', 'Stateflow.EMChart', 'Path', [sys '/' name]);
ch.Script = code;
set_param([sys '/' name], 'Position', pos);
end
