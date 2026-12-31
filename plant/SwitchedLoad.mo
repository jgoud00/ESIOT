model SwitchedLoad "Smallest useful export: a coil and resistor behind a switch that breaks at zero current. SIMULATION ONLY"
  parameter Real r(unit = "Ohm") = 40;
  parameter Real l(unit = "H") = 0.1;
  parameter Real r_off(unit = "Ohm") = 1e6 "Resistance of an open pole";
  parameter Real f(unit = "Hz") = 50;
  input Real v_supply(unit = "1", start = 1) "Supply voltage, share of 230 V RMS";
  input Boolean energise(start = false) "Keep the switch closed";
  output Real v(unit = "V");
  output Real i(unit = "A", start = 0, fixed = true);
  output Boolean conducting(start = false, fixed = true);
protected
  Boolean positive(start = false, fixed = true);
equation
  v = sqrt(2) * 230 * v_supply * sin(2 * 3.141592653589793 * f * time);
  v = (r + (if conducting then 0 else r_off)) * i + l * der(i);
  positive = i > 0;
  when {energise, change(positive)} then
    conducting = energise;
  end when;
end SwitchedLoad;
