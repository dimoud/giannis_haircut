/* Δύο εφέ WebGL2 για τη σκηνή της αρχικής. Χωρίς WebGL2 επιστρέφουν null και μένει η απλή εκδοχή.
 *   SkiniGL.morfi(canvas, prin, meta, ζώνη μαλλιών)  → grapse(k): το «μετά» κατεβαίνει σε τούφες με φωτεινή χρυσή άκρη
 *   SkiniGL.kourtina(canvas)           → grapse(t, xroma): κουρτίνα μαλλιών που περνά και σκεπάζει την οθόνη
 * Σχεδιάζουν μόνο όταν αλλάζει η πρόοδος· κανένας μόνιμος βρόχος. */
(function (W) {
  'use strict';
  var VS = '#version 300 es\nin vec2 a;out vec2 v;void main(){v=vec2(a.x*.5+.5,.5-a.y*.5);gl_Position=vec4(a,0.,1.);}';
  var KOINO = '#version 300 es\nprecision highp float;in vec2 v;out vec4 o;' +
    'float h1(float n){return fract(sin(n*127.1)*43758.5453);}' +
    'float n1(float x){float i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(h1(i),h1(i+1.),f);}' +
    'float h2(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}' +
    'float n2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}';
  var MORFI = KOINO + 'uniform sampler2D A,B;uniform float k;uniform vec4 zn;void main(){' +
    'float x=v.x+.014*sin(v.y*13.+v.x*9.);' +
    'float off=(n1(x*8.)-.5)*.30+(n1(x*31.+7.)-.5)*.15+(n1(x*170.+3.)-.5)*.07;' +
    'float d=mix(-.34,1.34,k)+off-v.y;' +
    'float m=smoothstep(-.012,.05,d);' +
    'float g=exp(-abs(d-.012)*17.)*step(.0005,k)*step(k,.9995);' +
    'vec2 uv=v;' +
    // η λάμψη μένει στα μαλλιά: zn = αριστερό όριο, δεξί όριο, κάτω όριο, ένταση
    'float zo=smoothstep(zn.x-.03,zn.x+.03,v.x)*(1.-smoothstep(zn.y-.03,zn.y+.03,v.x))*(1.-smoothstep(zn.z-.10,zn.z,v.y));' +
    'uv.x+=(n2(vec2(v.x*22.,v.y*4.+k*7.))-.5)*.026*g*zo;uv.y-=.04*g*zo*n1(x*46.);' +
    'vec4 a=texture(A,uv),b=texture(B,uv),c=mix(a,b,m);' +
    'float dif=smoothstep(.02,.16,length(b.rgb-a.rgb)+abs(a.a-b.a));' +
    'float f=n1(x*210.);float s=g*(.12+.88*dif)*(.25+1.25*f*f);' +
    'vec3 xr=mix(vec3(.93,.62,.2),vec3(1.,.93,.7),f)*s*zo*zn.w*c.a;' +
    'o=vec4(min(c.rgb+xr,vec3(1.)),c.a);}';
  /* Οι τρίχες τρέχουν οριζόντια πάνω σε κυματιστό πεδίο. e = εγκάρσια θέση (ποια τρίχα), x = κατά μήκος. */
  var KOURTINA = KOINO + 'uniform float t,asp;uniform vec3 c0,c1,c2;void main(){' +
    'vec2 p=vec2(v.x*asp,v.y);float w=t*2.2;' +
    'float e=p.y+.15*sin(p.x*1.7+w)+.06*sin(p.x*3.9-w*1.6+p.y*3.)+.022*sin(p.x*8.+p.y*9.+w*2.);' +
    'float l=n1(e*6.+2.),l2=n1(e*19.+5.),f=n1(e*120.),ff=n1(e*430.);' +
    // κάθε τούφα έχει δική της αρχή και ουρά· οι λεπτές τρίχες προεξέχουν
    'float ak=(l-.5)*.62+(l2-.5)*.24+(f-.5)*.12+(ff-.5)*.06;' +
    'float lead=mix(1.55,-1.05,smoothstep(0.,.62,t))+ak;' +
    'float trail=mix(2.05,-.55,smoothstep(.38,1.,t))-ak*.9;' +
    'float ar=v.x-lead,de=trail-v.x;' +
    'float kal=smoothstep(0.,.10,ar-ff*.10)*smoothstep(0.,.10,de-ff*.10);' +
    'if(kal<.004){o=vec4(0.);return;}' +
    'float kyma=n2(vec2(p.x*1.3-w*.5,e*5.));' +
    'float vol=.5+.5*sin(e*34.+l*7.+1.6*sin(p.x*1.1+l*6.));' +
    'float ton=.30*l2+.30*f+.22*ff+.28*kyma;' +
    'vec3 c=mix(c0,c1,clamp(ton*1.15,0.,1.));' +
    'c*=.34+.86*vol*(.55+.45*l2);' +
    'float z=p.x*1.05+.35*l+.55*kyma-w*.55;' +
    'float sp=pow(.5+.5*sin(z*3.1),9.)*(.25+.95*f)*(.35+.65*vol);' +
    'c+=c2*sp*(.55+.65*ff);' +
    // σκιά προς τις άκρες, ώστε οι τούφες να έχουν πάχος
    'c*=.45+.55*smoothstep(0.,.30,min(ar,de));' +
    'o=vec4(min(c,vec3(1.))*kal,kal);}';

  function gl2(canvas, fs) {
    var g = canvas.getContext('webgl2', { alpha: true, premultipliedAlpha: true, antialias: false, powerPreference: 'high-performance' });
    if (!g) return null;
    function sh(ty, src) { var s = g.createShader(ty); g.shaderSource(s, src); g.compileShader(s); if (!g.getShaderParameter(s, g.COMPILE_STATUS)) { console.warn(g.getShaderInfoLog(s)); return null; } return s; }
    var a = sh(g.VERTEX_SHADER, VS), b = sh(g.FRAGMENT_SHADER, fs); if (!a || !b) return null;
    var p = g.createProgram(); g.attachShader(p, a); g.attachShader(p, b); g.linkProgram(p); if (!g.getProgramParameter(p, g.LINK_STATUS)) return null;
    g.useProgram(p); g.bindBuffer(g.ARRAY_BUFFER, g.createBuffer()); g.bufferData(g.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), g.STATIC_DRAW);
    var l = g.getAttribLocation(p, 'a'); g.enableVertexAttribArray(l); g.vertexAttribPointer(l, 2, g.FLOAT, false, 0, 0);
    return { g: g, u: function (n) { return g.getUniformLocation(p, n); } };
  }
  function yfi(g, n, img) {
    g.activeTexture(g.TEXTURE0 + n); g.bindTexture(g.TEXTURE_2D, g.createTexture());
    g.pixelStorei(g.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
    g.texImage2D(g.TEXTURE_2D, 0, g.RGBA, g.RGBA, g.UNSIGNED_BYTE, img); g.generateMipmap(g.TEXTURE_2D);
    g.texParameteri(g.TEXTURE_2D, g.TEXTURE_MIN_FILTER, g.LINEAR_MIPMAP_LINEAR);
    g.texParameteri(g.TEXTURE_2D, g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE); g.texParameteri(g.TEXTURE_2D, g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE);
  }

  function morfi(canvas, prin, meta, zoni) {
    var c; try { c = gl2(canvas, MORFI); if (!c) return null; yfi(c.g, 0, prin); yfi(c.g, 1, meta); } catch (e) { return null; }
    var g = c.g, uk = c.u('k'), last = 0, xameno = false;
    g.uniform1i(c.u('A'), 0); g.uniform1i(c.u('B'), 1); g.uniform4fv(c.u('zn'), zoni || [0, 1, 1, 1]);
    function sx() { if (xameno) return; g.viewport(0, 0, canvas.width, canvas.height); g.uniform1f(uk, last); g.clearColor(0, 0, 0, 0); g.clear(g.COLOR_BUFFER_BIT); g.drawArrays(g.TRIANGLES, 0, 3); }
    function meg() { var r = Math.min(W.devicePixelRatio || 1, 2), w = Math.round(canvas.clientWidth * r), h = Math.round(canvas.clientHeight * r); if (w && (w !== canvas.width || h !== canvas.height)) { canvas.width = w; canvas.height = h; sx(); } }
    canvas.addEventListener('webglcontextlost', function () { xameno = true; canvas.parentNode.classList.remove('gl'); });
    new ResizeObserver(meg).observe(canvas); meg();
    return function (k) { last = k; sx(); };
  }

  function kourtina(canvas) {
    var c; try { c = gl2(canvas, KOURTINA); } catch (e) { c = null; } if (!c) return null;
    var g = c.g, ut = c.u('t'), ua = c.u('asp'), u0 = c.u('c0'), u1 = c.u('c1'), u2 = c.u('c2'), orati = false, kl = 1, arga = 0, pro = 0, xameno = false;
    canvas.addEventListener('webglcontextlost', function () { xameno = true; canvas.style.display = 'none'; });
    function f(t, x) {
      var on = !xameno && t > 0 && t < 1;
      if (on !== orati) { orati = on; canvas.style.display = on ? 'block' : 'none'; pro = 0; }
      if (!on) return;
      // αδύναμη κάρτα γραφικών: χαμηλότερη ανάλυση αντί για κολλήματα
      var now = performance.now(); if (pro && now - pro > 26 && now - pro < 120) { if (++arga > 5 && kl > .5) { kl *= .72; arga = 0; } } pro = now;
      var r = Math.min(W.devicePixelRatio || 1, 1.5) * kl, w = Math.round(canvas.clientWidth * r), h = Math.round(canvas.clientHeight * r);
      if (w !== canvas.width || h !== canvas.height) { canvas.width = w; canvas.height = h; }
      g.viewport(0, 0, w, h); g.uniform1f(ut, t); g.uniform1f(ua, w / h);
      g.uniform3fv(u0, x[0]); g.uniform3fv(u1, x[1]); g.uniform3fv(u2, x[2]); g.drawArrays(g.TRIANGLES, 0, 3);
    }
    f.zei = function () { return !xameno; };
    return f;
  }
  W.SkiniGL = { morfi: morfi, kourtina: kourtina };
})(window);
