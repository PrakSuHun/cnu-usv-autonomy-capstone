function S = run_tp_tcp(tag, rec)
%RUN_TP_TCP  Mac 의 Simulink 로 컨테이너 속 가제보 배를 끝까지 몬다 (폐루프)
%
%   >> cd matlab; run_tp_tcp            % 먼저 컨테이너에서 run_simulink_mode.sh 를 띄워 둘 것
%   >> run_tp_tcp('a1', true)           % GCS 창을 모델 시각 2 s 마다 ../output/sl_a1_gcs/ 에 남긴다
%
%   끝나면 ../output/sl_<tag>_simulink.mat 에 GCS 기록(NED)과 통신 통계를, sl_<tag>_cmd.csv 에 명령 대비 실제를 남긴다. 성공 판정은 컨테이너 쪽 기록으로 한다.
if nargin < 1, tag = datestr(now, 'HHMMSS'); end %#ok<TNOW1,DATST>
if nargin < 2, rec = false; end
here = fileparts(mfilename('fullpath')); cd(here);
evalin('base', 'setup');
m = 'TP_auto_tcp';
if ~exist(fullfile(here, [m '.slx']), 'file'), build_tp_tcp; end
load_system(fullfile(here, [m '.slx']));
out = fullfile(fileparts(here), 'output');
if rec, setappdata(0, 'TP_shot', struct('dir', fullfile(out, ['sl_' tag '_gcs']), 'every', 2.0));
elseif isappdata(0, 'TP_shot'), rmappdata(0, 'TP_shot'); end
w = tic;
sim(m);
S = TP_gcs('result');
link = tcp_io('stat'); link = rmfield(link, {'c','buf'}); %#ok<NASGU>
save(fullfile(out, ['sl_' tag '_simulink.mat']), 'S', 'link');
C = TP_mode_label('log');            % 명령 대비 실제 (tools/rms_check.py 가 RMS 를 낸다)
fid = fopen(fullfile(out, ['sl_' tag '_cmd.csv']), 'w');
fprintf(fid, 't,mode,psi,u,v,x_n,y_n,psi_d,u_d,v_d,x_cmd,y_cmd\n');
fprintf(fid, '%.2f,%d,%.4f,%.3f,%.3f,%.2f,%.2f,%.4f,%.3f,%.3f,%.2f,%.2f\n', C');
fclose(fid);
fprintf('[run_tp_tcp] 벽시계 %.0f s · 기록 %d 점\n', toc(w), S.n);
end
