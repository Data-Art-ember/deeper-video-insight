const get = selector => document.querySelector(selector)
const slider = get('input'), video = get('video'), modal = get('dialog')
const canvas = get('canvas'), ctx = canvas.getContext('2d')
function draw() {
  const seconds = Number(slider.value)
  get('#stamp').textContent = (seconds >= 60 ? '01:' : '00:') + (seconds % 60).toFixed(1).padStart(4,'0')
  canvas.width = canvas.clientWidth * 2
  canvas.height = 100
  const x = seconds / 80.8 * canvas.width
  for (let n=0; n<canvas.width; n+=8) {
    const h = 5 + 35*Math.abs(Math.cos(n*.026)*Math.sin(n*.87))
    ctx.fillStyle = n<x ? '#ffdaa2' : '#c6d5ea'
    ctx.fillRect(n,50-h,3,h*2)
  }
  ctx.fillStyle = '#ffdaa2'
  ctx.fillRect(x,0,5,100)
}
slider.oninput = window.onresize = draw
draw()
get('#watch').onclick = () => {
  modal.showModal()
  video.currentTime = Number(slider.value)
  video.play().catch(()=>{})
}
get('#close').onclick = () => modal.close()
modal.onclose = () => {
  video.pause()
  slider.value = video.ended ? 0 : video.currentTime
  draw()
}
get('#copy').onclick = async event => {
  const button = event.currentTarget
  try {
    await navigator.clipboard.writeText(get('code').textContent)
    button.textContent = 'Copied'
  } catch {
    window.getSelection().selectAllChildren(get('code'))
    button.textContent = 'Selected — use Copy'
  }
}
