'use strict';
const C = { data: '', segunda: '', sujo: false };
const iso = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
const somaD = (s, n) => { const d = new Date(s + 'T12:00:00'); d.setDate(d.getDate() + n); return iso(d); };

async function carregar(data) {
    if (C.sujo && !confirm('Há alterações não salvas nesta semana. Sair mesmo assim?')) { $('cData').value = C.data; return; }
    try {
        const r = await fetchJSON(`/api/cardapio?data=${data}`);
        C.data = data; C.segunda = r.segunda; C.sujo = false;
        $('cData').value = data;
        $('cRotulo').textContent = `${dataBR(r.dias[0].data)} a ${dataBR(r.dias[6].data)}`;
        r.dias.forEach((d, i) => { $('h' + i).innerHTML = `${d.semana}<br><small>${d.dia}</small>`; });
        document.querySelectorAll('#tblCard input').forEach(inp => { inp.value = r.dias[+inp.dataset.d].valores[inp.dataset.slot] || ''; });
        $('lnkSemana').href = `/cardapio/imprimir?data=${r.segunda}`;
        $('lnkMes').href = `/cardapio/imprimir?mes=${r.segunda.slice(0, 7)}`;
        C.dias = r.dias.map(d => d.data);
    } catch (err) { showToast(err.message, 'error'); }
}
function coletar() {
    const dias = {};
    C.dias.forEach(d => { dias[d] = {}; });
    document.querySelectorAll('#tblCard input').forEach(inp => { dias[C.dias[+inp.dataset.d]][inp.dataset.slot] = inp.value; });
    return dias;
}
$('tblCard').addEventListener('input', () => { C.sujo = true; });
$('semAnt').addEventListener('click', () => carregar(somaD(C.segunda, -7)));
$('semProx').addEventListener('click', () => carregar(somaD(C.segunda, 7)));
$('cData').addEventListener('change', e => e.target.value && carregar(e.target.value));
$('btnSalvarCard').addEventListener('click', async () => {
    try {
        const r = await enviarJSON('/api/cardapio', 'PUT', { data: C.segunda, dias: coletar() });
        if (!r.ok) { showToast(r.error, 'error'); return; }
        C.sujo = false; showToast('Cardápio salvo.', 'success');
    } catch (err) { showToast(err.message, 'error'); }
});
$('btnCopiar').addEventListener('click', async () => {
    if (!confirm('Copiar o cardápio da semana anterior para esta? Isso substitui o que está na tela.')) return;
    try {
        const r = await fetchJSON(`/api/cardapio?data=${somaD(C.segunda, -7)}`);
        document.querySelectorAll('#tblCard input').forEach(inp => { inp.value = r.dias[+inp.dataset.d].valores[inp.dataset.slot] || ''; });
        C.sujo = true; showToast('Copiado. Ajuste e salve.', 'success');
    } catch (err) { showToast(err.message, 'error'); }
});
carregar(new URLSearchParams(location.search).get('data') || iso(new Date()));
