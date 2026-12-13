import * as T from './vendor/three.module.min.js'
import {palette} from './palette.js'

const $ = selector => document.querySelector(selector)
const stage = $('#stage'), modal = $('#model'), view = $('#view3d')
const motion = matchMedia('(prefers-reduced-motion: reduce)')
const canvas = document.createElement('canvas')
const context = canvas.getContext('webgl2', {alpha:true, antialias:true})
if (context) start()
else {
  $('.swatches').hidden = true
  $('.hint').hidden = true
}

function start() {
  const renderer = new T.WebGLRenderer({canvas,context,antialias:true,alpha:true})
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.65))
  const scene = new T.Scene(), camera = new T.PerspectiveCamera(30,1,.1,80)
  camera.position.z = 13
  const environment = studioLighting(renderer)
  scene.environment = environment.texture
  scene.add(new T.HemisphereLight(0xe4edff,0x7596e0,1.4))
  for (const [x,y,z,hue,power] of [[-4,7,5,0xfff7e9,2.1],[3,1,-4,0xbedfff,3.6],[7,4,2,0xffffff,1]]) {
    const lamp = new T.DirectionalLight(hue,power)
    lamp.position.set(x,y,z)
    scene.add(lamp)
  }

  let host = stage, frame, selected, color = '#101829'
  let yaw, pitch, roll, drag, running = false, visible = true, last = 0
  const pointer = {x:0,y:0}
  canvas.tabIndex = 0
  canvas.setAttribute('role','img')
  canvas.setAttribute('aria-label','3D eyewear. Drag or use the arrow keys to rotate. Double click to reset.')
  function reset() {
    yaw = host === stage ? -.29 : -.16
    pitch = host === stage ? .26 : .18
    roll = host === stage ? .13 : .04
    pointer.x = pointer.y = 0
    frame.rotation.set(pitch,yaw,roll,'YXZ')
    draw()
  }
  function resize() {
    const w = host.clientWidth, h = host.clientHeight
    if (!w || !h) return
    renderer.setSize(w,h,false)
    camera.aspect = w/h
    const height = Math.max(host===stage ? 4.5 : 5, (host===stage ? 7.6 : 7.9)/camera.aspect)
    camera.fov = T.MathUtils.radToDeg(2*Math.atan(height/23))
    camera.updateProjectionMatrix()
    draw()
  }
  function mount(target,item) {
    host = target
    if (frame) {
      scene.remove(frame)
      const materials = new Set()
      frame.traverse(o=>{if(o.isMesh){o.geometry.dispose(); materials.add(o.material)}})
      materials.forEach(material=>material.dispose())
    }
    frame = eyewear(item,color)
    scene.add(frame)
    host.append(canvas)
    reset()
    resize()
  }
  function draw() {
    if (!running && !canvas.hidden) {
      running = true
      requestAnimationFrame(tick)
    }
  }
  function tick(now) {
    running = false
    const idle = host===stage && visible && !motion.matches && !drag && !document.hidden && !$('dialog').open
    if (idle && now-last < 32) return draw()
    last = now
    const t = now/1000
    const travel = idle ? Math.min(1,scrollY/innerHeight) : 0
    const y = yaw + (idle ? .09*Math.sin(t*.63)+pointer.x*.25+travel*.75 : 0)
    const x = pitch + (idle ? .035*Math.cos(t*.8)+pointer.y*.12 : 0)
    const factor = motion.matches || drag ? 1 : .13
    frame.rotation.x += (x-frame.rotation.x)*factor
    frame.rotation.y += (y-frame.rotation.y)*factor
    frame.rotation.z = roll + travel*.16
    frame.position.y = idle ? Math.sin(t*1.13)*.075 : 0
    renderer.render(scene,camera)
    if (idle || Math.abs(y-frame.rotation.y)+Math.abs(x-frame.rotation.x)>.002) draw()
  }
  canvas.addEventListener('pointerdown',e=>{
    canvas.setPointerCapture(e.pointerId)
    drag = {x:e.clientX,y:e.clientY,yaw:frame.rotation.y,pitch:frame.rotation.x}
  })
  canvas.addEventListener('pointermove',e=>{
    if (!drag) return
    yaw = drag.yaw+(e.clientX-drag.x)*.012
    pitch = T.MathUtils.clamp(drag.pitch+(e.clientY-drag.y)*.009,-1.4,1.4)
    draw()
  })
  canvas.onlostpointercapture = ()=>{drag=null;draw()}
  canvas.ondblclick = reset
  canvas.onkeydown = e=>{
    if (e.key==='Home') return reset()
    if (!e.key.startsWith('Arrow')) return
    e.preventDefault()
    yaw += e.key==='ArrowRight' ? .25 : e.key==='ArrowLeft' ? -.25 : 0
    pitch += e.key==='ArrowDown' ? .18 : e.key==='ArrowUp' ? -.18 : 0
    draw()
  }
  $('.intro').addEventListener('pointermove', e=>{
    if (e.pointerType==='mouse' && !drag) {
      pointer.x = e.clientX/innerWidth-.5
      pointer.y = e.clientY/innerHeight-.5
    }
  })
  const observer = new ResizeObserver(resize)
  observer.observe(stage)
  observer.observe(modal)
  new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;draw()}).observe(stage)
  document.addEventListener('visibilitychange',draw)
  motion.addEventListener('change',draw)
  for (const button of document.querySelectorAll('[data-ink]')) button.onclick = ()=>{
    color = button.dataset.ink
    for (const b of document.querySelectorAll('[data-ink]')) b.setAttribute('aria-pressed',String(b===button))
    frame.userData.material.color.set(color)
    draw()
  }
  function showModel(on) {
    modal.hidden = !on
    $('#preview').hidden = on
    view.textContent = on ? 'Show illustration' : 'View in 3D ↗'
    if(on) mount(modal, selected)
    else if(host!==stage) mount(stage)
  }
  window.addEventListener('frame-selected',e=>{
    selected=e.detail
    if(canvas.hidden) return
    view.hidden=false
    view.title='Illustrative model based on catalogue attributes'
    showModel(false)
  })
  view.onclick=()=>showModel(modal.hidden)
  $('dialog').addEventListener('close',()=>{showModel(false); draw()})
  mount(stage)
  $('#fallback').hidden = true
  canvas.addEventListener('webglcontextlost',()=>{
    $('#fallback').hidden=false
    canvas.hidden=true
    modal.hidden=true
    $('#preview').hidden=false
    view.hidden=true
    $('.swatches').hidden=true
    $('.hint').hidden=true
    visible=false
  })
}

