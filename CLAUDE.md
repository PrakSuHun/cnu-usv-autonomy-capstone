# CLAUDE.md — 이 저장소에서 Claude 가 지켜야 할 것

- **먼저 `docs/HANDOFF.md` 를 읽는다.** 프로젝트 상태·환경·남은 작업(§4 TCP 중계 하네스)·함정이 전부 거기 있다. "바로 시작해" 는 HANDOFF §4-5(남은 일)를 뜻한다. Simulink 폐루프는 `bash scripts/sl_cycle.sh <태그>` 로 돈다.
- 사용자: 박수훈 (충남대 선박해양공학과 202001711). 발표 2026-12-16 12:30. 응답은 한국어.
- 시뮬레이터는 Docker 컨테이너 `usv` 안에 있다. 정지는 반드시 `docker exec usv bash /home/cnu/scripts/stop_sim.sh` 단독 실행. `docker exec … bash -c` 명령줄에 `ros2`·`_node`·`topic echo` 문자열과 `pkill` 을 같이 넣지 말 것(자기 셸이 죽는다).
- `scripts/`·`tools/` 를 고치면 `docker cp` 로 컨테이너에 복사해야 반영된다. `ros2_ws`·`output` 은 마운트라 즉시 반영.
- 성공 판정은 자체 로그가 아니라 시뮬레이터 기록(`/usv/status`, `/vrx/contacts`)으로 한다. 한 번 성공을 성공이라 부르지 말고 반복 실행한다.
- 커밋 메시지는 한국어, 끝에 `Co-Authored-By: Claude …` 줄. 작업 단위마다 커밋·푸시(`origin main`).
- 정직하게: 가상 센서 사용, Simulink 는 TCP 중계 하네스로 돌린 것(ROS 2 블록 직접 연동 미검증) 같은 한계는 README·발표자료에 그대로 적는다.
