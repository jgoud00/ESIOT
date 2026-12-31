// Draws viewer/assets/pump.glb with plain WebGL. No library is needed, so the page works without a network.
"use strict";

const Mat = {
  multiply(a, b) { const o = new Float32Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) for (let k = 0; k < 4; k++) o[c * 4 + r] += a[k * 4 + r] * b[c * 4 + k]; return o; },
  place([x, y, z], s = [1, 1, 1], turnX = 0, turnZ = 0) {
    const c = Math.cos(turnX), n = Math.sin(turnX), cz = Math.cos(turnZ), nz = Math.sin(turnZ);
    return new Float32Array([s[0] * cz, s[0] * nz * c, s[0] * nz * n, 0, -s[1] * nz, s[1] * cz * c, s[1] * cz * n, 0, 0, -s[2] * n, s[2] * c, 0, x, y, z, 1]);
  },
  perspective(f, aspect, near, far) { const k = 1 / Math.tan(f / 2); return new Float32Array([k / aspect, 0, 0, 0, 0, k, 0, 0, 0, 0, (far + near) / (near - far), -1, 0, 0, 2 * far * near / (near - far), 0]); },
  look(eye, at) {
    const unit = v => { const l = Math.hypot(...v); return v.map(x => x / l); }, cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
    const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], z = unit(eye.map((e, k) => e - at[k])), x = unit(cross([0, 1, 0], z)), y = cross(z, x);
    return new Float32Array([x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -dot(x, eye), -dot(y, eye), -dot(z, eye), 1]);
  },
};

function readGlb(bytes) {
  const view = new DataView(bytes.buffer), size = view.getUint32(12, true);
  const g = JSON.parse(new TextDecoder().decode(bytes.subarray(20, 20 + size))), start = 28 + size;
  const array = k => {
    const a = g.accessors[k], b = g.bufferViews[a.bufferView], n = a.count * { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 }[a.type];
    const at = start + (b.byteOffset || 0) + (a.byteOffset || 0), Kind = { 5121: Uint8Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array }[a.componentType];
    return new Kind(bytes.buffer.slice(at, at + n * Kind.BYTES_PER_ELEMENT));
  };
  return g.nodes.filter(n => n.mesh !== undefined).map(n => ({
    name: n.name, at: n.translation || [0, 0, 0],
    parts: g.meshes[n.mesh].primitives.map(p => {
      const m = g.materials[p.material];
      return { position: array(p.attributes.POSITION), normal: array(p.attributes.NORMAL), index: Uint32Array.from(array(p.indices)), colour: (m.pbrMetallicRoughness || {}).baseColorFactor || [1, 1, 1, 1], material: m.name };
    }),
  }));
}