// Softboxes on a dark cyclorama create sharp edge reflections without an HDR download.
function studioLighting(renderer) {
  const studio = new T.Scene()
  studio.background = new T.Color(0x344468)
  for (const [x,y,z,w,h,intensity] of [
    [-4,6,3,9,1,7],[4,3,4,1,7,5],[-5,1,3,1,5,3],[0,-5,1,10,1,1.4],
    [0,4,-5,12,3,7],[0,7,0,4,4,4],[2,0,-6,2,6,3]
  ]) {
    const light = new T.Mesh(new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({color:new T.Color(intensity,intensity,intensity)}))
    light.position.set(x,y,z)
    light.lookAt(0,0,0)
    studio.add(light)
  }
  const baker = new T.PMREMGenerator(renderer)
  const map = baker.fromScene(studio,.015,.1,30)
  baker.dispose()
  studio.children.forEach(o=>{o.geometry.dispose();o.material.dispose()})
  return map
}

// Each closed outline is sampled in the local coordinates of the right lens.
function outline(kind, width, height, side) {
  const points = []
  const polygon = {octagonal:8,hexagonal:6,geometric:5}[kind]
  const n = {round:2,oval:2,rectangle:5,square:5,rounded_square:3.25,cat_eye:2.5,aviator:2.3}[kind] || 2.65
  const power = x=>Math.sign(x)*Math.abs(x)**(2/n)
  for(let i=0;i<96;i++){
    const t=i*Math.PI/48
    let x=power(Math.cos(t)),y=power(Math.sin(t))
    if(polygon){
      const a=Math.PI/polygon
      const r=Math.cos(a)/Math.cos(t%(2*a)-a)
      x=Math.cos(t)*r
      y=Math.sin(t)*r
    } else if(kind!=='round' && kind!=='oval'){
      x*=1+.075*y
      if(kind==='cat_eye'||kind==='butterfly') y+=.31*x*(1+y*.48)
      if(kind==='aviator') y-=.17*x*(1-y)
    }
    points.push(new T.Vector2(side*x*width,y*height))
  }
  return points
}

