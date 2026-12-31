model PumpGuardian "Pedrollo F 32/160B: supply, contactor, motor, shaft, pump, pipes, sump and heat. SIMULATION ONLY"
  // Same physics and parameters as sim/plant.py, written as equations and solved by OpenModelica. Default values: configs/
  // Electrical quantities use the stationary two-axis frame, amplitude invariant. The Modelica Standard Library is not used.

  function table "Straight lines between points, held at the ends"
    input Real x;
    input Real xs[:];
    input Real ys[size(xs, 1)];
    output Real y;
  protected
    Integer k = 1;
  algorithm
    while k < size(xs, 1) - 1 and x > xs[k + 1] loop
      k := k + 1;
    end while;
    y := ys[k] + (ys[k + 1] - ys[k]) * max(min((x - xs[k]) / (xs[k + 1] - xs[k]), 1), 0);
  end table;

  constant Real pi = 3.141592653589793;
  constant Real V_RATED = 400 / sqrt(3);
  constant Real W_RATED = 2900 * 2 * pi / 60;
  constant Real WS = 2 * pi * 50;
  constant Real RHO_G = 998 * 9.81 / 60000 "W per m of head per L/min";
  constant Real FLOWS[8] = {0, 100, 150, 200, 250, 300, 350, 400};
  constant Real HEADS[8] = {31.0, 30.5, 29.8, 28.7, 27.0, 25.0, 22.0, 18.0};
  constant Real SHAFTS[8] = {940, 1340, 1540, 1720, 1880, 2000, 2100, 2170};
  constant Real NPSHR[8] = {1.9, 1.9, 1.94, 2.0, 2.09, 2.21, 2.38, 2.63};

  parameter Real r1 = 2.75, x = 4.0, sat = 0.25, mech = 37.5, r2 = 1.8600073320314834, xm = 68.61789225655905;
  parameter Real e0 = 219.3931022920578, g = 0.00039915685492044624, j = 0.008, stick = 0.2, dry = 0.3, p0 = 940, wear = 0, cav = 0.114;
  parameter Real r_source = 0.2, x_source = 0.15, r_cable = 0.44, x_cable = 0.006, freq = 50;
  parameter Real unbalance = 0, unbalance_angle = 0, h5 = 0, h7 = 0, t_close = 0.02, t_open = 0.01, dropout = 0.5, pickup = 0.7;
  parameter Real lift = 1.5, static = 10, pipe_m = 30, sump_area = 2, cover = 1, inflow = 300, p_atm = 10.33, p_vap = 0.32;
  parameter Real drain = 1.5, fill = 3, k_suction = 1e-5, k_valve = 3.1333333333333334e-5, k_pipe = 0.00012533333333333334;
  parameter Real ambient = 45, tw0 = 20, tf0 = 20, cw = 866, cf = 7000, still = 3, rwf = 0.08629345285168989, rfa = 0.09111666638231673;
  parameter Real valve_closed = 0, suction_closed = 0, friction = 1, jam = 0, prime0 = 1 "Fault sizes, applied in proportion to the input fault";
  parameter Real r_off = 1e6 "ohm, an open pole";
  parameter Real lost_at_supply = 1 "Where line_lost breaks phase a: 1 before the voltage sensors, 0 after them";

  input Real v_supply(unit = "1", start = 1) "Supply voltage, share of rated";
  input Boolean energise(start = false) "Contactor request";
  input Boolean line_lost(start = false) "Phase a dead";
  input Real fault(unit = "1", start = 0) "0 no fault, 1 fully developed";
  input Real prime_target(unit = "1", start = 1) "Share of the pump that fills with water";

  output Real vab(unit = "V"), vbc(unit = "V"), vca(unit = "V"), ia(unit = "A"), ib(unit = "A"), ic(unit = "A");
  output Real rpm(unit = "1/min"), Q(unit = "l/min"), torque(unit = "N.m"), pump_W(unit = "W"), head(unit = "m"), suction_m(unit = "m"), delivery_m(unit = "m");
  output Real npsh_margin(unit = "m"), prime(start = prime0, fixed = true, unit = "1"), level(start = 0, fixed = true, unit = "m");
  output Real winding_C(start = tw0, fixed = true, unit = "degC"), frame_C(start = tf0, fixed = true, unit = "degC");
  output Real losses_W(unit = "W") "Cable, copper, iron, friction and braking", hydraulic_W(unit = "W"), stored_J(unit = "J");
  output Real poles(unit = "1") "Share of poles carrying current";
  output Boolean closed(start = false, fixed = true) "Contacts closed";