class Scene {
  constructor(canvas, bytes) {
    this.canvas = canvas;
    const gl = this.gl = canvas.getContext("webgl2", { antialias: true, alpha: false });
    if (!gl) throw new Error("This browser cannot show 3D (WebGL 2 is missing). The curves still work.");
    const shader = (kind, text) => { const s = gl.createShader(kind); gl.shaderSource(s, text); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; };
    const p = this.program = gl.createProgram();
    gl.attachShader(p, shader(gl.VERTEX_SHADER, `#version 300 es
      layout(location=0) in vec3 position; layout(location=1) in vec3 normal; uniform mat4 camera, model; out vec3 n, w;
      void main() { vec4 q = model * vec4(position, 1.); w = q.xyz; n = mat3(model) * normal; gl_Position = camera * q; }`));
    gl.attachShader(p, shader(gl.FRAGMENT_SHADER, `#version 300 es
      precision highp float; in vec3 n, w; uniform vec4 colour; uniform vec3 eye; out vec4 o;
      void main() { vec3 u = normalize(n), v = normalize(eye - w); if (dot(u, v) < 0.) u = -u; vec3 l = normalize(vec3(-.35, .8, .6));
        float d = max(dot(u, l), 0.), s = pow(max(dot(u, normalize(l + v)), 0.), 40.) * .25; vec3 c = colour.rgb * (.42 + .16 * u.y + .72 * d) + s;
        o = vec4(pow(c, vec3(1. / 2.2)), colour.a); }`));
    gl.linkProgram(p);
    gl.useProgram(p);
    this.at = Object.fromEntries(["camera", "model", "colour", "eye"].map(k => [k, gl.getUniformLocation(p, k)]));
    this.nodes = {};
    for (const n of readGlb(bytes)) {
      for (const part of n.parts) {
        part.vao = gl.createVertexArray();
        gl.bindVertexArray(part.vao);
        [part.position, part.normal].forEach((data, k) => { gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW); gl.enableVertexAttribArray(k); gl.vertexAttribPointer(k, 3, gl.FLOAT, false, 0, 0); });
        gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
        gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, part.index, gl.STATIC_DRAW);
        if (part.material === "pipe") part.colour = [...part.colour.slice(0, 3), .38];  // see-through, so that the drops show
      }
      this.nodes[n.name] = n;
    }
    this.turn = -.35; this.tilt = .30; this.far = 7.4;
    canvas.addEventListener("pointerdown", e => canvas.setPointerCapture(e.pointerId));
    canvas.addEventListener("pointermove", e => { if (e.buttons) { this.turn -= e.movementX * .006; this.tilt = Math.min(Math.max(this.tilt + e.movementY * .005, -.1), 1.4); this.changed = true; } });
    canvas.addEventListener("wheel", e => { e.preventDefault(); this.far = Math.min(Math.max(this.far * Math.exp(e.deltaY * .001), 3), 16); this.changed = true; }, { passive: false });
    this.paths = { suction: [[-1.9, -1.1, 0], [-1.9, .5, 0], [0, .5, 0]], delivery: [[0, .5, 0], [0, 2.05, 0], [2.55, 2.05, 0], [2.55, 1.0, 0]] };
  }
  static along(path, s) {
    for (let k = 0; k + 1 < path.length; k++) {
      const [a, b] = [path[k], path[k + 1]], l = Math.hypot(...a.map((x, j) => b[j] - x));
      if (s <= l) return a.map((x, j) => x + (b[j] - x) * s / l);
      s -= l;
    }
    return null;
  }

  // pose: {level, angle, litres, closed, prime, outlet_closed, flow}
  draw(pose) {
    const gl = this.gl, c = this.canvas, ratio = Math.min(devicePixelRatio, 2), w = Math.round(c.clientWidth * ratio), h = Math.round(c.clientHeight * ratio);
    if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
    gl.viewport(0, 0, w, h);
    gl.clearColor(.925, .935, .945, 1);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.enable(gl.DEPTH_TEST);
    const aim = [.25, .5, 0], far = this.far * Math.max(1, 1.5 / (w / h));
    const eye = [aim[0] + far * Math.sin(this.turn) * Math.cos(this.tilt), aim[1] + far * Math.sin(this.tilt), aim[2] + far * Math.cos(this.turn) * Math.cos(this.tilt)];
    gl.uniformMatrix4fv(this.at.camera, false, Mat.multiply(Mat.perspective(.72, w / h, .1, 60), Mat.look(eye, aim)));
    gl.uniform3fv(this.at.eye, eye);
    const list = [];
    for (const n of Object.values(this.nodes)) {
      if (n.name === "drop") continue;
      let at = n.at, size = [1, 1, 1], turnX = 0, turnZ = 0;
      if (n.name === "shaft") turnX = pose.angle;
      if (n.name === "valve_wheel") turnZ = pose.outlet_closed * 9;
      if (n.name === "contact_bridge") at = [at[0] - (pose.closed ? 0 : .09), at[1], at[2]];
      if (n.name === "water") size = [1, Math.min(Math.max(1.1 + pose.level * .35, .02), 1.4), 1];  // the level moves only centimetres
      list.push([n, Mat.place(at, size, turnX, turnZ)]);
    }
    const gap = .32, shift = (pose.litres * .5) % gap;  // drops follow the pumped volume
    for (const [name, path] of Object.entries(this.paths)) {
      const wet = name === "suction" ? pose.prime > .02 : pose.prime > .02 || pose.flow > 1;
      for (let s = shift; wet; s += gap) {
        const at = Scene.along(path, s);
        if (!at) break;
        if (name === "delivery" && at[0] === 2.55 && at[1] < 1.8 && pose.flow < 1) continue;  // nothing leaves the pipe
        list.push([this.nodes.drop, Mat.place(at)]);
      }
    }
    const show = clear => { for (const [n, m] of list) for (const p of n.parts) if ((p.colour[3] < 1) === clear) { gl.uniformMatrix4fv(this.at.model, false, m); gl.uniform4fv(this.at.colour, n.name === "drop" ? [.08, .38, .82, 1] : p.colour); gl.bindVertexArray(p.vao); gl.drawElements(gl.TRIANGLES, p.index.length, gl.UNSIGNED_INT, 0); } };
    for (const [n] of list) if (n.name === "drop") n.parts[0].colour[3] = 1;
    gl.disable(gl.BLEND); gl.depthMask(true); show(false);
    gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false); show(true);
    gl.depthMask(true);
  }
}
