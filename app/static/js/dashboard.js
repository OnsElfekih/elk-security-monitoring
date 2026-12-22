const fmt = new Intl.NumberFormat('fr-FR');
const get = id => document.getElementById(id);
function toUtcIso(value) { return value ? new Date(value + 'Z').toISOString() : ''; }
function empty(el, text) { el.replaceChildren(); const p = document.createElement('p'); p.textContent = text; el.append(p); }
function drawTimeline(items) {
  const root=get('timeline'); root.replaceChildren();
  if (!items.length) return empty(root, 'Aucun échec sur cette période.');
  const max=Math.max(1,...items.map(i=>i.count));
  for(const item of items.slice(-48)) {
    const wrap=document.createElement('div');wrap.className='bar-item';
    const col=document.createElement('div');col.className='column';col.style.height=`${Math.max(2,160*item.count/max)}px`;
    col.title=`${item.hour} UTC : ${fmt.format(item.count)} échec(s)`;
    const label = document.createElement('small');
const index = items.slice(-48).indexOf(item);
label.textContent = index % 4 === 0
    ? item.hour.slice(5)
    : '';
    wrap.append(col,label);root.append(wrap);
  }
}
function drawIps(items) {
  const root=get('ips');root.replaceChildren();
  if(!items.length) return empty(root,'Aucune adresse IP avec échecs.');
  const max=Math.max(1,...items.map(i=>i.failures));
  for(const item of items) {
    const row=document.createElement('div');row.className='ip-row';
    const ip=document.createElement('span');ip.textContent=item.ip;
    const track=document.createElement('div');track.className='track';
    const fill=document.createElement('div');fill.className='fill';fill.style.width=`${100*item.failures/max}%`;track.append(fill);
    const number=document.createElement('b');number.textContent=fmt.format(item.failures);
    row.append(ip,track,number);root.append(row);
  }
}
async function loadOverview() {
  const fields = ['total_logs', 'logs_today', 'errors', 'imported_files'];
  const message = get('overview_message');
  try {
    const response = await fetch('/api/dashboard/overview');
    if (!response.ok) throw Error();
    const data = await response.json();
    for (const field of fields) get(field).textContent = fmt.format(data[field]);
    get('day_label').textContent = data.date_utc + ' · UTC · ' + data.time_field;
    message.textContent = '';
    message.hidden = true;
  } catch {
    for (const field of fields) get(field).textContent = '—';
    get('day_label').textContent = 'Jour en UTC';
    message.className = 'message error';
    message.textContent = 'Indicateurs globaux indisponibles. Nouvel essai dans 30 secondes.';
    message.hidden = false;
  }
}
async function loadSummary() {
  const message=get('message');message.className='message';message.textContent='Chargement des indicateurs…';
  const params=new URLSearchParams();
const source = get('source').value;
if (source !== 'all') {
    params.set('source', source);
}
  const start=toUtcIso(get('start').value),end=toUtcIso(get('end').value);
  if(start)params.set('start',start);if(end)params.set('end',end);
  try {
    const response=await fetch('/api/dashboard/summary?'+params.toString());
    const data=await response.json();if(!response.ok)throw Error(data.error||'Erreur API');
    get('total').textContent=fmt.format(data.total);
    get('rate').textContent=new Intl.NumberFormat('fr-FR',{maximumFractionDigits:2}).format(data.failure_rate)+' %';
    get('rate_detail').textContent=`${fmt.format(data.failures)} échecs / ${fmt.format(data.total)} tentatives`;
    drawTimeline(data.timeline_utc);drawIps(data.top_ips);
    message.textContent='Données Elasticsearch · authentifications · heures affichées en UTC';
  } catch(error) {message.textContent=error.message;message.className='message error';}
}
// Actualiser les indicateurs toutes les 30 secondes.
setInterval(() => {
    if (!document.hidden) {
        loadOverview();
        loadSummary();
    }
}, 30000);
// Actualiser dès que la source ou une date change.
get('source').addEventListener('change', loadSummary);
get('start').addEventListener('change', loadSummary);
get('end').addEventListener('change', loadSummary);
get('clear').addEventListener('click', () => {
    get('start').value = '';
    get('end').value = '';
    get('source').value = 'all';
    loadSummary();
});
loadOverview();
loadSummary();
