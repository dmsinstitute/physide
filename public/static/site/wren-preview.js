const PKG_ID = "wren-4";

(async function init3D() {
  const canvas = document.getElementById("pkgView3d");
  const hint = document.getElementById("pkg3dHint");
  let scene;
  try {
    const resp = await fetch("/static/designs/wren-4-scene.json");
    scene = await resp.json();
  } catch (err) {
    hint.textContent = "Failed to load 3D geometry.";
    return;
  }
  if (!scene || !scene.objects || !scene.objects.length) {
    hint.textContent = "No 3D solid meshes in assembly.";
    return;
  }
  const gl = canvas.getContext("webgl", {antialias: true, depth: true});
  if (!gl) {
    hint.textContent = scene.objects.length + " solids (WebGL unavailable in this browser).";
    return;
  }
  const bounds = scene.bounds_m || {minimum: [-0.2,-0.2,-0.2], maximum: [0.2,0.2,0.2]};
  const centre = [0,1,2].map(i => (bounds.minimum[i] + bounds.maximum[i]) / 2);
  const span = Math.max(...[0,1,2].map(i => bounds.maximum[i] - bounds.minimum[i]), 1e-3);
  let yaw = -0.9, pitch = 0.42, dist = span * 2.1, explode = 0, spinning = false;
  let dragging = false, lastX = 0, lastY = 0;

  function hexRgb(hex) {
    const h = (hex || "#8da0b3").replace("#", "");
    return [0,2,4].map(i => parseInt(h.substr(i,2) || "80", 16) / 255);
  }
  const positions = [], normals = [], colors = [], centroids = [];
  for (const obj of scene.objects) {
    const rgb = hexRgb(obj.color_hex);
    let cx = 0, cy = 0, cz = 0;
    for (const v of obj.vertices) { cx += v[0]; cy += v[1]; cz += v[2]; }
    const n = obj.vertices.length || 1;
    const oc = [cx/n, cy/n, cz/n];
    const smooth = obj.normals && obj.normals.length === obj.vertices.length;
    for (const tri of obj.triangles) {
      const a = obj.vertices[tri[0]], b = obj.vertices[tri[1]], c = obj.vertices[tri[2]];
      const u = [b[0]-a[0], b[1]-a[1], b[2]-a[2]], w = [c[0]-a[0], c[1]-a[1], c[2]-a[2]];
      let nx = u[1]*w[2]-u[2]*w[1], ny = u[2]*w[0]-u[0]*w[2], nz = u[0]*w[1]-u[1]*w[0];
      const l = Math.hypot(nx, ny, nz) || 1; nx /= l; ny /= l; nz /= l;
      for (let k = 0; k < 3; k++) {
        const v = [a,b,c][k], nm = smooth ? obj.normals[tri[k]] : [nx,ny,nz];
        positions.push(v[0],v[1],v[2]); normals.push(nm[0],nm[1],nm[2]);
        colors.push(rgb[0],rgb[1],rgb[2]); centroids.push(oc[0],oc[1],oc[2]);
      }
    }
  }
  const count = positions.length / 3;
  const VS = `attribute vec3 aPos,aNormal,aColor,aCentroid; uniform mat4 uProj,uView; uniform float uExplode; uniform vec3 uCentre; varying vec3 vN,vC; void main(){ vec3 p=aPos+(aCentroid-uCentre)*uExplode; vN=aNormal; vC=aColor; gl_Position=uProj*uView*vec4(p,1.0); }`;
  const FS = `precision mediump float; varying vec3 vN,vC; void main(){ vec3 N=normalize(vN); vec3 L=normalize(vec3(0.4,-0.5,0.8)); float d=max(abs(dot(N,L)),0.22); gl_FragColor=vec4(vC*(0.35+0.65*d),1.0); }`;
  function compile(t, s) { const sh = gl.createShader(t); gl.shaderSource(sh, s); gl.compileShader(sh); return sh; }
  const prog = gl.createProgram();
  gl.attachShader(prog, compile(gl.VERTEX_SHADER, VS));
  gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, FS));
  gl.linkProgram(prog); gl.useProgram(prog);
  function bind(name, arr) {
    const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(arr), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(prog, name);
    gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 3, gl.FLOAT, false, 0, 0);
  }
  bind("aPos", positions); bind("aNormal", normals); bind("aColor", colors); bind("aCentroid", centroids);
  gl.enable(gl.DEPTH_TEST);
  const uProj = gl.getUniformLocation(prog, "uProj");
  const uView = gl.getUniformLocation(prog, "uView");
  const uExplode = gl.getUniformLocation(prog, "uExplode");
  const uCentre = gl.getUniformLocation(prog, "uCentre");
  function persp(fovy, asp, n, f) { const k=1/Math.tan(fovy/2); return [k/asp,0,0,0,0,k,0,0,0,0,(f+n)/(n-f),-1,0,0,2*f*n/(n-f),0]; }
  function lookAt(e, t, up) {
    const z=[e[0]-t[0],e[1]-t[1],e[2]-t[2]]; let l=Math.hypot(...z)||1; z.forEach((_,i)=>z[i]/=l);
    const x=[up[1]*z[2]-up[2]*z[1],up[2]*z[0]-up[0]*z[2],up[0]*z[1]-up[1]*z[0]]; l=Math.hypot(...x)||1; x.forEach((_,i)=>x[i]/=l);
    const y=[z[1]*x[2]-z[2]*x[1],z[2]*x[0]-z[0]*x[2],z[0]*x[1]-z[1]*x[0]];
    return [x[0],y[0],z[0],0,x[1],y[1],z[1],0,x[2],y[2],z[2],0,-(x[0]*e[0]+x[1]*e[1]+x[2]*e[2]),-(y[0]*e[0]+y[1]*e[1]+y[2]*e[2]),-(z[0]*e[0]+z[1]*e[1]+z[2]*e[2]),1];
  }
  function draw() {
    const w = Math.max(1, Math.floor(canvas.clientWidth * devicePixelRatio));
    const h = Math.max(1, Math.floor(canvas.clientHeight * devicePixelRatio));
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    gl.viewport(0, 0, w, h); gl.clearColor(0.04, 0.06, 0.09, 1);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    const eye = [centre[0]+dist*Math.cos(pitch)*Math.cos(yaw), centre[1]+dist*Math.cos(pitch)*Math.sin(yaw), centre[2]+dist*Math.sin(pitch)];
    gl.uniformMatrix4fv(uProj, false, persp(0.85, Math.max(0.2, w/h), span*0.01, span*40));
    gl.uniformMatrix4fv(uView, false, lookAt(eye, centre, [0,0,1]));
    gl.uniform1f(uExplode, explode); gl.uniform3fv(uCentre, centre);
    gl.drawArrays(gl.TRIANGLES, 0, count);
  }
  canvas.addEventListener("pointerdown", e => { dragging=true; lastX=e.clientX; lastY=e.clientY; canvas.setPointerCapture(e.pointerId); });
  canvas.addEventListener("pointermove", e => { if(!dragging) return; yaw+=(e.clientX-lastX)*0.01; pitch=Math.max(-1.5,Math.min(1.5,pitch+(e.clientY-lastY)*0.01)); lastX=e.clientX; lastY=e.clientY; draw(); });
  canvas.addEventListener("pointerup", () => { dragging=false; });
  canvas.addEventListener("wheel", e => { e.preventDefault(); dist=Math.max(span*0.3,Math.min(span*8,dist+e.deltaY*span*0.002)); draw(); }, {passive:false});
  document.getElementById("pkgFit").onclick = () => { yaw=-0.9; pitch=0.42; dist=span*2.1; explode=0; draw(); };
  document.getElementById("pkgExplode").onclick = () => { explode = explode > 0 ? 0 : 0.45; draw(); };
  document.getElementById("pkgSpin").onclick = () => { spinning=!spinning; if(spinning) requestAnimationFrame(function s(){ if(!spinning) return; yaw+=0.006; draw(); requestAnimationFrame(s); }); };
  new ResizeObserver(draw).observe(canvas);
  draw();
  hint.textContent = scene.objects.length + " solids · drag to orbit · wheel to zoom";
})();