protected
  parameter Real ls = x_source / WS, lc = x_cable / WS, lm = x / WS;
  parameter Real g0 = (1 - sat) * WS / xm, g6 = sat * WS / xm, ipsi = WS / (sqrt(2) * e0);
  parameter Real inertia = pipe_m / (pi / 4 * 0.05 ^ 2) / 9.81 / 60000 "m of head per (L/min)/s";
  Real psi_m[2](each start = 0, each fixed = true, each stateSelect = StateSelect.prefer) "Air-gap flux";
  Real psi_r[2](each start = 0, each fixed = true, each stateSelect = StateSelect.prefer) "Rotor flux";
  Real psi_s[2], i_s[2], i_r[2], i1[2], e[2], vs[2], tap[2], i[3], drop[3];
  Real w(start = 0, fixed = true, stateSelect = StateSelect.prefer);
  Real q_line(start = 0, fixed = true);
  Real r1h, r2h, theta, peak, magnetising, brake, r, inside, loss_s, loss, have, need, wet, shaft, push, target, cu1, cu2, fe, rub, passed;
  Boolean want(start = false, fixed = true), positive[3](each start = false, each fixed = true), conducting[3](each start = false, each fixed = true), line_on(start = true, fixed = true);
  Real due(start = 1e9, fixed = true);
