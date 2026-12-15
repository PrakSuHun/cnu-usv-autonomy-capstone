function build_tp_auto()
% BUILD_TP_AUTO  자율운항 모델 TP_auto_vrx.slx 를 만든다 — 모델이 깨지면 이 한 줄로 되돌린다
%
%   최상위 (교수님 TP_manual_vrx 와 같은 뼈대, ManualPad 자리에 판단·유도·제어가 들어간다)
%     Perception  /usv/percep/* (파이썬 인지 요약) 구독                                   (ros, 연보라)
%     Navigation  GPS → 위치, 오도메트리 → 선수각·속도, ENU → NED  (교수님 것 그대로)      (ros, 연보라)
%     Mission     Stateflow 차트 하나 — 12 상태가 7 구간을 돌린다. 출력 mode              (guidance, 파랑)
%     Guidance    mode 에 따라 목표점을 고르고 LOS·회피·옆걸음으로 u_d v_d psi_d 를 낸다    (guidance, 파랑)
%     Control     전진 PI+FF · 선수각 P · 횡 PI → X Y N                                    (control, 주황)
%     Allocation  X Y N → FL FR FB (교수님 배분식: 선수추진기 모멘트를 좌·우가 되받음)      (allocation)
%     Thrusters   /wamv/thrusters/{left,right,bow}/thrust 발행 (교수님 것 그대로)          (ros)
%     GCS · Logging  교수님 것 그대로 + mode 를 appdata 로 넘겨 모드 글자를 띄운다
%
%   실행:  >> setup; build_tp_auto;  그 뒤 TP_auto_vrx.slx 열고 Run
%          (WSL/컨테이너에서 먼저  AUTONOMY=0 bash run_all.sh  — 측위·인지 노드만 뜬다)

    here = fileparts(mfilename('fullpath'));
    addpath(here);
    evalin('base', 'setup');
    load_system('ros2lib');
    m = 'TP_auto_vrx';
    try, close_system(m, 0); catch, end
    if exist(fullfile(here, [m '.slx']), 'file'), delete(fullfile(here, [m '.slx'])); end
    cd(here);
    new_system(m);
    set_param(m, 'SolverType','Fixed-step', 'SolverName','FixedStepDiscrete', ...
                 'FixedStep','Ts_tp', 'StopTime','T_end_tp', 'SimulationMode','normal', ...
                 'EnablePacing','on', 'PacingRate','1');
    set_param(m, 'PostLoadFcn', sprintf('addpath(fileparts(get_param(''%s'',''FileName'')));', m), ...
                 'InitFcn',     sprintf('TP_auto_init(''%s'');', m), ...
                 'StopFcn',     sprintf('TP_manual_stop(''%s'');', m));

    addPerception(m, [ 60 140 260 320]);
    addMission(m,    [440 140 640 320]);
    addGuidance(m,   [820 140 1020 320]);
    addControl(m,    [1200 140 1400 320]);
    addAllocation(m, [1580 140 1780 320]);
    addThrusters(m,  [1960 140 2160 320]);
    addNavigation(m, [ 60 460 260 640]);
    addGcs(m,        [440 460 640 640]);
    addLogging(m,    [820 460 1020 640]);

    add_line(m, 'Mission/1',  'Guidance/1', 'autorouting','on');          % mode
    for k = 1:3
        add_line(m, sprintf('Guidance/%d', k), sprintf('Control/%d', k), 'autorouting','on');      % u_d v_d psi_d
        add_line(m, sprintf('Control/%d', k),  sprintf('Allocation/%d', k), 'autorouting','on');   % X Y N
        add_line(m, sprintf('Allocation/%d', k), sprintf('Thrusters/%d', k), 'autorouting','on'); % FL FR FB
    end
    %  Guidance → Mission 되먹임 (구간 완료 깃발) — Unit Delay 로 대수 루프를 끊는다
    add_block('simulink/Discrete/Unit Delay', [m '/Z'], 'Position', [700 360 730 390], 'SampleTime', 'Ts_tp');
    add_line(m, 'Guidance/4', 'Z/1', 'autorouting','on');
    add_line(m, 'Z/1', 'Mission/1', 'autorouting','on');

    add_block('built-in/Note', [m '/n1'], 'Position', [60 -70 60 -70], 'Text', ...
        ['텀프로젝트 — haeyangnuri 7 구간 자율운항 (Simulink + Stateflow)' newline newline ...
         '실행 전 : 컨테이너/WSL 에서  AUTONOMY=0 bash run_all.sh   (월드·배·측위·인지 노드만)' newline ...
         'Run 을 누르면 GCS 창이 뜨고 Mission 차트가 GATES 부터 돈다. 모드 글자는 차트 상태와 같다.' newline ...
         '값은 matlab/setup.m 에서 고친다 (파이썬 mission_haeyang.yaml 과 같은 숫자).']);
    save_system(m);
    try
        tidy_model(m, 'KeepRoot', true);
        load_system(m);
        paint_roles(m, {'Perception','ros'; 'Navigation','ros'; 'Mission','guidance'; 'Guidance','guidance'; ...
                        'Control','control'; 'Allocation','allocation'; 'Thrusters','ros'; 'GCS','measurement'; 'Logging','measurement'});
        save_system(m);
        export_diagram(m, fullfile(here, 'img'));
        for s = {'Mission','Guidance','Control','Allocation','Perception'}
            try, export_diagram(m, fullfile(here, 'img'), s{1}); catch e2, warning(e2.message); end
        end
    catch e
        warning('build_tp_auto:tidy', '%s', e.message);
    end
    fprintf('\n완료: %s.slx\n', m);
end

% =====================================================================
% 공통 헬퍼 (교수님 build_tp_manual.m 과 같다)
% =====================================================================
function ss = newSub(m, name, pos)
    ss = [m '/' name];
    add_block('simulink/Ports & Subsystems/Subsystem', ss, 'Position', pos);
    delete_line(ss, 'In1/1', 'Out1/1'); delete_block([ss '/In1']); delete_block([ss '/Out1']);
end
function inP(ss, name, k)
    y = 60 + (k-1)*70;
    add_block('simulink/Sources/In1', [ss '/' name], 'Port', num2str(k), 'Position', [20 y 50 y+14]);
end
function outP(ss, name, k, x)
    if nargin < 4, x = 1000; end
    y = 60 + (k-1)*70;
    add_block('simulink/Sinks/Out1', [ss '/' name], 'Port', num2str(k), 'Position', [x y x+30 y+14]);
end
function C(sys, name, value, x, y)
    add_block('simulink/Sources/Constant', [sys '/' name], 'Position', [x y x+110 y+30], 'Value', value);
end
function addFcn(sys, name, pos, code)
    add_block('simulink/User-Defined Functions/MATLAB Function', [sys '/' name], 'Position', pos);
    fpos = get_param([sys '/' name], 'Position');
    ch = sfroot().find('-isa','Stateflow.EMChart','Path',[sys '/' name]);
    ch.Script = code;
    set_param([sys '/' name], 'Position', fpos);
end
function G(sys, tag, x, y, vis)
    if nargin < 5, vis = 'global'; end
    add_block('simulink/Signal Routing/Goto', [sys '/Go_' tag], 'Position', [x y x+80 y+25], 'GotoTag', tag, 'TagVisibility', vis);
end
function nm = F(sys, tag, x, y)
    nm = ['Fr_' tag];
    add_block('simulink/Signal Routing/From', [sys '/' nm], 'Position', [x y x+70 y+25], 'GotoTag', tag);
end
function L(sys, src, dst)
    add_line(sys, src, dst, 'autorouting','on');
end
function tags = busTags()
    tags = {'x_n','y_n','psi','u','v','r','FL','FR','FB','X','Y','N','x_true','y_true','valid'};
end
function sub(ss, topic, name, y)
    add_block('ros2lib/Subscribe', [ss '/' name], 'Position', [60 y 190 y+60]);
    set_param([ss '/' name], 'topicSource','Specify your own', 'topic', topic, 'messageType','std_msgs/Float64', 'sampleTime','Ts_tp');
    add_block('simulink/Signal Routing/Bus Selector', [ss '/Sel_' name], 'Position', [280 y+10 330 y+50]);
    set_param([ss '/Sel_' name], 'OutputSignals', 'data');
    L(ss, [name '/2'], ['Sel_' name '/1']);
end

% =====================================================================
% Perception (연보라) — 파이썬 인지 요약 네 개를 받아 태그로 낸다
% =====================================================================
function addPerception(m, pos)
    ss = newSub(m, 'Perception', pos);
    names = {'front_min','avoid_rel','avoid_clear','bay'};
    for k = 1:4
        y = 40 + (k-1)*120;
        sub(ss, ['/usv/percep/' names{k}], ['S' num2str(k)], y);
        G(ss, names{k}, 420, y + 15);
        L(ss, ['Sel_S' num2str(k) '/1'], ['Go_' names{k} '/1']);
    end
    %  목표 상대 방위를 파이썬 회피기에 알려 준다 (Guidance 가 태그 goal_rel 로 낸다)
    f = F(ss, 'goal_rel', 60, 540);
    add_block('ros2lib/Blank Message', [ss '/BlankG'], 'Position', [180 530 290 570]);
    set_param([ss '/BlankG'], 'entityType','std_msgs/Float64', 'messageType','std_msgs/Float64', 'SampleTime','Ts_tp');
    add_block('simulink/Signal Routing/Bus Assignment', [ss '/AsgG'], 'Position', [360 520 420 610]);
    set_param([ss '/AsgG'], 'AssignedSignals','data');
    add_block('ros2lib/Publish', [ss '/PubG'], 'Position', [540 545 650 585]);
    set_param([ss '/PubG'], 'topicSource','Specify your own', 'topic','/usv/percep/goal_rel', 'messageType','std_msgs/Float64');
    L(ss, 'BlankG/1', 'AsgG/1'); L(ss, [f '/1'], 'AsgG/2'); L(ss, 'AsgG/1', 'PubG/1');
    add_block('built-in/Note', [ss '/n'], 'Position', [60 660 60 660], 'Text', ...
        ['파이썬 percep_bridge_node 가 /usv/scan · /usv/placards 를 요약해 준다:' newline ...
         ' front_min 정면 최소 거리 [m] · avoid_rel VFH 가 고른 진행 방위(선체 기준, rad, ENU 좌현 +) · avoid_clear 그 방향 여유 [m]' newline ...
         ' bay 지정 표식이 보이는 베이 1..3 (0 = 미식별)']);
end

% =====================================================================
% Mission (파랑) — Stateflow 차트 하나. 입력 done(구간 완료 깃발), 출력 mode
%   mode: 1 GATES 2 WP1 3 DOCK_LOOK 4 DOCK_ALIGN 5 DOCK_SWAY 6 DOCKED 7 DOCK_EXIT 8 SEARCH 9 WP2 10 OBS 11 GOAL 12 DONE
% =====================================================================
function addMission(m, pos)
    ss = [m '/Mission'];
    add_block('sflib/Chart', ss, 'Position', pos);
    rt = sfroot();
    ch = rt.find('-isa', 'Stateflow.Chart', 'Path', ss);
    ch.ChartUpdate = 'DISCRETE'; ch.SampleTime = 'Ts_tp';
    ch.ActionLanguage = 'MATLAB';
    din = Stateflow.Data(ch); din.Name = 'done'; din.Scope = 'Input';
    dout = Stateflow.Data(ch); dout.Name = 'mode'; dout.Scope = 'Output'; dout.DataType = 'double';
    names = {'GATES','WP1','DOCK_LOOK','DOCK_ALIGN','DOCK_SWAY','DOCKED','DOCK_EXIT','SEARCH','WP2','OBS','GOAL','DONE'};
    st = cell(1, numel(names));
    for k = 1:numel(names)
        s = Stateflow.State(ch);
        col = mod(k-1, 4); row = floor((k-1)/4);
        s.Position = [40 + col*230, 40 + row*140, 190, 90];
        s.LabelString = sprintf('%s\nentry: mode = %d;', names{k}, k);
        st{k} = s;
    end
    t0 = Stateflow.Transition(ch); t0.Destination = st{1}; t0.DestinationOClock = 9; t0.SourceEndPoint = [20 60];
    for k = 1:numel(names)-1
        t = Stateflow.Transition(ch); t.Source = st{k}; t.Destination = st{k+1};
        t.LabelString = sprintf('[done == %d]', k);          % Guidance 가 "k 번 구간 끝" 을 알리면 다음으로
        t.SourceOClock = 3; t.DestinationOClock = 9;
    end
    n = Stateflow.Annotation(ch); n.Position = [40 470 10 10];
    n.Text = ['7 구간 임무 사슬 (요구조건 1 장). done 은 Guidance 가 현재 구간을 끝냈을 때 그 구간 번호를 한 스텝 동안 낸다.' newline ...
              'ESCAPE(끼임 탈출)·유지 중단 재시도는 구간 안에서 Guidance 가 처리하고 모드는 바뀌지 않는다.'];
end

% =====================================================================
% Guidance (파랑) — 모드별 목표 선택 + LOS · 회피 · 3 자유도 정지 · 옆걸음
%   입력 mode, 태그 x_n y_n psi u v r (NED), 인지 태그, 파라미터.  출력 u_d v_d psi_d done, 태그 goal_rel
% =====================================================================
function addGuidance(m, pos)
    ss = newSub(m, 'Guidance', pos);
    inP(ss, 'mode', 1);
    outs = {'u_d','v_d','psi_d','done'};
    for k = 1:4, outP(ss, outs{k}, k, 1100); end
    tags = {'x_n','y_n','psi','u','v','r','front_min','avoid_rel','avoid_clear','bay','valid'};
    for k = 1:numel(tags), F(ss, tags{k}, 60, 120 + (k-1)*45); end
    prm = {'gates_tp','wp1_tp','wp2_tp','wp2via_tp','dock_tp','bayx_tp','lookvia_tp','search_tp','obs_tp','goal_tp','bound_tp','mission_prm','dock_target_tp','Ts_tp'};
    for k = 1:numel(prm), C(ss, ['p' num2str(k)], prm{k}, 60, 640 + (k-1)*45); end
    addFcn(ss, 'Guide', [520 40 900 1300], guidanceCode());
    L(ss, 'mode/1', 'Guide/1');
    for k = 1:numel(tags), L(ss, ['Fr_' tags{k} '/1'], sprintf('Guide/%d', k+1)); end
    for k = 1:numel(prm), L(ss, ['p' num2str(k) '/1'], sprintf('Guide/%d', k+1+numel(tags))); end
    for k = 1:4, L(ss, sprintf('Guide/%d', k), [outs{k} '/1']); end
    G(ss, 'goal_rel', 1000, 420); L(ss, 'Guide/5', 'Go_goal_rel/1');
    G(ss, 'psi_d', 1000, 480);    L(ss, 'Guide/3', 'Go_psi_d/1');
    G(ss, 'u_d', 1000, 540);      L(ss, 'Guide/1', 'Go_u_d/1');
    G(ss, 'v_d', 1000, 600);      L(ss, 'Guide/2', 'Go_v_d/1');
end

function code = guidanceCode()
    code = fileread(fullfile(fileparts(mfilename('fullpath')), 'guide_fcn.m'));
end

% =====================================================================
% Control (주황) — 전진 PI + 항력 FF · 선수각 P(선회율 내부 루프) · 횡 PI → X Y N (NED: Y 우현 +, N 시계 +)
% =====================================================================
function addControl(m, pos)
    ss = newSub(m, 'Control', pos);
    ins = {'u_d','v_d','psi_d'}; outs = {'X','Y','N'};
    for k = 1:3, inP(ss, ins{k}, k); outP(ss, outs{k}, k, 900); end
    tags = {'psi','u','v','r','valid'};
    for k = 1:5, F(ss, tags{k}, 60, 300 + (k-1)*45); end
    C(ss, 'g', 'ctrl_prm', 60, 540); C(ss, 'Ts', 'Ts_tp', 60, 600);
    addFcn(ss, 'Ctrl', [360 40 640 640], [ ...
'function [X, Y, N] = Ctrl(u_d, v_d, psi_d, psi, u, v, r, valid, g, Ts)'                        newline ...
'%#codegen'                                                                                     newline ...
'% controller_node.py 와 같은 식 (NED). g = [X_u X_uu kp_u ki_u i_lim kp_r kff_r X_max kp_v kff_v Y_max]' newline ...
'persistent iu iv'                                                                              newline ...
'if isempty(iu), iu = 0; iv = 0; end'                                                          newline ...
'if valid < 0.5, X = 0; Y = 0; N = 0; iu = 0; iv = 0; return; end'                              newline ...
'Xu = g(1); Xuu = g(2); kp_u = g(3); ki_u = g(4); il = g(5); kp_r = g(6); kff_r = g(7); Xmax = g(8);' newline ...
'kp_v = g(9); kff_v = g(10); Ymax = g(11);'                                                     newline ...
'% 전진: 항력 피드포워드 + PI'                                                                   newline ...
'eu = u_d - u;  iu = min(max(iu + ki_u*eu*Ts, -il), il);'                                       newline ...
'if abs(u_d) < 1e-3 && abs(u) < 0.15, iu = 0; end'                                              newline ...
'X = Xu*u_d + Xuu*u_d*abs(u_d) + 2*(kp_u*eu + iu);      % PI 게인은 추진기 한 쪽 기준(파이썬과 같다) → 합력은 2 배' newline ...
'X = min(max(X, -2*Xmax), 2*Xmax);'                                                             newline ...
'% 선수각 → 선회율 명령(P 1.2, ±0.6 rad/s) → 차동 모멘트. NED 에서 psi 시계 + 이므로 부호 그대로' newline ...
'e = atan2(sin(psi_d - psi), cos(psi_d - psi));'                                                newline ...
'r_d = min(max(1.2*e, -0.6), 0.6);'                                                             newline ...
'Td = min(max(kff_r*r_d + kp_r*(r_d - r), -800), 800);   % 차동 추력 [N] (좌 − 우 = 2 Td)'       newline ...
'N = 2*Td*1.027135;                                      % 모멘트 = (FL − FR)·b'                  newline ...
'% 횡: 선수추진기 (명령이 있을 때만)'                                                             newline ...
'if abs(v_d) > 0.02'                                                                            newline ...
'    Y = min(max(kff_v*v_d + kp_v*(v_d - v), -Ymax), Ymax);'                                    newline ...
'else'                                                                                          newline ...
'    Y = 0;'                                                                                    newline ...
'end']);
    L(ss, 'u_d/1', 'Ctrl/1'); L(ss, 'v_d/1', 'Ctrl/2'); L(ss, 'psi_d/1', 'Ctrl/3');
    for k = 1:5, L(ss, ['Fr_' tags{k} '/1'], sprintf('Ctrl/%d', k+3)); end
    L(ss, 'g/1', 'Ctrl/9'); L(ss, 'Ts/1', 'Ctrl/10');
    for k = 1:3, L(ss, sprintf('Ctrl/%d', k), [outs{k} '/1']); end
end

% =====================================================================
% Allocation — 교수님 배분식, 입력은 요구 힘 X Y N 그대로
% =====================================================================
function addAllocation(m, pos)
    ss = newSub(m, 'Allocation', pos);
    ins = {'X','Y','N'}; outs = {'FL','FR','FB'};
    for k = 1:3, inP(ss, ins{k}, k); outP(ss, outs{k}, k, 900); end
    C(ss, 'p', 'alloc_prm', 60, 370);
    addFcn(ss, 'Alloc', [300 40 480 420], [ ...
'function [FL, FR, FB] = Alloc(X, Y, N, p)'                                       newline ...
'%#codegen'                                                                      newline ...
'% X = FL + FR,  Y = FB,  N = (FL - FR)*b + l3*FB   (6주차 배분식)'                 newline ...
'b = p(1);  l3 = p(2);  Fmax = p(3);  Fbmax = p(4);'                             newline ...
'FB = min(max(Y, -Fbmax), Fbmax);'                                               newline ...
'M  = N - l3*FB;'                                                                newline ...
'FL = min(max(X/2 + M/(2*b), -Fmax), Fmax);'                                     newline ...
'FR = min(max(X/2 - M/(2*b), -Fmax), Fmax);']);
    for k = 1:3, L(ss, [ins{k} '/1'], sprintf('Alloc/%d', k)); end
    L(ss, 'p/1', 'Alloc/4');
    tg = {'FL','FR','FB'};
    for k = 1:3
        G(ss, tg{k}, 620, 40 + (k-1)*62); L(ss, sprintf('Alloc/%d', k), ['Go_' tg{k} '/1']);
        L(ss, sprintf('Alloc/%d', k), [outs{k} '/1']);
        G(ss, ins{k}, 160, 40 + (k-1)*62); L(ss, [ins{k} '/1'], ['Go_' ins{k} '/1']);
    end
end

% =====================================================================
% Thrusters · Navigation · GCS · Logging — 교수님 build_tp_manual.m 과 같다
% =====================================================================
function addThrusters(m, pos)
    ss = newSub(m, 'Thrusters', pos);
    side = {'left','right','bow'};   tag = {'L','R','B'};   in = {'FL','FR','FB'};
    for k = 1:3
        inP(ss, in{k}, k);
        y = 40 + (k-1)*200;
        add_block('ros2lib/Blank Message', [ss '/Blank' tag{k}], 'Position', [120 y 230 y+40]);
        set_param([ss '/Blank' tag{k}], 'entityType','std_msgs/Float64', 'messageType','std_msgs/Float64', 'SampleTime','Ts_tp');
        add_block('simulink/Signal Routing/Bus Assignment', [ss '/Asg' tag{k}], 'Position', [360 y-10 420 y+100]);
        set_param([ss '/Asg' tag{k}], 'AssignedSignals','data');
        add_block('ros2lib/Publish', [ss '/Pub' tag{k}], 'Position', [540 y+15 650 y+55]);
        set_param([ss '/Pub' tag{k}], 'topicSource','Specify your own', 'topic', ['/wamv/thrusters/' side{k} '/thrust'], 'messageType','std_msgs/Float64');
        L(ss, ['Blank' tag{k} '/1'], ['Asg' tag{k} '/1']); L(ss, [in{k} '/1'], ['Asg' tag{k} '/2']); L(ss, ['Asg' tag{k} '/1'], ['Pub' tag{k} '/1']);
    end
end

function addNavigation(m, pos)
    ss = newSub(m, 'Navigation', pos);
    add_block('ros2lib/Subscribe', [ss '/GpsSub'], 'Position', [60 60 190 120]);
    set_param([ss '/GpsSub'], 'topicSource','Specify your own', 'topic','/wamv/sensors/gps/gps/fix', 'messageType','sensor_msgs/NavSatFix', 'sampleTime','Ts_tp');
    add_block('simulink/Signal Routing/Bus Selector', [ss '/SelGps'], 'Position', [280 150 330 250]);
    set_param([ss '/SelGps'], 'OutputSignals', 'latitude,longitude');
    add_block('ros2lib/Subscribe', [ss '/OdomSub'], 'Position', [60 330 190 390]);
    set_param([ss '/OdomSub'], 'topicSource','Specify your own', 'topic','/wamv/sensors/position/ground_truth_odometry', 'messageType','nav_msgs/Odometry', 'sampleTime','Ts_tp');
    add_block('simulink/Signal Routing/Bus Selector', [ss '/SelOdom'], 'Position', [280 290 330 760]);
    set_param([ss '/SelOdom'], 'OutputSignals', ['pose.pose.position.x,pose.pose.position.y,pose.pose.orientation.x,pose.pose.orientation.y,' ...
         'pose.pose.orientation.z,pose.pose.orientation.w,twist.twist.linear.x,twist.twist.linear.y,twist.twist.angular.z']);
    C(ss, 'lat0', 'lat0_tp', 280, 800); C(ss, 'lon0', 'lon0_tp', 280, 860); C(ss, 'dgps', 'd_gps', 280, 920);
    addFcn(ss, 'Nav', [520 40 720 980], [ ...
'function [x_n, y_n, psi, u, v, r, x_true, y_true, valid] = Nav(gps_new, odo_new, lat, lon, ex, ey, qx, qy, qz, qw, bx, by, wz, lat0, lon0, d_gps)' newline ...
'%#codegen'                                                                      newline ...
'persistent seen_gps seen_odo'                                                   newline ...
'if isempty(seen_gps), seen_gps = false; seen_odo = false; end'                  newline ...
'if gps_new, seen_gps = true; end'                                               newline ...
'if odo_new, seen_odo = true; end'                                               newline ...
'valid = double(seen_gps && seen_odo);'                                          newline ...
'yaw = atan2(2*(qw*qz + qx*qy), 1 - 2*(qy*qy + qz*qz));'                         newline ...
'p   = pi/2 - yaw;  psi = atan2(sin(p), cos(p));'                                newline ...
'u =  bx;   v = -by;   r = -wz;'                                                 newline ...
'x_true = ey;   y_true = ex;'                                                    newline ...
'a  = 6378137.0;  e2 = 6.69437999014e-3;  s2 = sind(lat0)^2;'                    newline ...
'Rm = a*(1 - e2)/(1 - e2*s2)^1.5;  Rn = a/sqrt(1 - e2*s2);'                      newline ...
'xa = (lat - lat0)*pi/180*Rm;  ya = (lon - lon0)*pi/180*Rn*cosd(lat0);'          newline ...
'x_n = xa + d_gps*cos(psi);  y_n = ya + d_gps*sin(psi);'                         newline ...
'if valid < 0.5, x_n = 0; y_n = 0; psi = 0; u = 0; v = 0; r = 0; x_true = 0; y_true = 0; end']);
    L(ss, 'GpsSub/1', 'Nav/1'); L(ss, 'OdomSub/1', 'Nav/2'); L(ss, 'GpsSub/2', 'SelGps/1'); L(ss, 'OdomSub/2', 'SelOdom/1');
    for k = 1:2, L(ss, sprintf('SelGps/%d', k),  sprintf('Nav/%d', k+2)); end
    for k = 1:9, L(ss, sprintf('SelOdom/%d', k), sprintf('Nav/%d', k+4)); end
    L(ss, 'lat0/1', 'Nav/14'); L(ss, 'lon0/1', 'Nav/15'); L(ss, 'dgps/1', 'Nav/16');
    tg = {'x_n','y_n','psi','u','v','r','x_true','y_true','valid'};
    for k = 1:9, G(ss, tg{k}, 860, 60 + (k-1)*100); L(ss, sprintf('Nav/%d', k), ['Go_' tg{k} '/1']); end
end

function addGcs(m, pos)
    ss = newSub(m, 'GCS', pos);
    tags = busTags();   n = numel(tags);
    add_block('simulink/Signal Routing/Mux', [ss '/Mux'], 'Inputs', num2str(n + 5), 'Position', [220 30 228 30 + (n + 5)*45]);
    for k = 1:n
        f = F(ss, tags{k}, 60, 40 + (k-1)*45); L(ss, [f '/1'], sprintf('Mux/%d', k));
    end
    add_block('simulink/Sources/Digital Clock', [ss '/Clk'], 'Position', [60 40+n*45 130 65+n*45], 'SampleTime','Ts_tp');
    L(ss, 'Clk/1', sprintf('Mux/%d', n + 1));
    f = F(ss, 'mode_tag', 60, 40+(n+1)*45); L(ss, [f '/1'], sprintf('Mux/%d', n + 2));
    cmds = {'u_d','v_d','psi_d'};          % Guidance 명령 — GCS 그래프에 점선으로 겹치고 log_tp 에도 남는다 (4-D4~D7)
    for k = 1:3
        f = F(ss, cmds{k}, 60, 40 + (n+1+k)*45); L(ss, [f '/1'], sprintf('Mux/%d', n + 2 + k));
    end
    add_block('simulink/Discrete/Zero-Order Hold', [ss '/Hold'], 'Position', [300 365 340 395], 'SampleTime', 'Ts_tp');
    addFcn(ss, 'GcsFcn', [440 340 600 420], [ ...
'function ok = GcsFcn(bus)'                                                       newline ...
'%#codegen'                                                                      newline ...
'% bus = [x_n y_n psi u v r FL FR FB X Y N x_true y_true valid  t  mode  u_d v_d psi_d]' newline ...
'coder.extrinsic(''TP_gcs'', ''TP_mode_label'');'                                newline ...
'ok = 1;'                                                                        newline ...
'TP_gcs(bus(1:15), bus(16));'                                                    newline ...
'TP_mode_label(bus(17), bus(16), bus(18:20), bus(1:6));   % 모드 글자(= Stateflow 상태) + 명령을 그래프에 점선으로']);
    add_block('simulink/Sinks/Terminator', [ss '/End'], 'Position', [680 370 700 390]);
    G(ss, 'bus_tp', 440, 480);
    L(ss, 'Mux/1', 'Hold/1'); L(ss, 'Hold/1', 'GcsFcn/1'); L(ss, 'Hold/1', 'Go_bus_tp/1'); L(ss, 'GcsFcn/1', 'End/1');
    %  Mission 의 mode 를 태그로 (최상위 선 대신)
    add_block('simulink/Signal Routing/Goto', [m '/Go_mode_tag'], 'Position', [700 240 780 265], 'GotoTag', 'mode_tag', 'TagVisibility', 'global');
    add_line(m, 'Mission/1', 'Go_mode_tag/1', 'autorouting', 'on');
end

function addLogging(m, pos)
    ss = newSub(m, 'Logging', pos);
    f = F(ss, 'bus_tp', 60, 60);
    add_block('simulink/Sinks/To Workspace', [ss '/log_tp'], 'Position', [220 55 320 90]);
    set_param([ss '/log_tp'], 'VariableName','log_tp', 'SaveFormat','Timeseries', 'SampleTime','Ts_tp');
    L(ss, [f '/1'], 'log_tp/1');
end
