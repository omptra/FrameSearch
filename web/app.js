const $ = selector => document.querySelector(selector)
let turns = [], photo = null, request = 0
const field = $('#query'), mode = $('#mode')
const api = ['127.0.0.1', 'localhost'].includes(location.hostname) && location.port === '5500'
  ? 'http://127.0.0.1:8621' : ''
$('a[download]').href = api + '/studio.csv'
const dialog = $('dialog')
const price = value => '₹' + value.toLocaleString('en-IN')
const label = value => String(value).replaceAll('_', ' ').replace(/^./, ch => ch.toUpperCase())
const favorites = new Set(JSON.parse(localStorage.getItem('frameSearch.saved') || '[]'))
let savedOnly = false
function updateSaved() {
  $('#saved').textContent = '♡ Saved (' + favorites.size + ')'
  $('#saved').setAttribute('aria-pressed', String(savedOnly))
}
function toggle(item, button) {
  if (favorites.has(item.id)) favorites.delete(item.id)
  else favorites.add(item.id)
  localStorage.setItem('frameSearch.saved', JSON.stringify([...favorites]))
  updateSaved()
  mark(item, button)
  if (savedOnly) run(turns)
}
function mark(item, button) {
  const active = favorites.has(item.id)
  button.textContent = active ? '♥' : '♡'
  button.setAttribute('aria-pressed', String(active))
  button.setAttribute('aria-label', (active ? 'Unsave ' : 'Save ') + item.name)
  $('#favorite').textContent = active ? 'Remove from saved' : 'Save frame'
}
function showDetails(item, image, heart) {
  $('#preview').src = image.src
  $('#preview').alt = item.description
  $('#name').textContent = item.name + ' · ' + price(item.price_inr)
  $('#description').textContent = item.description
  const specs = {Shape:item.shape, Material:item.material, Rim:item.rim_type, Color:item.primary_color,
    Transparency:item.transparency, Size:item.size, Weight:item.weight_grams+' g', Width:item.frame_width_mm+' mm',
    Lens:item.lens_width_mm && item.lens_width_mm+' mm', Bridge:item.bridge_mm && item.bridge_mm+' mm',
    Temples:item.temple_mm && item.temple_mm+' mm', SKU:item.id}
  $('dl').replaceChildren()
  for (const [name,value] of Object.entries(specs)) {
    if (!value) continue
    const term = document.createElement('dt'), detail = document.createElement('dd')
    term.textContent = name
    detail.textContent = label(value)
    $('dl').append(term, detail)
  }
  mark(item,heart)
  $('#favorite').onclick = () => toggle(item,heart)
  dialog.showModal()
  dialog.scrollTop = 0
  window.dispatchEvent(new CustomEvent('frame-selected', {detail:item}))
}
$('#close').onclick = () => dialog.close()
function clearFilters() {
  for (const id of ['shape','material','budget']) $('#'+id).value = ''
  $('#order').value = 'relevance'
}
for (const [id, options] of Object.entries({
  shape:'round oval rectangle square rounded_square aviator hexagonal cat_eye octagonal butterfly browline geometric',
  material:'titanium metal acetate tr90 plastic steel'
})) {
  for (const value of options.split(' ')) $('#'+id).add(new Option(label(value),value))
}
for (const input of document.querySelectorAll('.filters select,.filters input')) {
  input.onchange = () => { if (input.reportValidity()) run(turns) }
}
$('#clear').onclick = () => { clearFilters(); run(turns) }
$('#saved').onclick = () => {
  savedOnly = !savedOnly
  $('#eyebrow').textContent = savedOnly ? 'Your saved frames' : 'The collection'
  showResults()
  updateSaved()
  clearFilters()
  setPhoto(null)
  run([])
}
updateSaved()