equation
  // Supply
  theta = 2 * pi * freq * time;
  peak = sqrt(2) * V_RATED * v_supply;
  vs[1] = peak * (cos(theta) + unbalance * cos(theta + unbalance_angle) + h5 * cos(5 * theta) + h7 * cos(7 * theta));
  vs[2] = peak * (sin(theta) - unbalance * sin(theta + unbalance_angle) - h5 * sin(5 * theta) + h7 * sin(7 * theta));

  // Contactor: the coil needs voltage, the contacts take time, and each pole breaks at its next current zero
  want = energise and v_supply >= (if pre(closed) then dropout else pickup);
  when change(want) then
    due = time + (if want then t_close else t_open);
  end when;
  when time >= pre(due) then
    closed = want;
  end when;
  for k in 1:3 loop
    positive[k] = i[k] > 0;
    when {closed, change(positive[k])} then
      conducting[k] = closed;
    end when;
    drop[k] = (if conducting[k] then 0 else r_off) * i[k];
  end for;
  when {not line_lost, change(positive[1])} then
    line_on = not line_lost;
  end when;
  poles = sum(if conducting[k] and (k > 1 or line_on) then 1 / 3 else 0 for k in 1:3);

  // Cable and motor. The neutral floats, so only two axes carry current
  i = {i1[1], -i1[1] / 2 + sqrt(3) / 2 * i1[2], -i1[1] / 2 - sqrt(3) / 2 * i1[2]};
  r1h = r1 * (1 + 0.00393 * (winding_C - 20));
  r2h = r2 * (1 + 0.00403 * (winding_C - 20));
  tap = vs - lost_at_supply * {2 / 3 * (if line_on then 0 else r_off) * i[1], 0} - r_source * i1 - ls * der(i_s);
  vs - {2 / 3 * (if line_on then 0 else r_off) * i[1], 0} - {2 / 3 * drop[1] - (drop[2] + drop[3]) / 3, (drop[2] - drop[3]) / sqrt(3)} = (r_source + r_cable + r1h) * i1 + e;
  e = der(psi_s);
  i1 = i_s + g * e;
  psi_s = (ls + lc + lm) * i_s + psi_m;
  psi_r = lm * i_r + psi_m;
  magnetising = g0 + g6 * (ipsi ^ 2 * (psi_m[1] ^ 2 + psi_m[2] ^ 2)) ^ 3;
  i_s + i_r = magnetising * psi_m;
  der(psi_r) = {-r2h * i_r[1] - w * psi_r[2], -r2h * i_r[2] + w * psi_r[1]};
  torque = 1.5 * (psi_m[1] * i_s[2] - psi_m[2] * i_s[1]);
  brake = (jam * fault * 2200 / W_RATED + stick * exp(-(w / 10) ^ 2)) * tanh(w / 2);
  j * der(w) = torque - pump_W / noEvent(max(w, 1e-3 * W_RATED)) - brake - mech * w / W_RATED ^ 2;

  // Pump and pipes
  r = noEvent(max(w / W_RATED, 1e-3));
  inside = q_line / r + wear * 300;
  loss_s = k_suction * (q_line / max(1 - suction_closed * fault, 1e-3)) ^ 2;
  suction_m = level - lift - loss_s;
  have = p_atm - p_vap + suction_m;
  need = r * r * table(inside, FLOWS, NPSHR);
  npsh_margin = have - need;
  wet = prime * noEvent(max(1 - 0.03 * exp(min((1 - have / need) / cav, 6)), 0));
  head = wet * r * r * table(inside, FLOWS, HEADS);
  shaft = table(inside, FLOWS, SHAFTS) + (p0 - SHAFTS[1]) * noEvent(max(1 - inside / FLOWS[2], 0));
  pump_W = r ^ 3 * (wet * shaft + (1 - wet) * dry * 2000);
  delivery_m = suction_m + head;
  loss = k_valve * (q_line / max(1 - valve_closed * fault, 1e-3)) ^ 2 + k_pipe * (1 + (friction - 1) * fault) * q_line ^ 2;
  push = suction_m + head - (static - lift) - loss;
  // No events in the next lines: both quantities come to rest on their own threshold, which would restart the solver at every step
  der(q_line) = if noEvent(q_line <= 0 and push < 0) then 0 else push / inertia "Check valve";
  der(level) = (inflow - q_line) / 60000 / sump_area;
  target = if level < -cover then 0 else prime_target;
  der(prime) = noEvent(max(-1 / drain, min(1 / fill, (target - prime) / 0.002))) "Fixed rate, then settles within 2 ms";

  // Heat
  cu1 = 1.5 * r1h * (i1 * i1);
  cu2 = 1.5 * r2h * (i_r * i_r);
  fe = 1.5 * g * (e * e);
  rub = mech * (w / W_RATED) ^ 2;
  passed = (winding_C - frame_C) / rwf;
  cw * der(winding_C) = cu1 - passed;
  cf * der(frame_C) = cu2 + fe + rub + passed - (frame_C - ambient) / (rfa * (if w > 0.5 * W_RATED then 1 else still));

  // Outputs
  ia = i[1];
  ib = i[2];
  ic = i[3];
  vab = 1.5 * tap[1] - sqrt(3) / 2 * tap[2];
  vbc = sqrt(3) * tap[2];
  vca = -1.5 * tap[1] - sqrt(3) / 2 * tap[2];
  rpm = w * 60 / (2 * pi);
  Q = q_line;
  hydraulic_W = RHO_G * head * q_line;
  losses_W = 1.5 * r_cable * (i1 * i1) + cu1 + cu2 + fe + rub + brake * w;
  stored_J = j * w ^ 2 / 2 + 0.75 * ((lc + lm) * (i_s * i_s) + lm * (i_r * i_r)
             + (psi_m * psi_m) * (g0 + g6 * (ipsi ^ 2 * (psi_m * psi_m)) ^ 3 / 4));
end PumpGuardian;
