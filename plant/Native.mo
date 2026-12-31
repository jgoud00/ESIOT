package Native "The exported models with their inputs built in, so OpenModelica can run the same events alone. SIMULATION ONLY"
  model Load
    parameter Real t_on = 0.0213, t_dip = 0.1, t_back = 0.15, t_off = 0.2513;
    SwitchedLoad m;
  equation
    m.energise = time >= t_on and time < t_off;
    m.v_supply = if time >= t_dip and time < t_back then 0.5 else 1;
  end Load;

  model Pump
    parameter Real v0 = 1, dip_t = 1e9, dip_v = 1, dip_len = 0, t_on = 0.01, t_off = 1e9, t_lost = 1e9, t_found = 1e9;
    parameter Real t_fault = 1e9, t_recover = 1e9, ramp = 1, prime_left = 1;
    PumpGuardian m;
  equation
    m.v_supply = if time >= dip_t and time < dip_t + dip_len then v0 * dip_v else v0;
    m.energise = time >= t_on and time < t_off;
    m.line_lost = time >= t_lost and time < t_found;
    m.fault = max(min((time - t_fault) / ramp, 1), 0) * (1 - max(min((time - t_recover) / ramp, 1), 0));
    m.prime_target = if time < t_fault then m.prime0 elseif time < t_recover then min(prime_left, m.prime0) else 1;
  end Pump;
end Native;