function setPhoto(url) {
  photo = url
  $('#photo').hidden = !url
  $('#photo img').src = url || ''
  $('#file').value = ''
  if (photo && !['auto','visual','multi'].includes(mode.value)) mode.value = 'auto'
}
function render(item) {
  const card = $('template').content.firstElementChild.cloneNode(true)
  const image = card.querySelector('img')
  image.src = api + '/frames/' + item.id + '.png'
  image.alt = item.description
  card.querySelector('small').textContent = item.id
  card.querySelector('h3').textContent = item.name
  card.querySelector('strong').textContent = '₹' + item.price_inr.toLocaleString('en-IN')
  card.querySelector('p').textContent = [item.shape.replaceAll('_',' '), item.material, item.weight_grams + ' g'].join(' · ')
  if (item.size) {
    card.querySelector('h3').textContent += ' · ' + item.size
    card.querySelector('p').textContent += ' · ' + item.frame_width_mm + ' mm'
    const detail = document.createElement('p')
    detail.textContent = [item.finish, item.thickness, item.rim_type.replaceAll('_',' '),
                          item.secondary_color && item.secondary_color + ' temples'].filter(Boolean).join(' · ')
    card.querySelector('.similar').before(detail)
  }
  const heart = card.querySelector('.heart')
  heart.onclick = () => toggle(item, heart)
  mark(item,heart)
  const open = card.querySelector('.open')
  open.setAttribute('aria-label', 'View ' + item.name + ' details')
  open.onclick = () => showDetails(item,image,heart)
  card.querySelector('.similar').onclick = async () => {
    const blob = await (await fetch(image.src)).blob()
    loadPhoto(blob, true)
  }
  return card
}
function loadPhoto(file, search = false) {
  if (!file) return
  if (file.size > 5000000) { $('#status').textContent = 'Choose a photo under 5 MB'; return }
  const reader = new FileReader()
  reader.onload = () => {
    setPhoto(reader.result)
    if (search) { mode.value='visual'; field.value=''; run([]) }
  }
  reader.readAsDataURL(file)
}
async function run(next, offset=0) {
  const id = ++request
  const submitted = field.value
  $('#more').disabled = true
  $('#status').textContent = 'Searching…'
  try {
    const res = await fetch(api + '/api/search', {method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({shape:$('#shape').value, material:$('#material').value, order:$('#order').value,
        max_price:$('#budget').value === '' ? null : Number($('#budget').value), saved:savedOnly ? [...favorites] : null,
        studio:$('#catalogue').value === 'studio', offset, limit:48, turns:next, mode:mode.value, photo:photo?.split(',')[1]})})
    const data = await res.json()
    if (id !== request) return
    if (!res.ok) throw Error(data.detail)
    turns = next
    if (!offset) $('#grid').replaceChildren()
    $('#grid').append(...data.items.map(render))
    $('#more').hidden = offset + data.items.length >= data.total
    $('#status').textContent = data.total ? data.total.toLocaleString('en-IN') + (data.total===1?' frame':' frames') : (savedOnly ? 'No saved frames in this selection.' : 'No matches. Try a broader search.')
    $('#context').hidden = !turns.length && !photo
    $('#history').textContent = [photo?'Photo':'', ...turns].filter(Boolean).join('  →  ')
    $('details').hidden = !turns.length && !photo
    $('ol').replaceChildren(...data.steps.map(text=>Object.assign(document.createElement('li'),{textContent:text})))
    if (!offset && submitted.trim() && next.at(-1) === submitted.trim() && field.value === submitted) field.value = ''
    field.placeholder = turns.length ? 'Try “only black” or start another search' : 'Round frames under ₹2,000'
  } catch (error) {
    if (id === request) {
      $('#status').textContent = error instanceof TypeError ? 'Start the FrameSearch API on port 8621, then refresh.' : error.message
      $('#grid').replaceChildren()
      $('#more').hidden = true
    }
  } finally {
    if (id === request) $('#more').disabled = false
  }
}
$('#catalogue').onchange = () => { clearFilters(); setPhoto(null); mode.value='auto'; run([]) }
$('#more').onclick = () => run(turns, $('#grid').childElementCount)
$('form').onsubmit = event => {
  event.preventDefault()
  const text = field.value.trim()
  const refine = /^(only |(actually )?(set|raise|lower) )/i.test(text)
  showResults()
  run(text ? (refine ? [...turns,text] : [text]) : turns)
}
$('#file').onchange = event => loadPhoto(event.target.files[0])
$('#remove').onclick = () => { setPhoto(null); run(turns) }
$('#reset').onclick = () => { setPhoto(null); mode.value='auto'; run([]) }
mode.onchange = () => { if (!field.value && (turns.length || photo)) run(turns) }
for (const button of document.querySelectorAll('.examples button')) button.onclick = () => {showResults();run([button.textContent])}
run([])


function showResults() {
  $('#collection').scrollIntoView({block:'start'})
}
function focusSearch() {
  field.focus({preventScroll:true})
  field.scrollIntoView({block:'center'})
}
$('#focus').onclick = focusSearch
document.addEventListener('keydown', event => {
  if (dialog.open || ['INPUT','SELECT','TEXTAREA'].includes(event.target.tagName)) return
  if (event.key==='/' || ((event.ctrlKey||event.metaKey) && event.key==='k')) {
    event.preventDefault()
    focusSearch()
  }
})
const ribbon = $('.ticker div')
for(let i=0; i<8; i++) {
  for(const word of ['Find your frame', 'Search by photo', 'Explore the collection']) {
    const span = document.createElement('span')
    span.textContent = word
    ribbon.append(span)
  }
}

for (const [left,top] of [[9,16],[34,12],[84,15],[93,43],[20,50],[78,63],[14,75],[90,72]]) {
  const star = document.createElement('span')
  star.className='spark'
  star.textContent='✦'
  star.setAttribute('aria-hidden','true')
  Object.assign(star.style,{left:left+'%',top:top+'%',animationDelay:-(top%7)+'s'})
  $('.intro').append(star)
}
