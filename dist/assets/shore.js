(() => {
  const page = document.querySelector(".page");
  const heading = document.querySelector("main h1");
  const image = document.getElementById("beach");
  const shore = document.getElementById("shore");
  const sky = document.getElementById("sky");
  const motion = document.getElementById("motion");
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const phone = matchMedia("(max-width:46rem)");
  const {sin, cos, min, max, PI} = Math;
  const tau = 2 * PI;
  const beach = document.createElement("canvas");
  const moving = shore.getContext("2d");
  const stars = sky.getContext("2d");
  let paused = reduced.matches;
  let elapsed = 0, last, request, sizing;
  let width, height, scale, skyScale, waves;
  const clamp = t => min(1,max(0,t));

  function sequence(seed) {
    return () => (seed = seed*16807%2147483647)/2147483647;
  }

  // Sample a smooth curve through an ordered list of [x,y] points.
  function profile(points) {
    let i = 0;
    return x => {
      while (i+2 < points.length && x > points[i+1][0]) i++;
      while (i > 0 && x < points[i][0]) i--;
      const [x0,y0] = points[i], [x1,y1] = points[i+1];
      const [xa,ya] = points[max(0,i-1)], [xb,yb] = points[min(i+2,points.length-1)];
      const t = clamp((x-x0)/(x1-x0)), a = 1-t;
      return y0*a*a*(1+2*t) + y1*t*t*(1+2*a)
        + t*a*(x1-x0)*(a*(y1-ya)/(x1-xa)-t*(yb-y0)/(xb-x0));
    };
  }

  function waterline(mobile, target) {
    if (mobile) {
      // The phone composition is measured in thousandths of the screen width.
      const line = profile(tide.mobile);
      // Keep a small gap below the wordmark even on narrow phones.
      const brand = document.querySelector(".brand").getBoundingClientRect();
      const inset = max(0,brand.bottom-page.getBoundingClientRect().top+5-.134*width);
      return x => {
        const t = clamp((x/width-.19)/.21);
        return line(1000*x/width)*width/1000 + inset*(1-t*t*(3-2*t));
      };
    }
    // The original island sampled every six pixels along its diagonal.
    const start = width*.51, dx = width-start, length = Math.hypot(500,640);
    const points = tide.coast.map((offset,i) => {
      const along = 56+6*i;
      return [start+(dx*along-target*offset)/length,(target*along+dx*offset)/length];
    });
    // Keep the trace monotone where a steep inlet turns back on itself.
    for (let i=1; i<points.length; i++) points[i][0] = max(points[i][0],points[i-1][0]+.25);
    return profile([[-width*.2,-target*1.48],[start-dx*.22,-target*.26],[start,-5],...points]);
  }

  function dot(ctx,x,y,r) {
    ctx.beginPath();
    ctx.arc(x,y,r,0,tau);
    ctx.fill();
  }

  // Round the actual bitmap dimensions once, then map CSS coordinates to that grid.
  function size(canvas,h,density) {
    canvas.width = Math.round(width*density);
    canvas.height = Math.ceil(h*density);
    canvas.style.height = h+"px";
    return canvas.width/width;
  }

  function drawBeach(line,mobile,target) {
    const unit = mobile ? width/1000 : width/1550;
    const edge = x => line(x) + unit*(1.3*sin(.26*x/unit)+.65*sin(.53*x/unit+.67));
    size(beach,Math.ceil(target+width*.09),scale);
    const c = beach.getContext("2d");
    c.scale(scale,scale);
    c.lineCap = c.lineJoin = "round";
    const start = mobile ? -2 : width*.41;
    const header = document.querySelector(".brand").getBoundingClientRect();
    const navBottom = header.bottom - page.getBoundingClientRect().top;
    // The cached sand covers crests as they pass underneath the foam.
    c.fillStyle = getComputedStyle(page).getPropertyValue("--sea").trim();
    c.beginPath();
    c.moveTo(start,0);
    for (let x=start; x<=width+1; x+=.48) c.lineTo(x,edge(x));
    c.lineTo(width+1,0);
    c.fill();
    const random = sequence(sandSeed);
    sand.length = 0;
    const runup = min(14,unit*21);
    function grain(x,y,r,alpha,color) {
      // Keep the same scatter if a resize clips a grain.
      const phase = tau*random(), speed = 1+Math.floor(3*random());
      const mobility = .42+.78*random(), delay = .23*random();
      if (x<0 || x>width || y<0) return;
      const inland = line(x)-y;
      if (inland<=0) return;
      const quiet = clamp((y-navBottom+3)/23);
      const reach = Math.exp(-inland/(unit*76));
      const i = Math.round(x/width*(waves.arrival.length-1));
      sand.push({x,y,r,color,phase,speed,light:alpha*(.18+.82*quiet),
        travel:runup*mobility*(.16+.84*reach)*quiet,
        delay:waves.arrival[i]+.08+.18*(1-reach)+delay});
    }
    for (const [x,y,light,r] of tide.grains) {
      const along = ((x-700)*.61565+y*.78802)/812 + (random()-.5)*.094;
      const inland = Math.abs(((x-700)*.78802-y*.61565)/812 + (random()-.5)*.068);
      const sx = mobile ? width*(.10+.85*along) : width*(.51+.49*along)+target*inland;
      const sy = line(sx)-max(.002,inland)*(mobile ? width : width*.58);
      grain(sx,sy,max(.34,r*unit*(.68+random()*.91)),min(.96,.12+light/251),"#ffeac5");
    }
    // Pack the fine sand into irregular pockets just above the foam.
    const pockets = Array.from({length:12},()=>start+random()*(width-start));
    for (let i=0; i<2440; i++) {
      const x = i%3 ? start+random()*(width-start)
        : pockets[Math.floor(random()*pockets.length)]+(random()+random()-1)*unit*82;
      const spread = 6+19*random()+168*random()**3;
      const y = edge(x)-unit*(3+spread*random()**1.55);
      const r = max(.32,unit*(.53+1.3*random()));
      const color = random()<.15 ? "#9dd0d1" : "#fff0cf";
      grain(x,y,r,.22+random()*.74,color);
    }
    c.globalAlpha = 1;
    for (const [offset,color] of [[-6,"#779693"],[-3,"#9aac9f"],[0,"#d5d6b8"]]) {
      // The desktop navigation straddles the foam. Subdue the foam only.
      if (mobile) c.strokeStyle = color;
      else {
        const foam = c.createLinearGradient(0,navBottom-6,0,navBottom+42);
        foam.addColorStop(0,color+"30");
        foam.addColorStop(1,color);
        c.strokeStyle = foam;
      }
      c.lineWidth = max(.94/scale,1.24*unit);
      c.beginPath();
      for (let x=start; x<=width+1; x+=.48)
        c.lineTo(x,edge(x)+unit*offset);
      c.stroke();
    }
  }

  // The contours are waypoints for incoming waves. Each crest passes
  // through every contour, slowing as the gaps narrow toward the beach.
  function contours(line,mobile,target,bottom) {
    const depths = mobile
      ? [.010,.024,.039,.064,.101,.157,.184,.285,.386,.422,.596,.742,.793,.989]
      : [.010,.024,.039,.060,.087,.132,.159,.24,.318,.358,.494,.625,.674,.829,.99];
    const n = Math.ceil(width/1.15);
    const unit = mobile ? width : width*.56;
    const slope = mobile ? .47 : target/(.49*width);
    const intercept = mobile ? .043*width : -.51*width*slope;
    const landing = new Float32Array(n+1);
    for (let i=0;i<=n;i++) {
      const x = i*width/n;
      // Different parts of a crest reach the sand at slightly different times.
      landing[i] = line(x)-unit*(.007+.0035*sin(11*x/unit));
    }
    const paths = [landing];
    for (const [j,depth] of depths.entries()) {
      const advance = min(depth*(bottom-target)*.36,unit*.22);
      const relief = Math.exp(-8.3*depth);
      const offset = mobile ? .061*sin(PI*depth) : 0;
      const path = new Float32Array(n+1);
      for (let i=0;i<=n;i++) {
        const f = i/n, x = f*width, u = x/unit;
        const base = intercept+x*slope;
        const far = bottom-width*(mobile ? .25 : .26)*(1-f);
        const sx = min(width,x+advance);
        const cove = line(sx)-(intercept+sx*slope);
        // Vary the width of each bend along the coast. The short folds
        // follow the larger swells instead of repeating at fixed intervals.
        const v = u-offset;
        const a = v+.37*depth+.046*sin(7.1*v-4*depth+.6);
        const b = v-.24*depth+.029*cos(11*a+1.7);
        const swell = .043*sin(13.6*a+sin(5*b)+.35)
                    + .022*sin(23*b+1.32*sin(6*a)+2.4)
                    + .009*sin(37*a+.7*cos(18*b)+1.3)
                    + .003*sin(61*b+.6*sin(27*a));
        const y = base+(far-base)*depth + relief*cove + (1-relief)*unit*swell;
        const previous = j===0 ? line(x) : paths[j][i];
        const gap = max(2.2,unit*(.004+.013*depth)*(1+.38*sin(14*u+2*j)));
        // A rounded lower bound avoids both crossings and angular joins.
        const delta = y-previous-gap;
        path[i] = previous+gap+.5*(delta+Math.hypot(delta,gap*.62));
      }
      paths.push(path);
    }
    // Harmonic means give continuous speeds through each waypoint without
    // overshooting it. Every sample must move shoreward throughout the loop.
    const speeds = paths.map((path,j) => path.map((y,i) => {
      if (!j) return paths[1][i]-y;
      const a = y-paths[j-1][i];
      if (j===depths.length) return a;
      const b = paths[j+1][i]-y;
      return 2*a*b/(a+b);
    }));
    // Compute when the innermost crest hits each part of the coast, once
    // per layout. Grains farther inland respond later and travel less.
    const arrival = landing.map((_,i) => {
      const edge = line(i*width/n);
      let lo = 0, hi = 1;
      for (let k=0;k<8;k++) {
        const mid = (lo+hi)/2;
        if (waveHeight(paths,speeds,0,i,mid)>edge) lo=mid;
        else hi=mid;
      }
      return hi;
    });
    return {paths,speeds,arrival,unit,center:new Float32Array(n+1),lower:new Float32Array(n+1)};
  }

  function waveHeight(paths,speeds,j,i,g) {
    const f = 1-g;
    return g*g*(1+2*f)*paths[j][i]+f*f*(1+2*g)*paths[j+1][i]
      + f*g*(g*speeds[j][i]-f*speeds[j+1][i]);
  }

  function drawWaves(c,t) {
    const {paths,speeds,unit,center,lower} = waves;
    const n = center.length-1, dx = width/n;
    const count = paths.length-1;
    const thickness = max(.95/scale,phone.matches ? .67 : .78);
    c.fillStyle = "#51cfc0";
    // A new crest comes in from the lower left every four seconds.
    // Only the sequence wraps. No visible crest reverses or resets.
    const progress = (3*t/tau)%1;
    for (let j=0;j<count;j++) {
      const end = j===count-1 ? Math.floor(n*min(1,progress*1.45)) : n;
      if (end<1) continue;
      for (let i=0;i<=end;i++) {
        center[i] = waveHeight(paths,speeds,j,i,progress);
      }
      const depth = j+1-progress;
      c.beginPath();
      c.globalAlpha = (phone.matches ? .238 : .18)+.136*Math.exp(-depth/4);
      for (let i=0;i<=end;i++) {
        const u = i*dx/unit;
        const slope = (center[min(end,i+1)]-center[max(0,i-1)])/(2*dx);
        const weight = 1+.21*sin(12*u+1.8*depth)+.08*cos(17*u-depth);
        const crest = (.5+.5*cos(10.6*u+.72*sin(5.3*u)+.27*depth-2*t))**3;
        const half = .5*thickness*(weight+.73*crest)*Math.sqrt(1+min(3,slope*slope));
        c.lineTo(i*dx,center[i]-half);
        lower[i] = center[i]+half;
      }
      for (let i=end;i>=0;i--) c.lineTo(i*dx,lower[i]);
      c.closePath();
      c.fill();
    }
    c.globalAlpha = 1;
  }

  // A new scatter on each visit. Reuse it on rotation, resize and pause.
  const sandSeed = 1+Math.floor(Math.random()*2147483646);
  const points = tide.stars.map(([x,y,r,a,phase,dir]) => ({
    x:(x/1440+1+.32*(Math.random()-.5))%1,
    y:(y/1840+1+.24*(Math.random()-.5))%1,
    r, a, phase, dir, lag:12*Math.random(), amount:.6+.6*Math.random(),
    rate:Math.random()<.45 ? 2 : 3,
    color:Math.random()<.18 ? "#ffdda3" : "#fff3dc"
  }));
  const sand = [];

  function drawSand(c,t) {
    for (const {x,y,r,color,light,phase,speed,travel,delay} of sand) {
      // A short rush up the beach followed by a slower retreat.
      const cycle = (3*t/tau+2-delay)%1;
      const u = cycle<.29 ? cycle/.29 : (1-cycle)/.71;
      const wash = u*u*(3-2*u);
      const angle = phase+speed*t;
      const glint = (.5+.5*cos(angle))**6;
      const push = travel*wash;
      c.fillStyle = color;
      c.globalAlpha = min(1,light*(.69+.24*wash+.61*glint));
      dot(c,x+push*(.48+.23*sin(angle)),y-push,r*(.94+.28*glint));
    }
    c.globalAlpha = 1;
  }

  function layout() {
    const bounds = heading.getBoundingClientRect();
    const font = parseFloat(getComputedStyle(heading).fontSize);
    const pageTop = page.getBoundingClientRect().top;
    width = document.body.clientWidth;
    height = document.body.offsetHeight;
    const mobile = phone.matches;
    const target = mobile ? width*.515 : bounds.bottom-pageTop-font*.21+min(54,max(21,font*.48));
    // Match the original wave field independently of the content below the heading.
    const rem = parseFloat(getComputedStyle(document.documentElement).fontSize);
    const depth = mobile
      ? (page.clientWidth < 285 ? 19.78*rem : min(17.51*rem, 5.8*rem + .386*width))
      : min(24.34*rem, max(15.25*rem, .2261*width));
    const bottom = bounds.bottom-pageTop+depth+(mobile ? .10 : .052)*width;
    const line = waterline(mobile,target);
    waves = contours(line,mobile,target,bottom);
    const outer = waves.paths[waves.paths.length-1];
    const artHeight = Math.ceil(outer.reduce((a,v)=>max(a,v),bottom)+3);
    const density = window.devicePixelRatio || 1;
    scale = size(shore,artHeight,min(density,4,4800/width,Math.sqrt(9500000/(width*artHeight))));
    skyScale = size(sky,height,min(density,2,3200/width,6800/height));
    drawBeach(line,mobile,target);
    const pauseY = mobile
      ? bounds.bottom + 1.125*rem - pageTop
      : target+44;
    page.style.setProperty("--pause-y", pauseY+"px");
    paint();
    image.hidden = true;
  }

  function paint() {
    const t = elapsed*tau/12;
    const c = moving;
    c.setTransform(1,0,0,1,0,0);
    c.clearRect(0,0,shore.width,shore.height);
    c.scale(scale,scale);
    drawWaves(c,t);
    c.setTransform(1,0,0,1,0,0);
    c.drawImage(beach,0,0);
    c.scale(scale,scale);
    drawSand(c,t);
    stars.setTransform(skyScale,0,0,skyScale,0,0);
    stars.clearRect(0,0,width,height);
    for (const {x,y,r,a,phase,dir,lag,amount,rate,color} of points) {
      stars.fillStyle = color;
      const slow = sin(phase+rate*t);
      const time = (elapsed+12.85+lag+.052*slow)%12;
      const beat = time%3;
      const first = (beat-1.4)/.151, second = (beat-1.746)/.177;
      const light = (Math.exp(-first*first)+.52*Math.exp(-second*second))*(time>9?1.64:1)*amount;
      stars.globalAlpha = min(.98,a*(1.09+.16*slow+.76*light));
      dot(stars,x*width+.29*cos(phase+rate*t),y*height+dir*(.62*light+.26*slow),
        max(.45,r*min(1.24,max(.75,width/1400)))*(1+.115*light));
    }
  }
  function tick(ms) {
    if (paused || document.hidden) return;
    request = requestAnimationFrame(tick);
    if (ms-last < 1000/30-1) return;
    // Keep pace when a busy browser skips frames. sync resets the clock
    // after a pause or a hidden tab, so inactive time never accumulates.
    elapsed = (elapsed + (ms-last)/1000)%12;
    last = ms;
    paint();
  }
  function sync() {
    cancelAnimationFrame(request);
    last = performance.now();
    motion.dataset.paused = String(paused);
    motion.title = paused ? "Play animation" : "Pause animation";
    motion.setAttribute("aria-label",motion.title);
    if (!paused && !document.hidden) request = requestAnimationFrame(tick);
  }
  function resize() {
    cancelAnimationFrame(sizing);
    sizing = requestAnimationFrame(layout);
  }
  document.fonts.ready.then(() => {
    layout();
    motion.hidden = false;
    motion.addEventListener("click",() => {paused = !paused; sync()});
    document.addEventListener("visibilitychange",sync);
    const followPreference = () => {paused = reduced.matches; sync()};
    if (reduced.addEventListener) reduced.addEventListener("change",followPreference);
    else reduced.addListener(followPreference);
    if (window.ResizeObserver) {
      const observer = new ResizeObserver(resize);
      observer.observe(document.body);
      observer.observe(heading);
      observer.observe(document.querySelector("header"));
    }
    window.addEventListener("resize",resize);
    if (phone.addEventListener) phone.addEventListener("change",resize);
    else phone.addListener(resize);
    sync();
  }).catch(() => {motion.hidden=true; image.hidden=false});
})();