function eyewear(item, color) {
  const root=new T.Group()
  const kind=item?.shape || 'rounded_square'
  const metal=['steel','titanium','metal'].includes(item?.material)
  const rim=item?.rim_type || 'full_rim'
  const ink = new T.MeshPhysicalMaterial({
    color:item ? palette[item.primary_color] : color,
    roughness:item?.finish==='matte' ? .44 : .21,metalness:metal ? .72 : .12,
    clearcoat:1,clearcoatRoughness:.12,envMapIntensity:1.12
  })
  root.userData.material=ink
  const gold=new T.MeshStandardMaterial({color:0xf6be54,metalness:.84,roughness:.23})
  const arms=item?.secondary_color ? ink.clone() : ink
  if(arms!==ink) arms.color.set(palette[item.secondary_color])
  const glass = new T.MeshPhysicalMaterial({
    color:item ? 0xabc8e7 : 0x28396a,transparent:true,opacity:item ? .32 : .81,
    roughness:.085,metalness:.12,clearcoat:1,envMapIntensity:.72,side:T.DoubleSide,depthWrite:false
  })
  const thick = rim==='rimless' ? .012 : item ? ({slim:.044,regular:.09,bold:.15}[item.thickness] || (metal?.052:.12)) : .152
  const width=kind==='round'?1.09:1.27
  const height=({oval:.79,rectangle:.79,square:1.14,round:1.09}[kind] || .985)*(item?.aspect_percent || 100)/100
  const center=width+.32
  const front=1.55
  const mesh=(shape,material,x=0,y=0,z=0)=>{
    const obj=new T.Mesh(shape,material)
    obj.position.set(x,y,z)
    root.add(obj)
    return obj
  }
  function tube(pts,radius,mat){
    const path = new T.CatmullRomCurve3(pts.map(p=>new T.Vector3(...p)))
    return mesh(new T.TubeGeometry(path,40,radius,12,false),mat)
  }
  for (const side of [-1,1]) {
    const x0=side*center, edge=side*(center+width)
    const inner = outline(kind,width,height,side)
    const outer = outline(kind,width+thick,height+thick,side)
    const ring=new T.Shape(outer)
    ring.holes.push(new T.Path(inner))
    const bevel = Math.min(.042,thick*.3)
    const solid = new T.ExtrudeGeometry(ring,{depth:thick*1.25,bevelThickness:bevel,bevelSize:bevel,bevelSegments:4})
    mesh(solid,rim==='rimless'?gold:ink,x0,0,front-thick*.625)
    if (rim==='half_rim' || kind==='browline') {
      tube(outer.slice(0,49).map(p=>[x0+p.x,p.y,front]),.075,ink)
    }
    const lens = new T.ShapeGeometry(new T.Shape(outline(kind,width+.012,height+.012,side)))
    if (!item) {
      // Gradient tint follows the lens when the user spins the frame.
      const points = lens.attributes.position
      const shades = []
      for(let i=0;i<points.count;i++) {
        const v = T.MathUtils.clamp(.5 + points.getY(i)/(height*2), 0, 1)
        shades.push(...new T.Color(0x9ecbff).lerp(new T.Color(0x101432),v).toArray())
      }
      lens.setAttribute('color',new T.Float32BufferAttribute(shades,3))
      glass.color.set(0xffffff)
      glass.vertexColors=true
    }
    mesh(lens,glass,x0,0,front)
    const hingeY=height*(kind==='cat_eye'?.68:.51)
    const end = side*(center+width+thick+.11)
    const joint=new T.BoxGeometry(.38,.205,.23)
    mesh(joint,ink,edge,hingeY,front)
    for (const offset of [-.063,.063]) {
      mesh(new T.SphereGeometry(.04,16,10),gold,edge+offset,hingeY,front+.125).scale.set(1,.84,.48)
    }
    mesh(new T.CylinderGeometry(.09,.09,.22,20),gold,end-side*.08,hingeY,front-.16)
    const armPoints=[[edge,hingeY,front-.14],[end,hingeY,front-.45],[end,hingeY-.025,-.3],
      [end-side*.06,hingeY-.06,-2.05],[end-side*.22,hingeY-.42,-2.88],[end-side*.3,hingeY-.52,-3.2]]
    const arm=tube(armPoints,metal?.048:.085,arms)
    arm.scale.y=1.42
    arm.position.y=-.42*hingeY
    tube(armPoints.slice(1,3).map(([x,y,z])=>[x+side*.08,y,z]),.013,gold)
    if(metal || rim==='rimless'){
      tube([[side*.4,.08,front],[side*.27,-.02,front-.18],[side*.31,-.19,front-.25]],.022,gold)
      mesh(new T.SphereGeometry(1,16,12),glass,side*.31,-.19,front-.25).scale.set(.084,.21,.11)
    }
  }
  tube([[-.47,.22,front],[-.29,.32,front],[0,.38,front+.06],[.29,.32,front],[.47,.22,front]],metal?.045:.106,ink)
  if(kind==='aviator')tube([[-.65,.78,front],[0,.81,front],[.65,.78,front]],.034,ink)
  return root
}
