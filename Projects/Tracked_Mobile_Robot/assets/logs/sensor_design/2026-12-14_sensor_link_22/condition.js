// Evaluated in the dedicated TMR page only. No command/key injection.
function endOneSocket(origin, expectedBoot, expectedSession) {
  if (location.origin !== origin || location.pathname !== '/' || window !== window.top ||
      !connected() || !focused() || !intent || motion !== null || releaseZero ||
      socket.url !== 'ws://' + location.host + '/ws' ||
      session !== expectedSession || boot !== expectedBoot || !offer ||
      offer.phase !== 'ACTIVE' || offer.owner_session !== session ||
      !latestTel || performance.now()-latestTelAt > 150 ||
      latestTel.boot_id !== boot || latestTel.state !== 'ARMED' ||
      latestTel.startup_state !== 'READY' || latestTel.stm_stale || !latestTel.stm_connected ||
      latestTel.stm_age_ms > 200 ||
      !['vx_mmps','w_mradps','left_pwm','right_pwm','left_cps','right_cps','err','drop']
        .every(key=>latestTel[key]===0)) return false;
  socket.close();
  return true;
}
