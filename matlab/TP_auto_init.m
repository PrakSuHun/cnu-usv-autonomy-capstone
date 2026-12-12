function TP_auto_init(mdl)
%TP_AUTO_INIT  자율운항 모델의 InitFcn — setup.m 을 깔고 교수님 TP_manual_init 의 VRX 준비(Domain ID·토픽·RTF 페이싱·GCS 창)를 그대로 쓴다
mdl = char(mdl);
here = fileparts(get_param(mdl, 'FileName'));
if isempty(here), here = fileparts(mfilename('fullpath')); end
addpath(here);
evalin('base', 'setup');                      % 경로 + 미션·제어 파라미터
setappdata(0, 'TP_skip_setup', true);         % TP_manual_init 이 TP_manual_setup 을 다시 돌려 gcs_window 등을 덮지 않게
assignin('base', 'gcs_window', 900);          % 한 화면에 전 구간
assignin('base', 'animate_every', 1.0);
TP_manual_init(mdl);
rmappdata(0, 'TP_skip_setup');
if isappdata(0, 'TP_mode_h'), rmappdata(0, 'TP_mode_h'); end
end
