function out = tcp_io(cmd, varargin)
%TCP_IO  Mac MATLAB ↔ Docker 컨테이너(tcp_bridge_node) TCP 중계 — DDS 가 안 통하는 개발 환경용
%
%   tcp_io('open' [, host, port])   접속하고 첫 자료를 받는다. 성공하면 true
%   y = tcp_io('read', t)           모델 시각 t 에 해당하는 가제보 자료까지 기다렸다가 가장 새것을 준다 (14x1)
%   tcp_io('write', FL, FR, FB, goal_rel, mode)
%   tcp_io('close')                 추력 0 을 보내고 끊는다
%   S = tcp_io('stat')              통신 통계
%
%   y = [x_n y_n psi u v r x_true y_true valid front_min avoid_rel avoid_clear bay t_gz]   (NED)
%
%   시간 맞추기 — 자료마다 가제보 시각이 붙어 온다. read 는 "첫 read 의 가제보 시각 + 모델 시각" 이 될 때까지
%   기다리므로 모델은 가제보보다 앞서 가지 않는다 (페이싱 대신). 모델이 늦으면 밀린 자료는 버리고 최신 것만 쓴다.

persistent S
out = 0;
switch cmd
    case 'open'
        host = '192.168.97.2'; port = 7777;                 % OrbStack 컨테이너 usv
        if nargin >= 2, host = varargin{1}; end
        if nargin >= 3, port = varargin{2}; end
        S = struct('c', [], 'buf', '', 'y', zeros(14, 1), 'tg0', NaN, 'nr', 0, 'nw', 0, 'late', 0, 'timeout', 0);
        S.c = tcpclient(host, port, 'Timeout', 5, 'ConnectTimeout', 5);
        w = tic;
        while S.y(9) < 0.5 && toc(w) < 10, S = pump(S); pause(0.01); end
        out = S.y(9) > 0.5;
    case 'read'
        out = zeros(14, 1);
        if isempty(S) || isempty(S.c), return; end
        S = pump(S);
        if isnan(S.tg0), S.tg0 = S.y(14) - varargin{1}; end
        want = S.tg0 + varargin{1} - 0.005;
        if S.y(14) > want + 0.2, S.late = S.late + 1; end   % 모델이 0.2 s 넘게 뒤처진 스텝 수
        w = tic;
        while S.y(14) < want
            if toc(w) > 2.0                                 % 가제보가 멎었다 — valid 를 내려 제어를 0 으로
                S.timeout = S.timeout + 1; out = S.y; out(9) = 0; return
            end
            pause(0.002); S = pump(S);
        end
        out = S.y;
    case 'write'
        if isempty(S) || isempty(S.c), return; end
        v = [varargin{1:4}];
        v(~isfinite(v)) = 0;
        write(S.c, uint8(sprintf('{"FL":%.3f,"FR":%.3f,"FB":%.3f,"goal_rel":%.5f,"mode":%d}\n', v, round(varargin{5}))));
        S.nw = S.nw + 1;
    case 'close'
        if ~isempty(S) && ~isempty(S.c)
            try
                for k = 1:3, write(S.c, uint8(sprintf('{"FL":0,"FR":0,"FB":0,"goal_rel":0,"mode":%d}\n', varargin{:}))); pause(0.05); end
            catch
            end
            S.c = [];
        end
    case 'stat'
        out = S;
end
end

function S = pump(S)
%PUMP  쌓인 바이트를 모두 읽어 마지막 완전한 한 줄만 푼다
n = S.c.NumBytesAvailable;
if n == 0, return; end
S.buf = [S.buf, char(read(S.c, n, 'uint8'))];
e = find(S.buf == newline);
if isempty(e), return; end
if numel(e) > 1, a = e(end-1) + 1; else, a = 1; end
d = jsondecode(S.buf(a:e(end)-1));
S.buf = S.buf(e(end)+1:end);
S.nr = S.nr + 1;
p = pi/2 - d.yaw;                                           % ENU → NED
S.y = [d.y; d.x; atan2(sin(p), cos(p)); d.u; -d.v; -d.r; d.yt; d.xt; d.valid; ...
       d.front_min; d.avoid_rel; d.avoid_clear; d.bay; d.t];
end
